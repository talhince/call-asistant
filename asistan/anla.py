"""Metin kurallari: istegi cumleye cevirir, babanin cevabini anlar. Tahmin yurutmez; emin degilse None doner."""
import re

KIM = 'Talha'
KALIN, INCE = 'aıou', 'eiöü'


def kucuk(s):
    s = s.replace('İ', 'i').replace('I', 'ı').lower()
    s = s.replace('â', 'a').replace('î', 'i').replace('û', 'u')
    s = re.sub(r"['’`]", '', s)
    return ' '.join(re.sub(r'[^\wçğıöşü]+', ' ', s).split())


# ---------- fiil ekleri ----------
def _son(k):
    return next((h for h in reversed(k) if h in KALIN + INCE), 'e')


def _a(k): return 'a' if _son(k) in KALIN else 'e'
def _i(k): return 'ı' if _son(k) in KALIN else 'i'


def _unlu_govde(k):
    """Unluyle baslayan ek oncesi govde: git->gid, ara->aray, ye->yiy."""
    if k in ('ye', 'de'):
        return k[0] + 'iy'
    if k.endswith(('git', 'et')) and k in ('git', 'et', 'seyret', 'affet'):
        return k[:-1] + 'd'
    return k + 'y' if k[-1] in KALIN + INCE else k


def rica(k): a, i = _a(k), _i(k); return f'{k}m{a}n{i}z{i}'
def yapabilir(k): g, a = _unlu_govde(k), _a(k); return f'{g}{a}bilir misiniz?'
def yapacaksiniz(k): g, a, i = _unlu_govde(k), _a(k), _i(k); return f'{g}{a}c{a}ks{i}n{i}z'
def yapacak(k): g, a = _unlu_govde(k), _a(k); return f'{g}{a}c{a}k'
def yapmayacak(k): a = _a(k); return f'{k}m{a}y{a}c{a}k'


# ---------- istegi cumleye cevir ----------
YALIN = {'al', 'getir', 'gel', 'ara', 'git', 'bırak', 'yap', 'götür', 'aç', 'kapat', 'gönder', 'yatır', 'uğra'}


def _fiil(soz):
    """Son kelimeden fiil govdesi: alsin -> al, almasini soyle -> al, al -> al."""
    s = re.sub(r'\s+(söyle|iste|rica et|ilet|de)$', '', soz)
    son = kucuk(s).split()[-1] if kucuk(s) else ''
    if son in YALIN:
        return son, s
    for kalip in (r'^(.{2,})s[ıiuü]n$', r'^(.{2,})m[ae]s[ıi]n[ıi]$'):
        m = re.match(kalip, son)
        if m and re.search(f'[{KALIN}{INCE}]', m[1]):
            return m[1], s
    return None, s


