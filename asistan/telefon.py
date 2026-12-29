"""Gercek arama icin ses tasima. WhatsApp'a dokunmaz: hoparlore gideni dinler, ajanin sesini sanal kabloya calar."""
import collections
import ctypes
import sys
import threading
import time

sys.coinit_flags = 0          # comtypes de ses koduyla ayni COM kipini kullansin (ice aktarilmadan once)

import numpy as np
import pyaudiowpatch as pa

from ses import AGIZ_HIZ, KULAK_HIZ, ornekle

KABLO_GIRIS, KABLO_CIKIS = 'CABLE Input', 'CABLE Output'


def _com():
    """Windows ses arayuzu (COM) her is parcaciginda ayrica baslatilmali; yoksa -9999 hatasi verir."""
    ctypes.windll.ole32.CoInitializeEx(None, 0)


def _liste(p):
    w = p.get_host_api_info_by_type(pa.paWASAPI)
    a = [p.get_device_info_by_index(i) for i in range(p.get_device_count())]
    return w, [d for d in a if d['hostApi'] == w['index']]


def cihazlar():
    _com()
    p = pa.PyAudio()                       # her seferinde yeni: Bluetooth kulaklik sonradan baglanabilir
    try:
        w, a = _liste(p)
        ad = lambda i: p.get_device_info_by_index(i)['name'] if i >= 0 else ''
        return dict(kablo=any(d['name'].startswith(KABLO_GIRIS) and d['maxOutputChannels'] for d in a),
                    cikislar=[d['name'] for d in a if d['maxOutputChannels'] and 'CABLE' not in d['name']],
                    varsayilan_cikis=ad(w['defaultOutputDevice']), varsayilan_giris=ad(w['defaultInputDevice']))
    finally:
        p.terminate()


TARAYICI = {'chrome.exe', 'msedge.exe', 'firefox.exe', 'opera.exe', 'brave.exe', 'vivaldi.exe'}


def tarayici_mikrofonu():
    """Tarayicinin su an dinledigi mikrofonlarin adlari (WhatsApp Web aramasi bunlardan birini kullanir)."""
    import psutil
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioSessionControl2, IAudioSessionManager2
    _com(); adlar = set()
    c = AudioUtilities.GetDeviceEnumerator().EnumAudioEndpoints(1, 1)     # acik giris aygitlari
    for i in range(c.GetCount()):
        d = c.Item(i)
        o = d.Activate(IAudioSessionManager2._iid_, CLSCTX_ALL, None).QueryInterface(IAudioSessionManager2).GetSessionEnumerator()
        for j in range(o.GetCount()):
            s = o.GetSession(j)
            if s.GetState() != 1: continue
            try: ad = psutil.Process(s.QueryInterface(IAudioSessionControl2).GetProcessId()).name().lower()
            except psutil.Error: continue
            if ad in TARAYICI: adlar.add(AudioUtilities.CreateDevice(d).FriendlyName)
    return sorted(adlar)


def varsayilan_mikrofonlar():
    """Windows'un uc varsayilan mikrofonu (genel, medya, iletisim): {'0': (kimlik, ad), ...}"""
    from pycaw.pycaw import AudioUtilities
    _com(); en = AudioUtilities.GetDeviceEnumerator(); s = {}
    for rol in (0, 1, 2):
        d = en.GetDefaultAudioEndpoint(1, rol)
        s[str(rol)] = (d.GetId(), AudioUtilities.CreateDevice(d).FriendlyName)
    return s


def mikrofon_ayarla(kimlikler):
    """{'0': kimlik, ...} -> Windows varsayilan mikrofonlari. Yalnizca kullanici dugmeye basinca cagrilir."""
    from pycaw.constants import ERole
    from pycaw.pycaw import AudioUtilities
    _com()
    for rol, kimlik in kimlikler.items():
        AudioUtilities.SetDefaultDevice(kimlik, roles=[ERole(int(rol))])


def kablo_kimligi():
    from pycaw.pycaw import AudioUtilities
    _com(); c = AudioUtilities.GetDeviceEnumerator().EnumAudioEndpoints(1, 1)
    for i in range(c.GetCount()):
        d = c.Item(i)
        if AudioUtilities.CreateDevice(d).FriendlyName.startswith(KABLO_CIKIS): return d.GetId()
    raise RuntimeError('Ses kablosu bulunamadı')


