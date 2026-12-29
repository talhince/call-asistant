# Ses kablosunu kurma (VB-CABLE)

Ajanın sesini WhatsApp'a mikrofon gibi veren küçük, ücretsiz bir sürücü. İsteyen bağış yapıyor.

## Kur
1. https://vb-audio.com/Cable/ adresini aç, Windows için olan "VB-CABLE Driver" dosyasını indir (adı `VBCABLE_Driver_Pack` ile başlar).
2. Zip'e sağ tıkla, "Tümünü ayıkla" de. Zip'in içinden doğrudan çalıştırma.
3. Çıkan klasörde `VBCABLE_Setup_x64.exe` dosyasına sağ tıkla, "Yönetici olarak çalıştır" de, "Install Driver"a bas.
4. Bilgisayarı yeniden başlat.

## Hemen ardından düzelt
Kurulum, Windows'un hoparlörünü ve mikrofonunu kendiliğinden kabloya çevirebilir. O zaman hiçbir yerden ses gelmez, öteki uygulamalarda mikrofonun çalışmaz.
1. Ayarlar > Sistem > Ses'i aç.
2. Çıkış: kendi kulaklığını veya hoparlörünü seç ("CABLE Input" değil).
3. Giriş: kendi mikrofonunu seç ("CABLE Output" değil).

## Kontrol et
1. `DENEME-AC.bat` dosyasını çalıştır, http://localhost:4850/ara adresini aç.
2. "Hazır mı, kontrol et"e bas. "Hazır: ajanın sesi kablodan geçiyor" yazmalı.

## WhatsApp Web'de mikrofonu seç (kendi tarayıcında)
1. web.whatsapp.com açıkken adres çubuğunun solundaki simgeye bas, Mikrofon'a gir.
2. Mikrofon izni ver. Aramadan önce arama ekranındaki "Mikrofonu kabloya al" düğmesine bas, WhatsApp sekmesini kapatıp yeniden aç. İşin bitince "Mikrofonumu geri ver"e bas.
3. Seçenek orada yoksa arama ekranındaki mikrofon menüsüne bak.

Kendin normal konuşacağın zaman aynı yerden kendi mikrofonuna geri dön.

## Kaldırmak istersen
Aynı `VBCABLE_Setup_x64.exe`yi yönetici olarak çalıştır, "Remove Driver"a bas, yeniden başlat.
