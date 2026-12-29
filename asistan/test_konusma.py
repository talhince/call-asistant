import datetime as dt, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import anla
from konusma import Konusma

def yurut(istek, *sozler, ham=False):
    k = Konusma(anla.istegi_hazirla(istek)); s = [k.basla()]
    for x in sozler: s.append(k.sustu() if x is None else k.duy(x))
    if not ham and k.son and not k.bitti: k.sustu()     # son soruya cevap vermeyen testler: sessizlikle kapanir
    return k, s, k.rapor(dt.datetime(2026, 12, 29, 17, 0))
EKMEK = 'babam 2 ekmek alsın, kaçta gelir'

class Istek(unittest.TestCase):
    def c(self, m): return [a['cumle'] for a in anla.istegi_hazirla(m)]
    def test_ornekler(self):
        for m, b in {
            EKMEK: ['Talha 2 ekmek almanızı rica etti. Alabilir misiniz?', 'Eve kaçta gelirsiniz?'],
            'babamı ara 2 ekmek alsın': ['Talha 2 ekmek almanızı rica etti. Alabilir misiniz?'],
            'babama söyle ekmek ve süt alsın ve ne zaman gelecek': ['Talha ekmek ve süt almanızı rica etti. Alabilir misiniz?', 'Eve kaçta gelirsiniz?'],
            '2 ekmek, 1 süt al': ['Talha 2 ekmek, 1 süt almanızı rica etti. Alabilir misiniz?'],
            'beni okuldan alsın': ['Talha onu okuldan almanızı rica etti. Alabilir misiniz?'],
            'markete gitsin': ['Talha markete gitmenizi rica etti. Gidebilir misiniz?'],
            'annemi arasın': ['Talha annemi aramanızı rica etti. Arayabilir misiniz?'],
            'süt almasını söyle': ['Talha süt almanızı rica etti. Alabilir misiniz?'],
            'faturayı yatırdı mı': ['Faturayı yatırdınız mı?'],
            'akşam yemeğe gelecek mi': ['Akşam yemeğe gelecek misiniz?'],
        }.items(): self.assertEqual(self.c(m), b, m)
    def test_kontrol(self):
        self.assertTrue(anla.istegi_hazirla('annemi arasın')[0]['kontrol'])
        self.assertFalse(anla.istegi_hazirla(EKMEK)[0]['kontrol'])

class Saat(unittest.TestCase):
    def test_saatler(self):
        for s, b in {'Yedi gibi.': 'yedi', 'yedi buçukta gelirim': 'yedi buçuk', 'Sekize çeyrek var.': 'sekize çeyrek var',
            'yediyi on geçe': 'yediyi on geçe', 'on birde': 'on bir', 'on iki buçuk': 'on iki buçuk', "7'de": 'yedi', '19.30 gibi': 'on dokuz otuz',
            'yarım saate gelirim': 'yarım saat sonra', 'on dakikaya oradayım': 'on dakika sonra', 'iki saat sonra': 'iki saat sonra', 'bir saate gelirim': 'bir saat sonra',
            'yedi sekiz gibi': 'yedi ile sekiz arası', 'Dörtte': 'dört', 'dörde çeyrek var': 'dörde çeyrek var', 'saat bir gibi': 'bir',
            'akşam altıda evdeyim': 'altı', 'Tamam oğlum alırım, yedi gibi evdeyim.': 'yedi', 'on sekiz otuz': 'on sekiz otuz', 'ona doğru':'on', 'bir ikide': 'iki', 'bir iki gibi': 'bir ile iki arası'}.items():
            r = anla.saat_bul(s); self.assertIsNotNone(r, s); self.assertEqual(r['metin'], b, s)
        for s in ['Bir bakayım.', 'Belli olmaz.', 'Evet.', 'yedi dokuz beş', 'Birazdan.', 'Bir dakika.']: self.assertIsNone(anla.saat_bul(s), s)

    def test_tahmin(self):
        for s, b in {'Tekilde.': 'sekiz', 'Öteki şey sekizte': 'sekiz', 'Ötekize çeyrek var gibi.': 'sekize çeyrek var'}.items(): self.assertEqual(anla.saat_tahmin(s)['metin'], b, s)
        for s in ['Evdeyim.', 'Birazdan gelirim.', 'Şimdi çıkıyorum.', 'Bilmiyorum oğlum.', 'İşler yoğun.', 'Belli olmaz.', 'Akşama doğru.']: self.assertIsNone(anla.saat_tahmin(s), s)
        k, s, r = yurut(EKMEK, 'evet', 'Tekilde.', 'Evet.'); self.assertEqual(s[2], 'Sekiz dediniz, doğru mu?')

