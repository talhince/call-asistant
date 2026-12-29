"""WhatsApp'siz deneme ekrani. Yalnizca bu bilgisayardan acilir: http://localhost:4850"""
import base64
import io
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
import soundfile as sf

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI))
import anla  # noqa: E402
import telefon  # noqa: E402
import whatsapp  # noqa: E402
from konusma import Konusma  # noqa: E402
from ses import AGIZ_HIZ, KULAK_HIZ, Agiz, Kulak  # noqa: E402

PORT = 4850
KAYIT = BURASI.parent / 'denemeler.jsonl'   # yalnizca yazi; ses hicbir zaman diske yazilmaz
AYAR = BURASI.parent / 'ayar.json'
agiz, kulak, kilit = Agiz(), Kulak(), threading.Lock()
durum = {'k': None, 'ses': 'male_4', 'istek': '', 'bekleme': []}


def wav(metin):
    b = io.BytesIO()
    sf.write(b, agiz.soyle(metin, durum['ses']), AGIZ_HIZ, format='WAV', subtype='PCM_16')
    return base64.b64encode(b.getvalue()).decode()


def cevap(metin, **ek):
    k = durum['k']
    return dict(metin=metin, ses=wav(metin) if metin else None, bitti=k.bitti, sinir=k.sinir, rapor=k.rapor() if k.bitti else None, **ek)


def ayar(**yeni):
    try: a = json.loads(AYAR.read_text(encoding='utf-8'))
    except (FileNotFoundError, ValueError): a = {'onay': False}
    if yeni: a.update(yeni); AYAR.write_text(json.dumps(a), encoding='utf-8')
    return a


# ---------- gercek arama ----------
tel = {'arama': None, 'baba': False}


def _agiz(m):
    with kilit: return agiz.soyle(m)


def _kulak(s):
    with kilit: return kulak.yaz(s)


def mik_al():
    """Windows varsayilan mikrofonunu kabloya alir; once eskisini saklar."""
    v = telefon.varsayilan_mikrofonlar()
    eski = {r: k for r, (k, ad) in v.items() if not ad.startswith(telefon.KABLO_CIKIS)}
    ayar(mik={**(ayar().get('mik') or {}), **eski})
    telefon.mikrofon_ayarla({r: telefon.kablo_kimligi() for r in v})


def mik_ver():
    eski = ayar().get('mik')
    if not eski: raise ValueError('Eski mikrofon kayıtlı değil. Ayarlar > Sistem > Ses > Giriş kısmından seç')
    for r, k in eski.items():
        try: telefon.mikrofon_ayarla({r: k})
        except Exception:       # kulaklik su an bagli degilse o rol icin baska kayitli mikrofonu kullan
            telefon.mikrofon_ayarla({r: next((x for x in eski.values() if x != k), k)})


def adimlar_al(g):
    tel['baba'] = g.get('kime') == 'baba'
    if tel['baba'] and not ayar()['onay']: raise ValueError('Önce babana anlatıp onay kutusunu işaretle')
    a = [adim_temizle(x) for x in g['adimlar'] if str(x.get('cumle', '')).strip()][:6]
    if not a: raise ValueError('Söylenecek cümle yok')
    return a


def kisi(): return 'Baban' if tel['baba'] else 'Arkadaşın'


def oto_kur(g):
    kime = 'baba' if g.get('kime') == 'baba' else 'arkadas'; deneme = bool(g.get('deneme'))
    no = whatsapp.numara(g.get('no')); adimlar = [dict(tur='evet', cumle='-', ozet='', fiil='')] if deneme else adimlar_al(g)
    ayar(no={**(ayar().get('no') or {}), kime: no})
    kur = lambda k: telefon.Arama(k, _agiz, _kulak, g['cikis'], duyur=bool(g.get('duyur')), alo=3)
    return whatsapp.OtoArama(Konusma(adimlar, kisi=kisi()), kur, no, g.get('cikis', ''), mik_al, mik_ver, deneme=deneme)


