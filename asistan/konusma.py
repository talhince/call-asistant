"""Konusma akisi. Ajan yalnizca buradaki hazir cumleleri soyler; bilmedigini uyduramaz."""
import datetime as dt
import time

import anla
from anla import KIM

SURE_SINIRI = 180
SON_SORU = f"{KIM}'ya iletmek istediğiniz başka bir şey var mı?"
VEDA = 'Tamamdır, iletiyorum. İyi günler.'


class Konusma:
    def __init__(self, adimlar, simdi=time.time, kisi='Baban'):
        self.adimlar = [dict(a, sonuc=None, duyulan=[], emin=True) for a in adimlar]
        self.no, self.simdi, self.bas = 0, simdi, simdi()
        self.kisi = kisi         # raporda kimden soz edildigi: 'Baban' | 'Arkadaşın'
        self.deneme = 0          # bu soruda kac kez anlasilmadi
        self.onay = None         # onay bekleyen saat
        self.onay_sayisi = 0
        self.sessiz = 0
        self.sorular = []        # babanin cevaplanamayan sorulari
        self.uyari = None        # 'acil' | 'ara' | 'istemiyor'
        self.bitti = False
        self.kayit = []
        self.son = False         # son soru soruldu: "iletmek istediginiz bir sey var mi?"
        self.mesajlar = []       # babanin son soruya soyledikleri, oldugu gibi

    # her disa acik islev soylenecek metni dondurur
    def basla(self):
        self._bas = f"Merhaba, ben {KIM}'nın yapay zeka asistanıyım."
        self.bas = self.simdi()           # sure, telefon calarken degil konusma baslayinca islesin
        self._bas = self._bilgiler(self._bas)
        if self.no >= len(self.adimlar): return self._son_soru(self._bas)
        return self._de(f'{self._bas} {self.adim["cumle"]}')

    def _bilgiler(self, on):
        """Siradaki soru olmayan cumleleri (haber) sozun sonuna ekler ve gecer."""
        while self.no < len(self.adimlar) and self.adimlar[self.no]['tur'] == 'bilgi':
            on = f"{on} {self.adimlar[self.no]['cumle']}"; self.no += 1
        return on

    def _de(self, m):
        self.kayit.append(('ajan', m)); return m

    def _bitir(self, m):
        self.bitti = True
        return self._de(m)

    @property
    def sinir(self):
        """Kac saniye sessizlikten sonra sustu() cagrilsin. Mesajini soylediyse devami icin kisa beklenir."""
        return (3 if self.mesajlar else 8) if self.son else 15

    def _son_soru(self, on):
        self.son = True
        return self._de(f'{on} {SON_SORU}')

    def _mesaj_al(self, soz, n):
        if n == 'bekle': return ''
        if not self.mesajlar:
            if n == 'kim': return self._de(f'Ben {KIM} değilim, onun yapay zeka asistanıyım. {SON_SORU}')
            if n in ('tekrar', 'alo'): return self._de(' '.join([a['cumle'] for a in self.adimlar if a['tur'] == 'bilgi'] + [SON_SORU]))
        t = anla.son_cevap(soz)
        if t == 'yok': return self._bitir(VEDA)
        if t == 'var': return '' if self.mesajlar else self._de('Buyurun, dinliyorum.')
        self.mesajlar.append(soz)
        if self.simdi() - self.bas > SURE_SINIRI: return self._bitir(VEDA)
        return ''                      # sozu bitmemis olabilir: biraz daha dinle, susunca sustu() kapatir

    @property
    def adim(self): return self.adimlar[min(self.no, len(self.adimlar) - 1)]

    def _soru(self):
        if self.onay:
            m = self.onay['metin']
            if self.onay.get('yok'): return 'Gelmeyeceksiniz, doğru mu?'
            return f"{'İ' if m[0] == 'i' else m[0].upper()}{m[1:]} dediniz, doğru mu?"
        return self.adim['cumle'].split('. ')[-1]

    def _ilerle(self, on='Tamam.', soz=''):
        self.no += 1; self.deneme = 0; self.onay = None; self.onay_sayisi = 0
        ek = self._bilgiler('').strip()
        if self.no >= len(self.adimlar):
            return self._son_soru(f'{self._kapanis()} {ek}'.strip())
        if ek: on = f'{on} {ek}'
        if soz and self.adim['tur'] == 'saat' and (s := anla.acik_saat(soz)):
            self.adim['duyulan'].append(soz); self.onay = s      # saati simdiden soyledi: tekrar sorma, onaylat
            return self._de(f'{on} {self._soru()}')
        return self._de(f'{on} {self.adim["cumle"]}')

    def _kapanis(self):
        p = []
        for a in self.adimlar:
            if a['sonuc'] is None: continue
            if a['tur'] == 'saat' and a['sonuc'].get('yok'): p.append('gelmeyeceksiniz'); continue
            if a['tur'] == 'evet' and a['fiil'] and not a['sonuc']: p.append(f"{a['ozet']} {anla.yapmayacak(a['fiil'])[:-1]}ks{anla._i(a['fiil'])}n{anla._i(a['fiil'])}z".strip()); continue
            if a['tur'] == 'saat' and a['fiil'] == 'gel':
                p.append(f"{a['sonuc']['metin']} geleceksiniz" if a['sonuc']['goreli'] else f"{'' if a['sonuc'].get('kesin') else 'saat '}{a['sonuc']['metin']} gibi geleceksiniz")
            elif a['tur'] == 'evet' and a['fiil'] and a['sonuc']:
                p.append(f"{a['ozet']} {anla.yapacaksiniz(a['fiil'])}".strip())
        return f"Anladım, {', '.join(p)}." if p else 'Tamam.'

    def _anlasilmadi(self):
        self.deneme += 1
        if self.deneme >= 2:
            self.adim['emin'] = False
            if self.onay: self.adim['sonuc'] = self.onay
            son = all(a['tur'] == 'bilgi' for a in self.adimlar[self.no + 1:])
            if son:
                self.no += 1
                return self._son_soru(self._bilgiler(f"Anlayamadım, sözünüzü {KIM}'ya olduğu gibi ileteceğim."))
            return self._ilerle(f"Anlayamadım, {KIM}'ya ileteceğim.")
        return self._de(f'Kusura bakmayın, anlayamadım. {self._soru()}')

    def sustu(self):
        if self.son: return self._bitir(VEDA)
        self.sessiz += 1
        if self.sessiz >= 2:
            self.adim['emin'] = False
            self.uyari = self.uyari or 'ara'
            return self._bitir(f"Sizi duyamıyorum. {KIM}'ya haber veriyorum, iyi günler.")
        return self._de(f'Orada mısınız? {self._soru()}')

    def duy(self, soz):
        """Bos dizge donerse ajan susar ve dinlemeye devam eder."""
        soz = soz.strip()
        if self.bitti or not anla.kucuk(soz): return ''
        self.kayit.append(('baba', soz)); self.sessiz = 0
        if not self.son: self.adim['duyulan'].append(soz)
        n = anla.niyet(soz)
        if n == 'acil':
            self.uyari = 'acil'
            return self._bitir(f"{KIM}'ya hemen haber veriyorum. Acilse yüz on ikiyi arayın.")
        if n == 'arama':
            self.uyari = 'istemiyor'
            return self._bitir(f"Tamam, {KIM}'ya iletiyorum. İyi günler.")
        if n == 'ver':
            self.uyari = 'ara'
            return self._bitir(f"{KIM}'ya haber veriyorum, sizi aramasını isteyeceğim. İyi günler.")
        if self.son: return self._mesaj_al(soz, n)
        if self.simdi() - self.bas > SURE_SINIRI:
            self.adim['emin'] = False
            return self._bitir(f"Süremiz doldu, söylediklerinizi {KIM}'ya iletiyorum. İyi günler.")
        if n == 'kim':
            return self._de(f'Ben {KIM} değilim, onun yapay zeka asistanıyım. {self._soru()}')
        a = self.adim
        cevap = self._saat(soz, a) if a['tur'] == 'saat' else self._evet(soz, a)
        if cevap is not None: return cevap
        if n == 'bekle': return ''
        if n in ('tekrar', 'alo'): return self._de(self.adim['cumle'] if not self.onay else self._soru())
        if anla.soru_mu(soz):
            self.sorular.append(soz); self.deneme += 1
            if self.deneme >= 3:
                a['emin'] = False
                return self._ilerle(f"Bunu bilmiyorum, {KIM}'ya ileteceğim.")
            return self._de(f"Bunu bilmiyorum, {KIM}'ya ileteceğim. {self._soru()}")
        return self._anlasilmadi()

    def _evet(self, soz, a):
        e = anla.evet_mi(soz, a['fiil'])
        if e is None: return None
        a['sonuc'] = e
        if anla.soru_mu(soz):
            self.sorular.append(soz)
            return self._ilerle(f"Tamam. Sorduğunuzu bilmiyorum, {KIM}'ya ileteceğim.", soz)
        return self._ilerle(soz=soz)

    def _saat(self, soz, a):
        yeni = anla.dilimli(soz)
        e = anla.evet_mi(soz)
        if a['fiil'] == 'gel' and not yeni and not self.onay and anla.evet_mi(soz, 'gel') is False and 'gel' in anla.kucuk(soz):
            yeni = dict(metin='gelmeyecek', dk=-1, goreli=False, yok=True)      # "gelmeyecegim": onaylat
        if not yeni and not (self.onay and e) and not anla.soru_mu(soz):
            yeni = anla.saat_tahmin(soz)               # yakin tahmin; asagida mutlaka onaylatilir
        if self.onay:
            if yeni and yeni['dk'] != self.onay['dk']:
                pass                                   # duzeltti: yeni saati onaylat
            elif e is False:
                self.onay = None; self.onay_sayisi += 1
                if self.onay_sayisi >= 2:
                    a['emin'] = False
                    return self._ilerle(f"Anlayamadım, {KIM}'ya ileteceğim.")
                return self._de(f"Kusura bakmayın. {a['cumle']}")
            elif e or yeni:
                a['sonuc'] = self.onay
                return self._ilerle()
            else: return None
        if not yeni: return None
        self.onay = yeni; self.deneme = 0
        return self._de(self._soru())

    # ---------- rapor ----------
    @staticmethod
    def _saat_yaz(a, s, simdi):
        if s.get('yok'): return 'gelmeyecek'
        if s['goreli']:
            m = f"{s['metin']} (yaklaşık {simdi + dt.timedelta(minutes=s['dk']):%H.%M})"
            return f'{m} gelecek' if a['fiil'] == 'gel' else f"{a['ozet']}: {m}"
        dk, su = s['dk'], simdi.hour * 60 + simdi.minute
        if s.get('kesin'):
            m = f"{s['metin']} ({dk // 60:02d}.{dk % 60:02d})"
        else:   # bugun siradaki uygun saat (en gec gece 03.00); yoksa tahmin yazma
            dk = next((x for x in ((dk, dk + 720, dk + 1440) if dk < 780 else (dk,)) if su < x <= 1620), None)
            m = s['metin'] + (f" (muhtemelen {dk // 60 % 24:02d}.{dk % 60:02d})" if dk is not None else '')
        if a['fiil'] != 'gel': return f"{a['ozet']}: {m}"
        return f"{m} gibi gelecek" if s.get('kesin') else f'saat {m} gibi gelecek'

    def rapor(self, saat=None):
        saat = saat or dt.datetime.now()
        baslik, satirlar, supheli = [], [], []
        for a in self.adimlar:
            if a['tur'] == 'bilgi': continue
            s = a['sonuc']
            if a['tur'] == 'saat' and s:
                baslik.append(self._saat_yaz(a, s, saat))
            elif a['tur'] == 'evet' and s is not None:
                if a['fiil']: baslik.append(f"{a['ozet']} {(anla.yapacak if s else anla.yapmayacak)(a['fiil'])}".strip())
                else: baslik.append(f"“{a['ozet']}” için {'evet' if s else 'hayır'} dedi")
            if s is not None and not a['emin']: baslik[-1] += ' (emin değilim)'
            if s is None or not a['emin']:
                supheli.append((a['ozet'] + ' ' + a['fiil'] if a['tur'] == 'evet' else a['ozet']).strip())
        yap, kimi = [], {'Baban': 'Babanı', 'Arkadaşın': 'Arkadaşını'}[self.kisi]
        duyulan = [m for k, m in self.kayit if k == 'baba']
        if all(a['tur'] == 'bilgi' for a in self.adimlar): bos = 'Haberin iletildi.' if duyulan else 'Haberini söyledim ama cevap gelmedi, duyup duymadığı belli değil.'
        else: bos = 'Net bir cevap alınamadı.'
        if self.uyari == 'acil': yap.append(f'{kimi.upper()} HEMEN ARA: acil bir şey söylemiş olabilir')
        if self.uyari == 'ara': yap.append(f'{kimi} ara')
        if self.uyari == 'istemiyor': yap.append(f'{self.kisi} böyle aranmak istemiyor. Bir daha ajanla arama')
        for q in self.sorular: yap.append(f'Sorusunu cevapla: “{q}”')
        return dict(baslik=f"{self.kisi} {', '.join(baslik)}." if baslik else bos,
                    duyulan=duyulan, supheli=supheli, yap=yap, mesaj=' '.join(self.mesajlar), uyari=self.uyari,
                    sure=round(self.simdi() - self.bas), kayit=self.kayit)