def istegi_hazirla(metin):
    """-> [{'tur','cumle','ozet','fiil','kontrol'}]"""
    m = ' '.join(metin.replace('\n', ', ').split()).strip(' .!')
    m = re.sub(r'^(babam[ıi]\s+ara(y[ıi]p)?|babama\s+(söyle|de|sor|ilet)(\s+ki)?)\b[\s,:]*', '', m, flags=re.I)
    m = re.sub(r'^(babam|babama)\b[\s,:]*', '', m, flags=re.I)
    parcalar, bekleyen = [], ''
    for p in re.split(r'(\s*[,.;]\s*|\s+ve\s+|\s+bir de\s+)', m):
        aday = bekleyen + p
        k = kucuk(aday)
        if not k or re.fullmatch(r'\s*[,.;]\s*|\s+ve\s+|\s+bir de\s+', p):
            bekleyen = aday if bekleyen else ''
            continue
        if _fiil(aday.strip())[0] or re.search(r'\bkaçta\b|\bne zaman\b|\bsaat kaçta?\b|\bm[ıiuü]$', k):
            parcalar.append(aday.strip(' ,.;')); bekleyen = ''
        else:
            bekleyen = aday
    if bekleyen.strip(' ,.;'):
        parcalar.append(bekleyen.strip(' ,.;'))

    adimlar = []
    for p in parcalar:
        k = kucuk(p)
        if re.search(r'\bkaçta\b|\bne zaman\b|\bsaat kaçta?\b', k):
            if re.search(r'\bgel', k) or k in ('kaçta', 'ne zaman'):
                adimlar.append(dict(tur='saat', cumle='Eve kaçta gelirsiniz?', ozet='gelme saati', fiil='gel', kontrol=False))
            else:
                adimlar.append(dict(tur='saat', cumle=f'{KIM} soruyor: {p}?', ozet=p, fiil='', kontrol=True))
            continue
        soru = re.search(r'^(.*?)(\w+)\s+m[ıiuü]$', p, re.I)
        if soru:
            f = kucuk(soru[2]); on = soru[1].strip()
            if re.search(r'(acak|ecek)$', f): c = f'{on} {f} m{_i(f)}s{_i(f)}n{_i(f)}z?'
            elif re.search(r'[dt][ıiuü]$', f): c = f'{on} {f}n{f[-1]}z m{f[-1]}?'
            else: c = f'{KIM} soruyor: {p}?'
            c = c.strip()
            adimlar.append(dict(tur='evet', cumle=c[0].replace('i', 'İ').upper() + c[1:], ozet=p, fiil='', kontrol=True))
            continue
        fiil, temiz = _fiil(p)
        if fiil:
            nesne = ' '.join(temiz.split()[:-1])
            kontrol = bool(re.search(r'\b(bana|beni|benim|bende|benden)\b|\w{2,}m[ıiuüae]\b', nesne, re.I))
            for a, b in (('bana', 'ona'), ('beni', 'onu'), ('benim', 'onun')):
                nesne = re.sub(rf'\b{a}\b', b, nesne, flags=re.I)
            adimlar.append(dict(tur='evet', fiil=fiil, ozet=nesne, kontrol=kontrol,
                                cumle=f'{KIM} {nesne} {rica(fiil)} rica etti. {yapabilir(fiil).capitalize()}'.replace('  ', ' ')))
        else:
            adimlar.append(dict(tur='evet', cumle=f'{KIM} şunu iletmemi istedi: {p}. Tamam mı?', ozet=p, fiil='', kontrol=True))
    return adimlar


def elle_yazilan(cumle):
    """Kullanicinin kendi yazdigi cumle. Eski istegin ozeti (or. "2 ekmek al") artik gecerli degildir."""
    c = ' '.join(cumle.split()); k = kucuk(c)
    if re.search(r'\bkaçta\b|\bne zaman\b|\bsaat kaç', k):
        gel = re.search(r'\bgel', k)
        return dict(tur='saat', cumle=c, ozet='gelme saati' if gel else c.rstrip(' ?'), fiil='gel' if gel else '')
    if '?' in c or re.search(r'\bm[ıiuü](s[ıiuü]n\w*|y[ıiuü]\w*)?$', k):
        return dict(tur='evet', cumle=c, ozet=c, fiil='')
    return dict(tur='bilgi', cumle=c if c[-1:] in '.!' else c + '.', ozet=c, fiil='')      # soru degil: soyle ve gec


def son_cevap(soz):
    """"Baska bir sey var mi?" cevabi: 'yok' | 'var' | 'mesaj'. Supheliyse 'mesaj': fazladan iletmek, kaybetmekten iyidir."""
    ts = set(kucuk(soz).split())
    dolgu = set('oğlum kızım canım evladım başka bir şey bişey birşey hiç hiçbir de da bu kadar o iyi günler görüşürüz sağ ol sağol sağolun teşekkür teşekkürler ederim eyvallah hadi selam söyle kolay gelsin tamam tamamdır peki olur yani şey ya yav valla size sana'.split())
    if ts & {'yok', 'yoktur', 'hayır'} and not ts - dolgu - {'yok', 'yoktur', 'hayır'}: return 'yok'
    if ts & {'evet', 'var', 'vardı', 'he'} and not ts - dolgu - {'evet', 'var', 'vardı', 'he'}: return 'var'
    if not ts - dolgu and 'söyle' not in ts: return 'yok'      # "sag ol", "bu kadar", "tamam"
    return 'mesaj'


def mesaj(adimlar, baba=True):
    """Baba acmazsa kullanicinin kendisinin gonderebilecegi yazi."""
    p = []
    for a in adimlar:
        if a['tur'] == 'saat' and a['fiil'] == 'gel': p.append('Eve kaçta gelirsin?')
        elif a['tur'] == 'evet' and a['fiil']: p.append(f"{a['ozet']} {yapabilir(a['fiil'])[:-3]}?".strip())
        else: p.append(a['cumle'].replace(f'{KIM} soruyor: ', '').replace(f'{KIM} şunu iletmemi istedi: ', ''))
    m = ' '.join(p)
    return 'Baba, ' + m if baba else m