def _bul(p, ad, giris=False, loopback=False):
    if not ad: raise RuntimeError('Arama sesinin geldiği aygıt seçilmemiş')
    for d in _liste(p)[1]:
        if d['name'].startswith(ad) and bool(d.get('isLoopbackDevice')) == loopback and d['maxInputChannels' if giris else 'maxOutputChannels']:
            return d
    raise RuntimeError(f'Ses aygıtı bulunamadı: {ad}')


def _ac(p, **a):
    """Aygit mesgulse ya da yeni baglandiysa birkac kez dene."""
    for i in range(4):
        try: return p.open(format=pa.paFloat32, **a)
        except OSError:
            if i == 3: raise RuntimeError('Ses aygıtı açılamadı. Kulaklığın bağlı mı? Çıkarıp tekrar tak ve yeniden dene.')
            time.sleep(0.7)


class Kayit:
    """Bir giris aygitindan 20 ms'lik parcalar. Loopback sessizken hic veri gondermez; bosluk sifirla doldurulur."""

    def __init__(self, p, d):
        self.hiz, self.kanal = int(d['defaultSampleRate']), int(d['maxInputChannels'])
        self.boy = self.hiz // 50
        self.kuyruk, self.artik, self.kilit = collections.deque(), np.zeros(0, 'f4'), threading.Lock()
        self.son = time.monotonic()
        self.akis = _ac(p, channels=self.kanal, rate=self.hiz, input=True, input_device_index=d['index'],
                           frames_per_buffer=self.boy, stream_callback=self._geldi)

    def _geldi(self, veri, n, *_):
        x = np.frombuffer(veri, 'f4').reshape(-1, self.kanal).mean(axis=1)
        with self.kilit:
            x = np.concatenate([self.artik, x]); k = len(x) // self.boy
            for i in range(k): self.kuyruk.append(x[i * self.boy:(i + 1) * self.boy])
            self.artik = x[k * self.boy:]; self.son = time.monotonic()
        return None, pa.paContinue

    def bosalt(self):
        with self.kilit: self.kuyruk.clear(); self.artik = np.zeros(0, 'f4')

    def al(self):
        """Siradaki parca; 60 ms'dir veri yoksa sessizlik."""
        while True:
            with self.kilit:
                if self.kuyruk: return self.kuyruk.popleft()
                bos = time.monotonic() - self.son > 0.06
            if bos:
                time.sleep(0.02)
                if not self.kuyruk: return np.zeros(self.boy, 'f4')
            else: time.sleep(0.005)

    def kapat(self):
        self.akis.stop_stream(); self.akis.close()


class SozAyirici:
    """Parcalari alir, bir soz bitince sesi (16 kHz) dondurur. Esik, son 3 saniyenin arka plan sesine gore ayarlanir."""

    def __init__(self, hiz):
        self.hiz, self.gecmis = hiz, collections.deque(maxlen=150)
        self.sifirla()

    def sifirla(self):
        self.on, self.parca, self.duzey, self.ses, self.ust, self.alt = collections.deque(maxlen=20), [], [], False, 0, 0

    def ver(self, k):
        r = float(np.sqrt((k * k).mean())); self.gecmis.append(r)
        esik = max(0.0008, float(np.percentile(self.gecmis, 10)) * 3)
        if not self.ses:
            self.on.append(k); self.ust = self.ust + 1 if r > esik else 0
            if self.ust >= 3: self.ses, self.parca, self.duzey, self.alt = True, list(self.on), [r], 0
            return None
        self.parca.append(k); self.duzey.append(r); self.alt = self.alt + 1 if r < esik * 0.8 else 0
        if self.alt < 40 and len(self.parca) < 600: return None
        if sum(x > esik for x in self.duzey) < 4:       # soz degil, kisa tikirti ya da yeni duyulan ugultu
            self.sifirla(); return None
        x = ornekle(np.concatenate(self.parca), self.hiz, KULAK_HIZ); self.sifirla()
        t = float(np.abs(x).max())
        return x * (0.4 / t) if t > 0 else x            # kisik aramada da kulak ayni yukseklikte duysun