def suruyor(): return tel['arama'] is not None and tel['arama'].is_alive()


def telefon_isi(is_, g):
    a = tel['arama']
    if is_ == 'durum':
        if a is None: return dict(yok=True, suruyor=False)
        r = a.k.rapor() if not a.is_alive() else None
        if r and r['uyari'] == 'istemiyor' and tel['baba']: ayar(onay=False)
        return dict(suruyor=a.is_alive(), hal=a.hal, hata=a.hata, seviye=a.seviye, kayit=list(a.k.kayit), rapor=r, bekleme=a.bekleme,
                    oto=isinstance(a, whatsapp.OtoArama), sonuc=getattr(a, 'sonuc', None), aciklama=getattr(a, 'not_', None), konusuyor=getattr(a, 'arama', a) is not None)
    if is_ == 'durdur':
        if a: a.dur.set(); a.join(3)
        return telefon_isi('durum', g)
    if is_ == 'acti':           # sayac okunamazsa kullanici "Acti" der
        if isinstance(a, whatsapp.OtoArama): a.elle.set()
        return dict(tamam=True)
    if is_ == 'mikrofon':
        v = telefon.varsayilan_mikrofonlar()
        return dict(adlar=telefon.tarayici_mikrofonu(), kabloda=any(ad.startswith(telefon.KABLO_CIKIS) for _, ad in v.values()), hepsi=all(ad.startswith(telefon.KABLO_CIKIS) for _, ad in v.values()))
    if suruyor(): raise ValueError('Şu an bir konuşma sürüyor')
    if is_ == 'cihaz': return dict(telefon.cihazlar(), **ayar())
    if is_ == 'mikkablo': mik_al(); return dict(tamam=True)
    if is_ == 'mikgeri': mik_ver(); return dict(tamam=True)
    if is_ == 'onay': return ayar(onay=bool(g['onay']))
    if is_ == 'kablo':
        with kilit: d = telefon.kablo_dene(agiz.soyle, kulak.yaz)
        return dict(duyulan=d, tamam='ekmek' in anla.kucuk(d))
    if is_ == 'sessiz': return dict(sessiz=telefon.sessiz_mi(g['cikis']))
    if is_ == 'mesaj': return dict(mesaj=anla.mesaj([adim_temizle(x) for x in g['adimlar'] if str(x.get('cumle', '')).strip()][:6], g.get('kime') == 'baba'))
    if is_ == 'konus':
        adimlar = adimlar_al(g)
        tel['arama'] = telefon.Arama(Konusma(adimlar, kisi=kisi()), _agiz, _kulak, g['cikis'], duyur=bool(g.get('duyur'))); tel['arama'].start()
        return dict(tamam=True)
    if is_ == 'ara':
        yeni = oto_kur(g); tel['arama'] = yeni; yeni.start()
        return dict(tamam=True)
    raise KeyError(is_)


def denemeler():
    try:
        return [json.loads(s) for s in KAYIT.read_text(encoding='utf-8').splitlines() if s.strip()]
    except FileNotFoundError:
        return []


def adim_temizle(a):
    c = str(a['cumle']).strip()[:300]
    if a.get('asil') is not None and c != str(a['asil']).strip(): return anla.elle_yazilan(c)     # kullanici cumleyi degistirdi
    return dict(tur='saat' if a.get('tur') == 'saat' else 'evet', cumle=c,
                ozet=str(a.get('ozet', ''))[:200], fiil=str(a.get('fiil', ''))[:20])


