# Baba Asistanı

Bilgisayarda çalışan Türkçe bir telefon asistanı. "Babam 2 ekmek alsın, kaçta gelir" yazarsın; ajan arar, yapay zeka olduğunu söyler, isteği iletir, cevabı dinler ve sana kısa bir rapor yazar.

Ses tanıma ve seslendirme tamamen bilgisayarda yapılır, ekran kartı ve ücretli servis gerekmez.

## Örnek konuşma

> **Ajan:** Merhaba, ben Talha'nın yapay zeka asistanıyım. Talha 2 ekmek almanızı rica etti. Alabilir misiniz?
> **Karşı taraf:** Alırım.
> **Ajan:** Tamam. Eve kaçta gelirsiniz?
> **Karşı taraf:** Yedi gibi.
> **Ajan:** Yedi dediniz, doğru mu?
> **Karşı taraf:** Evet.
> **Ajan:** Anladım, 2 ekmek alacaksınız, saat yedi gibi geleceksiniz. Talha'ya iletmek istediğiniz başka bir şey var mı?

**Rapor:** Baban 2 ekmek alacak, saat yedi (muhtemelen 19.00) gibi gelecek.

## Nasıl çalışır

| Parça | Dosya | Ne yapar |
|---|---|---|
| Anlama | `asistan/anla.py` | İsteği cümleye çevirir; cevaptaki evet/hayır ve saatleri bulur |
| Akış | `asistan/konusma.py` | Sorar, saati onaylatır, rapor çıkarır |
| Ses | `asistan/ses.py` | Seslendirme (Clarvia tiny) ve yazıya çevirme (ufakzeka-kulak) |
| Ses taşıma | `asistan/telefon.py` | Hoparlöre gideni dinler, ajanın sesini sanal kabloya verir |
| Arama | `asistan/whatsapp.py` | WhatsApp Web'i ayrı bir Chrome penceresinde açar, arar, kapatır |
| Ekran | `asistan/sunucu.py` | Yalnızca bu bilgisayardan açılan sayfa (localhost:4850) |

Tasarım tercihleri:
- Ajan yalnızca hazır kalıplarla konuşur; dil modeli kullanılmaz, bu yüzden kendi kendine bilgi uyduramaz.
- Her saat tekrar edilip onaylatılır. Emin olmadığı yeri raporda "emin değilim" diye yazar.
- Ses diske kaydedilmez. Ajan her aramada yapay zeka olduğunu söyler.

## Kurulum (Windows, Python 3.11)

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -r asistan\gereksinimler.txt
.venv\Scripts\python model_indir.py
```

Sonra `DENEME-AC.bat` dosyasını çalıştır. Açılan deneme ekranında kimse aranmaz, karşı tarafı sen canlandırırsın. Gerçek arama için Google Chrome ve sanal ses kablosu gerekir: [KABLO-KURULUM.md](KABLO-KURULUM.md).

Asistanın kimin adına konuştuğu `asistan/anla.py` içindeki `KIM` değeridir.

Testler: `.venv\Scripts\python -X utf8 asistan\test_konusma.py`

## Sınırlar ve uyarılar

- **WhatsApp otomatik aramalara izin vermiyor** ([açıklama](https://faq.whatsapp.com/361005896189245)). Arama kısmı kişisel bir denemedir, hesabın kısıtlanabilir. WhatsApp ile bir bağı yoktur.
- Aradığın kişiye yapay zekayla konuşacağını ve sözlerinin yazıya çevrileceğini önceden söyle, onayını al.
- Uzun ve hızlı konuşmalarda yazıya çevirme hata yapabilir.
- `whatsapp-profil/` klasöründe WhatsApp oturumun durur; kimseyle paylaşma.

## Kullanılan modeller

- Seslendirme: [Clarvia TTS tiny](https://huggingface.co/wite-tech/clarvia-tts-tiny) (Apache 2.0)
- Yazıya çevirme: [ufakzeka-kulak](https://huggingface.co/ufakai/ufakzeka-kulak) (Apache 2.0)

Modeller bu depoda bulunmaz, `model_indir.py` ile kaynağından indirilir.

## Lisans

Bu deponun kodu [MIT lisansıyla](LICENSE) paylaşılır. Ses modelleri kendi lisanslarına (Apache 2.0) bağlıdır.
