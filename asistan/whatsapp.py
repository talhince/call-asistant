"""WhatsApp Web'i ayri bir Chrome penceresinde acar, tek bir kisiyi arar, konusma bitince kapatir.
Yalnizca kullanici ARA'ya basinca calisir; kendiliginden tekrar aramaz. Mesajlari okumaz ve kaydetmez."""
import re
import threading
import time
from pathlib import Path

import telefon

ADRES = 'https://web.whatsapp.com'
PROFIL = Path(__file__).resolve().parent.parent / 'whatsapp-profil'    # WhatsApp oturumu burada: kimseyle paylasma
CALMA_SINIRI = 45          # sn: bu surede acilmazsa birak

# Sayfada calisan yardimcilar. Yalnizca dugme adlarina, simge adlarina ve sayac yazisina bakar.
JS = r"""(() => { if (window.__ba) return;
const belgeler = () => { const p = window.documentPictureInPicture && window.documentPictureInPicture.window; return p ? [document, p.document] : [document]; };
const gorunur = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
const ad = b => [b.getAttribute('aria-label'), b.getAttribute('title'), b.dataset.icon, ...[...b.querySelectorAll('[data-icon],[aria-label],title')].map(x => x.dataset.icon || x.getAttribute('aria-label') || x.textContent)].filter(Boolean).join(' | ').toLowerCase();
const dugmeler = (d, kok) => [...d.querySelectorAll(kok.split(',').map(k => ['button', '[role=button]', '[role=menuitem]', 'li[role]'].map(s => (k.trim() + ' ' + s).trim()).join(',')).join(','))].filter(gorunur);
const video = /video|görüntülü/, sesli = /sesli ara|voice.?call|audio.?call/, telefon = /(^|[^a-z])(phone|call|telefon)([^a-z]|$)/, bitir = /aramayı (bitir|sonlandır|kapat)|aramadan (ayrıl|çık)|end.?call|call.?end|hang.?up|leave call|decline/;
window.__ba = {
  giris: () => !!document.querySelector('#pane-side, #side'),
  qr: () => !!document.querySelector('[data-ref] canvas, canvas[aria-label], [data-testid=qrcode]'),
  hataliNo: () => [...document.querySelectorAll('[role=dialog], [data-animate-modal-popup]')].some(d => /geçersiz|invalid|isn.t on whatsapp|kullanmıyor|kayıtlı değil/i.test(d.textContent)),
  ara: () => { const b = dugmeler(document, '#main header').filter(x => !video.test(ad(x)) || sesli.test(ad(x))); return b.find(x => sesli.test(ad(x))) || b.find(x => telefon.test(ad(x)) && !bitir.test(ad(x))) || null; },
  araMenu: () => { const b = dugmeler(document, '#main header').filter(x => x.getAttribute('aria-haspopup') && (telefon.test(ad(x)) || video.test(ad(x)) || /\barama\b/.test(ad(x)))); return b[0] || null; },
  menuSesli: () => dugmeler(document, '[role=menu], [role=dialog], [role=application], [data-animate-dropdown-item]').concat([...document.querySelectorAll('[role=menuitem]')].filter(gorunur)).find(x => { const t = (ad(x) + ' ' + x.textContent).toLowerCase(); return (sesli.test(t) || /^\s*(ses|voice)\s*$/.test(t)) && !video.test(t); }) || null,
  bitir: () => { for (const d of belgeler()) { const b = dugmeler(d, ':root').find(x => bitir.test(ad(x))); if (b) return b; } return null; },
  sayac: () => { const s = []; for (const d of belgeler()) for (const e of d.querySelectorAll('span,div,time,p')) if (!e.childElementCount && /^\d{1,2}:\d{2}(:\d{2})?$/.test(e.textContent.trim()) && !e.closest('#pane-side, #main [role=row]')) s.push(e.textContent.trim()); return s; },
  basliktakiler: () => dugmeler(document, '#main header').map(x => [x.dataset.icon, ...[...x.querySelectorAll('[data-icon]')].map(y => y.dataset.icon)].filter(Boolean).join('+') || '(simgesiz)'),
}; })()"""


def numara(s):
    """'0532 111 22 33' -> '905321112233'"""
    n = re.sub(r'\D', '', str(s or ''))
    if n.startswith('00'): n = n[2:]
    if len(n) == 11 and n.startswith('0'): n = '9' + n
    if len(n) == 10 and n.startswith('5'): n = '90' + n
    if not 10 <= len(n) <= 15 or n.startswith('0'): raise ValueError('Telefon numarası eksik ya da yanlış. Örnek: 0532 111 22 33')
    return n