def islet(yol, g, ham):
    if yol == '/api/hazirla':
        return dict(adimlar=anla.istegi_hazirla(str(g['metin'])[:500]))
    if yol == '/api/dinlet':
        if g['ses'] in agiz.sesler: durum['ses'] = g['ses']
        return dict(ses=wav(str(g['metin'])[:300]))
    if yol == '/api/basla':
        adimlar = [adim_temizle(a) for a in g['adimlar'] if str(a.get('cumle', '')).strip()][:6]
        if not adimlar: raise ValueError('Söylenecek cümle yok')
        if g.get('ses') in agiz.sesler: durum['ses'] = g['ses']
        durum.update(k=Konusma(adimlar), istek=str(g.get('istek', ''))[:500], bekleme=[])
        return cevap(durum['k'].basla())
    if yol == '/api/puan':
        r = durum['k'].rapor()
        d = dict(zaman=time.strftime('%Y-%m-%d %H:%M'), istek=durum['istek'], dogru=bool(g['dogru']), uydurma=bool(g['uydurma']),
                 bekleme=[round(float(x), 2) for x in g.get('bekleme', [])][:50], rapor=r['baslik'], konusma=r['kayit'])
        with KAYIT.open('a', encoding='utf-8') as f: f.write(json.dumps(d, ensure_ascii=False) + '\n')
        durum['k'] = None
        return dict(denemeler=denemeler())
    k = durum['k']
    if k is None: raise ValueError('Açık konuşma yok')
    if yol == '/api/duy':
        t = time.time()
        ses = np.frombuffer(ham, dtype='<i2').astype(np.float32) / 32768
        soz = kulak.yaz(ses[:KULAK_HIZ * 15])
        return cevap(k.duy(soz), duyulan=soz, islem=round(time.time() - t, 2))
    if yol == '/api/sustu':
        return cevap(k.sustu())
    if yol == '/api/durdur':
        k.bitti = True
        return dict(rapor=k.rapor())
    raise KeyError(yol)


class Istek(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def yolla(self, govde, tur='application/json; charset=utf-8', kod=200):
        if not isinstance(govde, bytes): govde = json.dumps(govde, ensure_ascii=False).encode()
        self.send_response(kod); self.send_header('content-type', tur); self.send_header('cache-control', 'no-store')
        self.send_header('content-length', str(len(govde))); self.end_headers(); self.wfile.write(govde)

    def izinli(self):
        return self.headers.get('host') in (f'localhost:{PORT}', f'127.0.0.1:{PORT}')

    def do_GET(self):
        if not self.izinli(): return self.yolla({'hata': 'yasak'}, kod=403)
        if self.path == '/': return self.yolla((BURASI / 'index.html').read_bytes(), 'text/html; charset=utf-8')
        if self.path == '/ara': return self.yolla((BURASI / 'ara.html').read_bytes(), 'text/html; charset=utf-8')
        if self.path == '/stil.css': return self.yolla((BURASI / 'stil.css').read_bytes(), 'text/css; charset=utf-8')
        if self.path == '/api/ilk': return self.yolla(dict(sesler=agiz.sesler, ses=durum['ses'], denemeler=denemeler()))
        self.yolla({'hata': 'yok'}, kod=404)

    def do_POST(self):
        n = int(self.headers.get('content-length') or 0)
        ham = self.rfile.read(n) if n <= 1_000_000 else b''
        if not self.izinli() or self.headers.get('origin') not in (f'http://localhost:{PORT}', f'http://127.0.0.1:{PORT}') or n > 1_000_000:
            self.close_connection = True
            return self.yolla({'hata': 'yasak'}, kod=403)
        try:
            if self.path.startswith('/api/t/'):
                return self.yolla(telefon_isi(self.path[7:], json.loads(ham or b'{}')))
            with kilit:
                c = islet(self.path, {} if self.path == '/api/duy' else json.loads(ham or b'{}'), ham)
            self.yolla(c)
        except ConnectionError:
            self.close_connection = True        # sayfa yenilendi ya da kapandi
        except Exception as e:
            print('HATA', self.path, repr(e), file=sys.stderr, flush=True)
            self.yolla({'hata': str(e)}, kod=400)

    def log_message(self, *a): pass


if __name__ == '__main__':
    print(f'Deneme ekrani acik: http://localhost:{PORT}', flush=True)
    ThreadingHTTPServer(('127.0.0.1', PORT), Istek).serve_forever()