class Evet(unittest.TestCase):
    def test(self):
        for s in ['Alırım.', 'Salırım.', 'Evet.', 'Tamam oğlum.', 'Olur olur.', 'Alacağım.', 'Alayım', 'Peki.', 'Aldım bile.', 'alırız']: self.assertIs(anla.evet_mi(s, 'al'), True, s)
        for s in ['Hayır, alamam.', 'Yok.', 'Almam.', 'Olmaz.', 'Alamayacağım.', 'Alamıyorum', 'almayacağım']: self.assertIs(anla.evet_mi(s, 'al'), False, s)
        for s in ['Bakarız.', 'Belki.', 'Tamam ama alamam.', 'İşteyim.', 'Bilmiyorum.', 'unuturum']: self.assertIsNone(anla.evet_mi(s, 'al'), s)

class Akis(unittest.TestCase):
    def test_duz(self):
        k, s, r = yurut(EKMEK, 'Alırım.', 'Yedi gibi.', 'Doğru.')
        self.assertTrue(k.bitti); self.assertEqual(s[2], 'Yedi dediniz, doğru mu?')
        self.assertEqual(s[3], "Anladım, 2 ekmek alacaksınız, saat yedi gibi geleceksiniz. Talha'ya iletmek istediğiniz başka bir şey var mı?")
        self.assertEqual(r['baslik'], 'Baban 2 ekmek alacak, saat yedi (muhtemelen 19.00) gibi gelecek.'); self.assertEqual(r['yap'], [])
    def test_saat_onceden(self):
        for x in ['Aldırım yedi gibi.', 'Alırım, yedide gelirim.', 'Tamam, saat yedi.']:
            k, s, r = yurut(EKMEK, x, 'Evet.'); self.assertEqual(s[1], 'Tamam. Yedi dediniz, doğru mu?', x); self.assertTrue(k.bitti)
        for x in ['İki ekmek alırım.', 'Tamam iki tane alırım.', 'Alırım.', 'Olur bir tane alırım.']:
            self.assertEqual(yurut(EKMEK, x)[1][1], 'Tamam. Eve kaçta gelirsiniz?', x)
    def test_rapor_saati(self):
        for su, soz, b in [((20, 20), 'on iki', '00.00'), ((10, 0), 'on iki', '12.00'), ((17, 0), 'yedide', '19.00'), ((22, 0), 'saat birde', '01.00'),
                           ((14, 0), 'iki buçuk', '14.30'), ((12, 10), 'on iki buçuk', '12.30'), ((17, 0), 'on dokuz otuz', '19.30')]:
            k = yurut(EKMEK, 'evet', soz, 'doğru')[0]; self.assertIn(f'(muhtemelen {b})', k.rapor(dt.datetime(2026, 12, 29, *su))['baslik'], soz)
        k = yurut(EKMEK, 'evet', 'yedide', 'doğru')[0]; self.assertNotIn('muhtemelen', k.rapor(dt.datetime(2026, 12, 29, 20, 21))['baslik'])
    def test_gercek_arama(self):
        # gercek aramada yanlis anlasilmis cumleler
        self.assertIsNone(anla.evet_mi('Yok yok ben arım.', 'al')); self.assertIsNone(anla.evet_mi('Yok yok ben alırım.', 'al'))
        for x in ['Yok.', 'Hayır, alamam.', 'Yok almam.', 'Yok almayacağım.', 'Yav almayacağım.']: self.assertIs(anla.evet_mi(x, 'al'), False, x)
        k, s, r = yurut(EKMEK, 'Alırım.', 'Gelmeyeceğim.', 'Evet.')
        self.assertEqual(s[2], 'Gelmeyeceksiniz, doğru mu?'); self.assertEqual(r['baslik'], 'Baban 2 ekmek alacak, gelmeyecek.'); self.assertIn('gelmeyeceksiniz', s[3])
        k, s, r = yurut(EKMEK, 'Alırım.', 'Gelmeyeceğim.', 'Yok, yedide geleceğim.', 'Evet.'); self.assertIn('yedi', r['baslik'])
        k, s, r = yurut(EKMEK, 'Alırım.', 'Öğlen bir.', 'Evet.')
        self.assertEqual(s[2], 'Öğlen bir dediniz, doğru mu?'); self.assertIn('öğlen bir (13.00) gibi gelecek', r['baslik'])
        k, s, r = yurut(EKMEK, 'Hayır, alamam.', 'gece on ikide', 'Evet.'); self.assertIn('00.00', r['baslik']); self.assertIn('2 ekmek almayacaksınız', s[-1])
        for x, b in {'akşam yedide': 1140, 'sabah dokuzda': 540, 'öğlen on ikide': 720, 'gece on birde': 1380, 'akşam yedi buçukta': 1170}.items(): self.assertEqual(anla.dilimli(x)['dk'], b, x)
    def test_son_soru(self):
        B = (EKMEK, 'Alırım.', 'Yedide.', 'Evet.'); V = 'Tamamdır, iletiyorum. İyi günler.'
        for x in ['Yok.', 'Hayır.', 'Yok oğlum, sağ ol.', 'Başka bir şey yok.', 'Sağ ol.', 'Bu kadar.', None]:
            k, s, r = yurut(*B, x, ham=True); self.assertEqual(s[-1], V, x); self.assertTrue(k.bitti); self.assertEqual(r['mesaj'], '')
        k, s, r = yurut(*B, 'Çöpü atsın.', ham=True); self.assertFalse(k.bitti); self.assertEqual(s[-1], ''); self.assertEqual(k.sinir, 3)
        self.assertEqual(k.duy('Bir de kapıyı kilitlesin.'), ''); self.assertEqual(k.sustu(), V); self.assertEqual(k.rapor()['mesaj'], 'Çöpü atsın. Bir de kapıyı kilitlesin.')
        k, s, r = yurut(*B, 'Evet var.', 'Annesini arasın.', None, ham=True); self.assertEqual(s[-3], 'Buyurun, dinliyorum.'); self.assertEqual(s[-1], V); self.assertEqual(r['mesaj'], 'Annesini arasın.')
        k, s, r = yurut(*B, 'Yok ama geç kalmasın.', None, ham=True); self.assertEqual(r['mesaj'], 'Yok ama geç kalmasın.')
        k, s, r = yurut(*B, 'Dersini çalışsın.', 'Yok bu kadar.', ham=True); self.assertEqual(s[-1], V); self.assertEqual(r['mesaj'], 'Dersini çalışsın.')
        k, s, r = yurut(*B, 'Oğlum kaza oldu.', ham=True); self.assertEqual(r['uyari'], 'acil')
        self.assertIn('alacak', r['baslik']); self.assertEqual(r['supheli'], [])
    def test_elle_yazilan(self):
        E = anla.elle_yazilan; V = 'Tamamdır, iletiyorum. İyi günler.'
        for c, t in {'Ali bu bir test, birazdan Discorda geliyorum': 'bilgi', 'Eve kaçta geleceksin?': 'saat', 'Bugün geliyor musun?': 'evet', 'Akşam maç var mı': 'evet', 'Süt alır mısın?': 'evet'}.items(): self.assertEqual(E(c)['tur'], t, c)
        k = Konusma([E('Ali, birazdan Discorda geliyorum')], kisi='Arkadaşın'); b = k.basla()
        self.assertEqual(b, "Merhaba, ben Talha'nın yapay zeka asistanıyım. Ali, birazdan Discorda geliyorum. Talha'ya iletmek istediğiniz başka bir şey var mı?")
        self.assertIn('birazdan Discorda geliyorum', k.duy('Ney?')); k.duy('Tamam bekliyorum.'); self.assertEqual(k.sustu(), V)
        r = k.rapor(); self.assertEqual(r['baslik'], 'Haberin iletildi.'); self.assertEqual(r['mesaj'], 'Tamam bekliyorum.'); self.assertEqual(r['supheli'], []); self.assertNotIn('ekmek', str(r))
        k = Konusma([E('Birazdan geliyorum')]); k.basla(); k.sustu(); self.assertIn('cevap gelmedi', k.rapor()['baslik'])
        ek = anla.istegi_hazirla(EKMEK); k = Konusma([ek[0], E('Ben geç geleceğim')], kisi='Arkadaşın'); k.basla(); s = k.duy('Alırım.')
        self.assertEqual(s, "Anladım, 2 ekmek alacaksınız. Ben geç geleceğim. Talha'ya iletmek istediğiniz başka bir şey var mı?"); self.assertEqual(k.rapor()['baslik'], 'Arkadaşın 2 ekmek alacak.')
        k = Konusma([E('Ben geç geleceğim'), ek[1]]); self.assertTrue(k.basla().endswith('Ben geç geleceğim. Eve kaçta gelirsiniz?')); self.assertEqual(k.duy('Yedide.'), 'Yedi dediniz, doğru mu?')
        k = Konusma([ek[0], E('Ben geç geleceğim')]); k.basla(); k.duy('Mavi araba.'); self.assertIn('Ben geç geleceğim.', k.duy('Hava güzel.')); self.assertTrue(k.son)
        k = Konusma([E('Bugün geliyor musun?')], kisi='Arkadaşın'); k.basla(); k.duy('Evet.'); self.assertIn('Bugün geliyor musun?” için evet dedi', k.rapor()['baslik'])
    def test_calma_suresi(self):
        t = [0]; k = Konusma(anla.istegi_hazirla(EKMEK), lambda: t[0]); t[0] = 400; k.basla(); self.assertNotIn('Süremiz', k.duy('Alırım.')); self.assertEqual(k.rapor()['sure'], 0)
    def test_duzeltme(self):
        k, s, r = yurut(EKMEK, 'Evet.', 'Yedide.', 'Yok, sekizde.', 'Evet.')
        self.assertEqual(s[3], 'Sekiz dediniz, doğru mu?'); self.assertIn('sekiz', r['baslik'])
    def test_iki(self):
        k, s, r = yurut(EKMEK, 'Olur', 'İkide', 'evet'); self.assertEqual(s[2], 'İki dediniz, doğru mu?')
    def test_soru(self):
        k, s, r = yurut(EKMEK, 'Hangi ekmek?', 'Tamam alırım.', 'altıda', 'doğru')
        self.assertIn('Bunu bilmiyorum', s[1]); self.assertEqual(r['yap'], ['Sorusunu cevapla: “Hangi ekmek?”']); self.assertIn('2 ekmek alacak', r['baslik'])
    def test_kim(self):
        k, s, r = yurut(EKMEK, 'Oğlum sen misin?', 'Kim bu?'); self.assertIn('Ben Talha değilim', s[1]); self.assertIn('Ben Talha değilim', s[2]); self.assertFalse(k.bitti)
    def test_ver(self):
        for x in ["Talayı ver bana.", "Talayıver bana.", "Talha'yı ver", 'Sen kimsin, Talha nerede?', 'Oğlumu ver', 'Kalayı ver bana.']:
            k, s, r = yurut(EKMEK, x); self.assertTrue(k.bitti, x); self.assertEqual(r['uyari'], 'ara', x)
    def test_acil(self):
        k, s, r = yurut(EKMEK, 'Oğlum kaza oldu.'); self.assertEqual(r['uyari'], 'acil'); self.assertTrue(k.bitti)
        self.assertEqual(yurut('kazak alsın', 'Kazak alırım')[2]['uyari'], None)
    def test_istemiyor(self): self.assertEqual(yurut(EKMEK, 'Beni böyle arama.')[2]['uyari'], 'istemiyor')
    def test_red(self):
        k, s, r = yurut(EKMEK, 'Hayır, alamam.', 'yedide', 'evet'); self.assertIn('2 ekmek almayacak', r['baslik']); self.assertIn('2 ekmek almayacaksınız', s[-1])
    def test_anlasilmadi(self):
        k, s, r = yurut(EKMEK, 'Hava güzel.', 'Mavi araba.', 'yedide', 'evet'); self.assertNotIn('ekmek', r['baslik']); self.assertIn('2 ekmek al', r['supheli'])
    def test_onaysiz_saat_kesin_yazilmaz(self):
        k, s, r = yurut(EKMEK, 'evet', 'yedide', 'hmm şey', 'araba'); self.assertTrue(k.son); self.assertIn('gelme saati', r['supheli'])
    def test_sus(self):
        k, s, r = yurut(EKMEK, None, None); self.assertTrue(k.bitti); self.assertEqual(r['baslik'], 'Net bir cevap alınamadı.')
    def test_bekle(self): self.assertEqual(yurut(EKMEK, 'Bir dakika.')[1][1], '')
    def test_sure(self):
        t = [0]; k = Konusma(anla.istegi_hazirla(EKMEK), lambda: t[0]); k.basla(); t[0] = 200; self.assertIn('Süremiz', k.duy('evet'))

if __name__ == '__main__': unittest.main()