# ---------- babanin sozu ----------
def _var(k, kalip): return re.search(rf'(?:^| )(?:{kalip})(?= |$)', k) is not None


def niyet(soz):
    """Adimdan bagimsiz durumlar."""
    k = kucuk(soz)
    if _var(k, r'kaza|kazada|kaza yaptım|hastane\w*|ambulans\w*|yangın\w*|imdat|bayıld\w*|acil\w*|kalbim\w*|düştüm|yaralan\w*|polis\w*'):
        return 'acil'
    if _var(k, r'(beni|bizi|böyle|bir daha|sakın) (\w+ )?arama(yın|yınız)?|(konuşmak|konuşmayı) istemiyorum|(robot|makine|yapay zeka)\w* (\w+ )?konuşmam'):
        return 'arama'
    if _var(k, r'ta[lr]\w*ver|\w+ ver bana|\w+y[ıi]ver bana|(ta[lr]h?a\w*|oğlum[au]?|oğlanı|kendisi\w*) (\w+ )?(ver|verin|versene|verir|arasın|gelsin|nerede|konuşayım|konuşacağım|bağla)'):
        return 'ver'
    if _var(k, r'kim bu|kimsin\w*|kimsiniz|kim o|kim arıyor|sen kim\w*|siz kim\w*|sen misin|(robot|makine|gerçek|insan) (mısın|misin|musun|mı|mu|mi)\w*|ta[lr]h?a mı\w*'):
        return 'kim'
    if _var(k, r'(bir|bi) (dakika|saniye|dk)|dur|bekle|bekleyin|hatta kal') and not _var(k, r'sonra|\w*gelirim'):
        return 'bekle'
    if _var(k, r'(ne dedin|ne diyorsun|anlamadım|duyamadım|duymadım|efendim|tekrar (et|söyle))\w*') or k in ('ne', 'ney', 'ha', 'hı', 'nasıl'):
        return 'tekrar'
    if _var(k, r'alo|merhaba|selam|buyur\w*') and len(k.split()) <= 2:
        return 'alo'
    return None


def soru_mu(soz):
    k = kucuk(soz)
    return _var(k, r'hangi\w*|hang|nasıl|neden|niye|nereden|nerede|nereye|ne|neyi|kaç|kaçar|kaç tane|m[ıiuü]|m[ıi]y[ıi]m|m[ıi]s[ıi]n')


EVET = r'evet|evet\w|olur|tamam|tamamdır|peki|pekala|tabi|tabii|tabiki|tabii ki|hallederim|aynen|doğru|doğrudur|he|hee|hı hı|hıhı|oldu|elbette|kesin|anlaştık'
HAYIR = r'hayır|yok|olmaz|yanlış|değil|imkansız|istemem|mümkün değil'
BELIRSIZ = r'belki|bilmiyorum|bakarız|bakarım|bakacağım|galiba|herhalde|unut\w*|emin değilim|belli olmaz|belli değil|sanırım|bilmem'


def evet_mi(soz, fiil=''):
    """True / False / None (anlasilmadi veya belirsiz)"""
    k = kucuk(soz)
    if _var(k, BELIRSIZ):
        return None
    e = _var(k, EVET); h = _var(k, HAYIR)
    if fiil:
        g = _unlu_govde(fiil)
        for t in k.split():
            m = re.match(rf's?(?:{g}|{fiil})(.*)$', t)
            if not m: continue
            ek = m[1]
            if re.match(r'(y?[ae])?m[ae](m|z|y|$)|(y?[ae])?m[ıiuü]yor|mam|mem', ek): h = True
            elif re.search(r'(r[ıiuü]m|r[ıiuü]z|[ae]y[ıi]m|c[ae](ğ[ıi])?m|[ıi]c[ae]m|yorum|d[ıiuü]m|[ae]l[ıi]m|c[ae]ğ[ıi]z|r)$', ek): e = True
    if h and not e and _var(k, r'yok|hayır') and any(re.search(r'([ıiuüae]?r[ıiuü]m|c[ae]ğ[ıi]m|[ıi]c[ae]m)$', t) and not re.search(r'm[ae]y[ae]c|[mM][ae]m$', t) for t in k.split()):
        return None                     # "yok yok ben alirim" gibi: olumsuz baslayip olumlu bitiyor, tekrar sor
    if e and h or not (e or h):
        return None
    return e