class Sayac:
    """Arama suresi (0:01, 0:02...) ilerliyorsa karsi taraf acmistir. Mesaj saatleri gibi durgun yazilari saymaz."""

    def __init__(self): self.gecmis, self.son, self.ilerleme = [], None, 0

    def ver(self, yazilar, t=None):
        t = time.monotonic() if t is None else t
        simdi = set()
        for y in yazilar:
            p = [int(x) for x in y.split(':')]; simdi.add(p[-1] + p[-2] * 60 + (p[0] * 3600 if len(p) == 3 else 0))
        eski = set().union(*(s for u, s in self.gecmis if t - u < 4)) if self.gecmis else set()
        if self.gecmis:
            yeni = [v for v in simdi - eski if v < 3600 and ({v - 1, v - 2, v - 3} & eski)]
            if yeni: self.son = t; self.ilerleme += 1
        self.gecmis = [(u, s) for u, s in self.gecmis if t - u < 4] + [(t, simdi)]
        return self.ilerleme >= 2


class OtoArama(threading.Thread):
    """Tum akis. sunucu.py'deki durum ekrani Arama ile ayni alanlari okur."""

    def __init__(self, k, arama_kur, no, cikis, mik_al, mik_ver, deneme=False, adres=ADRES, profil=PROFIL, on_kontrol=True):
        super().__init__(daemon=True)
        self.k, self.arama_kur, self.no, self.cikis, self.mik_al, self.mik_ver = k, arama_kur, no, cikis, mik_al, mik_ver
        self.deneme, self.adres, self.profil, self.on_kontrol = deneme, adres, profil, on_kontrol
        self.dur, self.elle = threading.Event(), threading.Event()
        self.arama, self.adim, self.hata, self.not_, self.sonuc = None, 'Hazırlanıyor', None, None, None

    @property
    def hal(self): return self.arama.hal if self.arama and self.arama.is_alive() else self.adim
    @property
    def seviye(self): return self.arama.seviye if self.arama else 0.0
    @property
    def bekleme(self): return self.arama.bekleme if self.arama else []

    def _bekle(self, sayfa, kosul, sure, ara=300):
        """kosul() dogru olana kadar; sure dolarsa ya da DURDUR'a basilirsa None."""
        bit = time.monotonic() + sure
        while time.monotonic() < bit and not self.dur.is_set():
            r = kosul()
            if r: return r
            sayfa.wait_for_timeout(ara)
        return None

    @staticmethod
    def _js(sayfa, ifade, tutamak=False):
        try:
            sayfa.evaluate(JS)
            if tutamak: return sayfa.evaluate_handle(f'__ba.{ifade}').as_element()
            return sayfa.evaluate(f'__ba.{ifade}')
        except Exception as e:
            if 'closed' in str(e).lower(): raise
            return None                       # sayfa o an yukleniyor olabilir

    def _hepsi(self, ctx, ifade, tutamak=False):
        r = []
        for s in list(ctx.pages):
            try: v = self._js(s, ifade, tutamak)
            except Exception: v = None        # acilir pencere kapandi
            if v: r += v if isinstance(v, list) else [v]
        return r

    def run(self):
        telefon._com(); mik = False
        try:
            if self.on_kontrol and not self.deneme:
                if telefon.tarayici_mikrofonu(): raise RuntimeError('Tarayıcında mikrofon kullanan bir sayfa açık (Discord ya da başka bir arama). Önce onu kapat.')
                if not telefon.sessiz_mi(self.cikis): raise RuntimeError('Bilgisayarda başka bir ses çalıyor. Önce müziği veya videoyu kapat.')
            if not self.deneme: mik = True; self.mik_al()
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                self.adim = 'WhatsApp Web açılıyor'
                try:
                    ctx = pw.chromium.launch_persistent_context(str(self.profil), channel='chrome', headless=False, no_viewport=True,
                                                                chromium_sandbox=True, args=['--window-size=1100,800'])
                except Exception as e:
                    raise RuntimeError('WhatsApp penceresi açılamadı. Önceki arama penceresi açık kaldıysa kapat ve yeniden dene.') from e
                try: self._ara(ctx)
                except Exception as e:
                    if 'closed' not in str(e).lower() or isinstance(e, RuntimeError): raise
                    self.not_ = 'WhatsApp penceresi kapandı.'
                finally:
                    if self.arama: self.arama.dur.set(); self.arama.join(5)
                    if not self.deneme: self._kapat(ctx)
                    try: ctx.close()          # pencere kapaninca arama da kesin kapanir
                    except Exception: pass
        except Exception as e:
            self.hata = str(e).split('\n')[0]
        finally:
            if mik:
                try: self.mik_ver()
                except Exception: self.hata = (self.hata + ' ' if self.hata else '') + 'Mikrofonun geri verilemedi: “Mikrofonumu geri ver”e bas.'
            self.k.bitti = True; self.adim = 'Bitti'
            self.sonuc = self.sonuc or ('konustu' if self.arama else 'durdu')

    def _kapat(self, ctx):
        self.adim = 'Kapatılıyor'
        for b in self._hepsi(ctx, 'bitir()', True)[:1]:
            try: b.evaluate('e => e.click()'); ctx.pages[0].wait_for_timeout(800)
            except Exception: pass

    def _ara(self, ctx):
        ctx.grant_permissions(['microphone'], origin='/'.join(self.adres.split('/')[:3]))
        s = ctx.pages[0] if ctx.pages else ctx.new_page()
        s.goto(f'{self.adres}/send?phone={self.no}', wait_until='domcontentloaded', timeout=60000)

        def girdi():
            if self._js(s, 'giris()'): return True
            if self._js(s, 'qr()'): self.adim = 'Telefonundan WhatsApp > Bağlı cihazlar > Cihaz bağla ile ekrandaki kodu okut'
        if not self._bekle(s, girdi, 300):
            if self.dur.is_set(): return
            raise RuntimeError('WhatsApp Web açılmadı ya da kod okutulmadı.')
        self.adim = 'Sohbet açılıyor'

        def dugme():
            if self._js(s, 'hataliNo()'): raise RuntimeError('Bu numara WhatsApp’ta bulunamadı. Numarayı kontrol et.')
            nonlocal menu, menu_bas
            b = self._js(s, 'ara()', True)
            if b: return b
            menu = self._js(s, 'araMenu()', True); menu_bas = (menu_bas or time.monotonic()) if menu else None
            return menu_bas and time.monotonic() - menu_bas > 5       # dogrudan simge gelmedi: menulu dugmeyi kullan
        menu = menu_bas = None
        b = self._bekle(s, dugme, 40)
        if b is True: b = None
        elif b: menu = None
        if self.dur.is_set(): return
        if not (b or menu):
            print('WhatsApp sohbet basligindaki simgeler:', self._js(s, 'basliktakiler()'), flush=True)   # yalnizca simge adlari
            raise RuntimeError('WhatsApp’ta telefon simgesini bulamadım, kimse aranmadı.')
        if self.deneme:
            if menu:                          # yalnizca menuyu acip bak, secme
                menu.click(); s.wait_for_timeout(1000)
                if not self._js(s, 'menuSesli()', True): raise RuntimeError('Arama menüsü açıldı ama “Sesli arama” seçeneğini bulamadım.')
                s.keyboard.press('Escape')
            self.sonuc = 'deneme'; return
        self.adim = 'Aranıyor'
        (b or menu).click()                   # gercek tiklama: acilir pencere icin gerekli
        s.wait_for_timeout(1200)
        if not self._hepsi(ctx, 'bitir()', True):      # simge menu actiysa "Sesli arama"yi sec
            m = self._js(s, 'menuSesli()', True)
            if m: m.click()
            elif menu: raise RuntimeError('Sesli arama seçeneğini bulamadım, kimse aranmadı.')

        sayac, bas, gorulen, kayip = Sayac(), time.monotonic(), False, None

        def acildi():
            nonlocal gorulen, kayip
            if self.elle.is_set() or sayac.ver(self._hepsi(ctx, 'sayac()')): return 'acildi'
            var = bool(self._hepsi(ctx, 'bitir()', True)); gorulen = gorulen or var
            kayip = None if var or not gorulen else (kayip or time.monotonic())
            if kayip and time.monotonic() - kayip > 3: return 'kapandi'
            if self.on_kontrol and gorulen and time.monotonic() - bas > 3:
                m = telefon.tarayici_mikrofonu()
                if m and not any(x.startswith(telefon.KABLO_CIKIS) for x in m):
                    raise RuntimeError(f'WhatsApp kabloyu değil “{m[0]}” mikrofonunu dinliyor, arama kapatıldı.')
        r = self._bekle(s, acildi, CALMA_SINIRI)
        if self.dur.is_set(): return
        if r != 'acildi':
            self.sonuc = 'acmadi'; return
        self.arama = self.arama_kur(self.k); self.adim = 'Kapatılıyor'; self.arama.start()
        while self.arama.is_alive() and not self.dur.is_set():
            sayac.ver(self._hepsi(ctx, 'sayac()'))
            if sayac.son and time.monotonic() - sayac.son > 5:
                self.not_ = 'Karşı taraf konuşma bitmeden kapattı.'; break
            s.wait_for_timeout(300)
        if self.arama.hata: self.hata = self.arama.hata
        if not self.not_ and not self.dur.is_set(): s.wait_for_timeout(1200)     # son soz karsiya ulassin