class Arama(threading.Thread):
    """KONUS'a basilinca baslar. agiz(metin)->24kHz ses, kulak(ses)->yazi."""

    def __init__(self, konusma, agiz, kulak, dinle, konus=KABLO_GIRIS, duyur=False, alo=0):
        super().__init__(daemon=True)
        self.k, self.agiz, self.kulak, self.dinle, self.konus = konusma, agiz, kulak, dinle, konus
        self.alo = alo              # sn: konusmadan once "alo"yu bu kadar bekle
        self.duyur = duyur          # ajanin sesini kullanicinin kulakligina da cal
        self.hal, self.hata, self.seviye, self.dur, self.bekleme = 'Hazırlanıyor', None, 0.0, threading.Event(), []

    def _cal(self, p, metin):
        _com()
        self.hal = 'Ajan konuşuyor'
        ses = self.agiz(metin); ek = None
        if self.duyur:
            ek = threading.Thread(target=self._yaz_guvenli, args=(p, self.dinle, ses * 0.5), daemon=True); ek.start()
        self._yaz(p, self.konus, ses)
        if ek: ek.join(5)                     # kendi sesi bitmeden dinlemeye gecmesin
        time.sleep(0.15)

    def _yaz_guvenli(self, p, ad, ses):
        try: self._yaz(p, ad, ses)
        except Exception: pass                # yalnizca kullanicinin duymasi icin; aramayi bozmasin

    def _yaz(self, p, ad, ses):
        _com()
        d = _bul(p, ad); hiz = int(d['defaultSampleRate']); kanal = min(2, int(d['maxOutputChannels']))
        x = np.repeat(ornekle(ses, AGIZ_HIZ, hiz)[:, None], kanal, axis=1).astype('f4')
        boy = hiz // 25
        a = _ac(p, channels=kanal, rate=hiz, output=True, output_device_index=d['index'], frames_per_buffer=boy)
        try:
            for i in range(0, len(x), boy):
                if self.dur.is_set(): return
                a.write(np.ascontiguousarray(x[i:i + boy]).tobytes())
        finally:
            a.stop_stream(); a.close()

    def run(self):
        _com()
        p = pa.PyAudio(); kayit = None
        try:
            kayit = Kayit(p, _bul(p, self.dinle, giris=True, loopback=True)); ayir = SozAyirici(kayit.hiz)
            bas = time.monotonic(); self.hal = 'Alo bekleniyor'
            while time.monotonic() - bas < self.alo and not self.dur.is_set():
                if ayir.ver(kayit.al()) is not None: break
            if not self.dur.is_set(): self._cal(p, self.k.basla())
            sinir = self.k.sinir
            while not self.k.bitti and not self.dur.is_set():
                kayit.bosalt(); ayir.sifirla(); self.hal = 'Dinliyor'; bas = time.monotonic(); soz = None
                while soz is None and not self.dur.is_set():
                    x = kayit.al(); self.seviye = float(np.sqrt((x * x).mean())); soz = ayir.ver(x)
                    if ayir.ses: self.hal = 'Karşı taraf konuşuyor'
                    elif time.monotonic() - bas > sinir: break
                if self.dur.is_set(): break
                bitis = time.monotonic() - 0.8
                self.hal = 'Düşünüyor'
                metin = self.k.sustu() if soz is None else self.k.duy(self.kulak(soz))
                if metin:
                    if soz is not None: self.bekleme.append(round(time.monotonic() - bitis, 2))
                    self._cal(p, metin)
                sinir = self.k.sinir + (0 if metin or self.k.son else 5)
        except Exception as e:
            self.hata = str(e)
        finally:
            self.seviye = 0.0
            if kayit:
                try: kayit.kapat()
                except Exception: pass
            p.terminate(); self.k.bitti = True; self.hal = 'Bitti'


def sessiz_mi(cikis, sure=1.2):
    """Aramadan once: hoparlorden baska ses (video, muzik) cikiyor mu?"""
    _com(); p = pa.PyAudio()
    try:
        k = Kayit(p, _bul(p, cikis, giris=True, loopback=True)); k.al()
        d = [float(np.sqrt((k.al() ** 2).mean())) for _ in range(int(sure * 50))]; k.kapat()
        return sum(x > 0.0008 for x in d) < 5
    finally:
        p.terminate()


def kablo_dene(agiz, kulak, metin='Merhaba, ben yapay zeka asistanıyım. İki ekmek alabilir misiniz?'):
    """Kabloya konusur, kablonun obur ucunu dinler. WhatsApp'in duyacagi ses budur."""
    _com()
    p = pa.PyAudio()
    try:
        kayit = Kayit(p, _bul(p, KABLO_CIKIS, giris=True)); parcalar = []
        a = Arama(None, agiz, kulak, '')
        t = threading.Thread(target=a._cal, args=(p, metin)); t.start()
        while t.is_alive(): parcalar.append(kayit.al())
        for _ in range(20): parcalar.append(kayit.al())
        kayit.kapat()
        x = ornekle(np.concatenate(parcalar), kayit.hiz, KULAK_HIZ)
        return kulak(x * (0.4 / max(float(np.abs(x).max()), 1e-6))) if np.abs(x).max() > 0.001 else ''
    finally:
        p.terminate()