# ---------- saat ----------
BIRLER = dict(bir=1, iki=2, üç=3, dört=4, beş=5, altı=6, yedi=7, sekiz=8, dokuz=9)
ADLAR = ['sıfır', 'bir', 'iki', 'üç', 'dört', 'beş', 'altı', 'yedi', 'sekiz', 'dokuz']
EK = r'(?:d[ae]|t[ae]|y[ae]|[ae]|y[ıi]|[ıiuü]|ü|den|dan|ten|tan)?(?:y[ıi]m)?'
GOVDE = {'dörd': 'dört'}


def sayi_adi(n):
    if n < 10: return ADLAR[n]
    onlar = {1: 'on', 2: 'yirmi', 3: 'otuz', 4: 'kırk', 5: 'elli'}[n // 10]
    return onlar + (f' {ADLAR[n % 10]}' if n % 10 else '')


def _sayi(t):
    if t.isdigit(): return int(t)
    m = re.fullmatch(rf'(\d+){EK}', t)
    if m: return int(m[1])
    for ad, n in {**BIRLER, 'on': 10, 'yirmi': 20, 'otuz': 30, 'kırk': 40, 'elli': 50, 'dörd': 4}.items():
        if re.fullmatch(ad + EK, t): return n
    return None


def saat_bul(soz):
    """-> {'metin': 'yedi buçuk', 'dk': 450, 'goreli': bool} ya da None"""
    ham = re.sub(r'(\d{1,2})[.:](\d{2})', r'\1 \2', soz)
    k = kucuk(ham)
    if _var(k, 'yarım') and _var(k, r'saat\w*') : return dict(metin='yarım saat sonra', dk=30, goreli=True)
    ts, sayilar = k.split(), []
    i = 0
    while i < len(ts):
        n = _sayi(ts[i])
        if n is None: i += 1; continue
        j = i
        if n in (10, 20, 30, 40, 50) and i + 1 < len(ts):
            n2 = _sayi(ts[i + 1])
            ciplak = ts[i] in ('on', 'yirmi', 'otuz', 'kırk', 'elli')
            if ciplak and n2 and n2 < 10:
                n += n2; j = i + 1
        sayilar.append((n, i, j)); i = j + 1
    if len(sayilar) == 2 and sayilar[0][0] == 1 and ts[sayilar[1][1]] not in BIRLER:
        sayilar.pop(0)                                 # "bir ikide": bastaki "bir" saat degil
    if not sayilar: return None
    m = re.search(r'(dakika|saat)(ya|e|te|a)?( sonra| içinde)?(?= |$)', k)
    if m and (m[2] or m[3]) and len(sayilar) == 1:
        n, _, j = sayilar[0]
        if j + 1 < len(ts) and ts[j + 1].startswith(('dakika', 'saat')):
            b = 'buçuk' in k
            birim = 60 if m[1] == 'saat' else 1
            return dict(metin=f"{sayi_adi(n)}{' buçuk' if b else ''} {m[1]} sonra", dk=n * birim + (30 if b else 0), goreli=True)
    ceyrek = 'çeyrek' in k
    var, gec = _var(k, r'var|kala'), _var(k, r'geçe|geçiyor|geçer|geçerken')
    if (var or gec) and (ceyrek or len(sayilar) == 2):
        s = sayilar[0][0]; d = 15 if ceyrek else sayilar[1][0]
        if not (0 < s < 25 and d < 60): return None
        ad = sayi_adi(s % 24 or 12)
        e, son = ad, _son(ad)
        if var:
            son_a = 'a' if son in KALIN else 'e'
            e = 'dörde' if ad.endswith('dört') else ad + ('y' if ad[-1] in KALIN + INCE else '') + son_a
            if ad.endswith(' dört'): e = ad[:-1] + 'de'
            t = f"{e} {'çeyrek' if ceyrek else sayi_adi(d)} var"
            return dict(metin=t, dk=(s * 60 - d) % 1440, goreli=False)
        u = {'a': 'ı', 'ı': 'ı', 'o': 'u', 'u': 'u', 'e': 'i', 'i': 'i', 'ö': 'ü', 'ü': 'ü'}[son]
        e = ad[:-1] + 'dü' if ad.endswith('dört') else ad + ('y' if ad[-1] in KALIN + INCE else '') + u
        return dict(metin=f"{e} {'çeyrek' if ceyrek else sayi_adi(d)} geçe", dk=(s * 60 + d) % 1440, goreli=False)
    bucuk = 'buçu' in k
    if len(sayilar) >= 2:
        a, b = sayilar[0][0], sayilar[1][0]
        if len(sayilar) == 2 and 0 < a <= 23 and b in (10, 15, 20, 30, 40, 45, 50) and b > a:
            return dict(metin=f'{sayi_adi(a)} {sayi_adi(b)}', dk=a * 60 + b, goreli=False)
        if len(sayilar) == 2 and 0 < a < b <= a + 2 and b <= 23 and not bucuk:
            return dict(metin=f'{sayi_adi(a)} ile {sayi_adi(b)} arası', dk=a * 60, goreli=False)
        return None  # birden cok sayi: emin degil
    n = sayilar[0][0]
    if not 0 < n <= 24: return None
    if n == 1 and not re.search(r'\bbir(de|e)\b|saat bir|bir (gibi|buçuk)|^(öğlen|öğle|gece|öğleden sonra) bir|^bir$', k): return None  # "bir" cogu zaman saat degildir
    return dict(metin=sayi_adi(n) + (' buçuk' if bucuk else ''), dk=(n * 60 + (30 if bucuk else 0)) % 1440, goreli=False)


def dilimli(soz):
    """saat_bul + gunun bolumu: "oglen bir" -> 13.00, "gece on iki" -> 00.00"""
    s = saat_bul(soz)
    if not s or s['goreli'] or s['dk'] >= 780: return s
    k, dk = kucuk(soz), s['dk'] % 720
    m = re.search(r'\b(sabah|öğlen|öğle|öğleden sonra|akşam|gece)\w*', k)
    if not m or 'arası' in s['metin']: return s
    b = m[1]
    if b == 'sabah': yeni = dk
    elif b in ('öğlen', 'öğle'): yeni = dk if dk >= 600 else dk + 720
    elif b == 'gece': yeni = dk if dk < 360 else dk + 720
    else: yeni = dk + 720
    return dict(s, dk=yeni % 1440, metin=f"{b} {s['metin']}", kesin=True)


def acik_saat(soz):
    """Baska bir soruya cevap verirken soylenen saat ("alirim, yedi gibi"). "Iki ekmek" gibi adetleri saat sanmaz."""
    s = dilimli(soz)
    if not s: return None
    sayi = r'(?:on |yirmi )?(?:bir|iki|üç|dört|dörd|beş|altı|yedi|sekiz|dokuz|on|\d+)'
    if s['goreli'] or _var(kucuk(soz), rf'{sayi} (gibi|buçu\w+|civarı\w*|sular\w+)|{sayi}[dt][ae]|saat {sayi}\w*|\w+ çeyrek (var|kala|geçe)'):
        return s
    return None


_YAKIN = {t: n for n, ts in {'bir': 'birde', 'iki': 'ikide ikiye', 'üç': 'üçte', 'dört': 'dörtte dörde', 'beş': 'beşte beşe', 'altı': 'altıda altıya',
          'yedi': 'yedide yediye', 'sekiz': 'sekiz sekizde sekize', 'dokuz': 'dokuz dokuzda dokuza'}.items() for t in ts.split()}
_YAKIN_DEGIL = {'evde', 'evdeyim', 'eve', 'işte', 'işteyim', 'şimdi', 'neyse', 'belki', 'gelirim', 'geldim', 'yolda', 'yoldayım'}


def saat_tahmin(soz):
    """Yanlis duyulmus saati en yakin sayiya cevirir. YALNIZCA babaya onaylatilacaksa kullanilir."""
    from difflib import SequenceMatcher
    ts = kucuk(soz).split()
    en = (0, None, None)
    for i, t in enumerate(ts):
        if len(t) < 5 or t in _YAKIN_DEGIL: continue
        for ad, n in _YAKIN.items():
            if abs(len(ad) - len(t)) <= 1:
                en = max(en, (SequenceMatcher(None, t, ad, autojunk=False).ratio(), ad, i), key=lambda x: x[0])
    if en[0] < 0.7: return None
    ts[en[2]] = en[1]
    return saat_bul(' '.join(ts))
