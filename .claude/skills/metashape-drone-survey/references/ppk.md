# PPK kamera koordinatları

Çalışma sırası `status → gnss-audit → [ppk-process] → ppk-review → ppk-import --dry-run → ppk-import → quality → align`.
Komutları `msdrone.sh <komut> <config.json> [seçenek]` ile çalıştır. Windows için `msdrone.ps1` kullan.
Ham proje kopyasıyla çalış. YKN ve bağımsız check point akışı devam eder. EXIF ve kaynak dosyalar değişmez.

## Uçuşu tanı

`gnss-audit` açık projenin kamera yollarından uçuş klasörlerini bulur. Her klasördeki GNSS dosyalarını, eksik
fotoğrafları, MRK zamanlarını ve mevcut DJI RTK bayraklarını kontrol eder. `unknown` eksik bilgidir.
MRK/OBS varlığı tek başına geçerli bir PPK çözümü göstermez. Kullanıcıdan hazır sonuç mu, ham veri mi
olduğunu öğren. Standart RTK projesinde PPK komutlarını atla.

## Hazır kamera merkezi listesi

`config.json` içine aşağıdaki alanı ekle. Mutlak yollar kullan.

```json
{
  "ppk": {
    "file": "/Proje/_References/PPK/cameras.csv",
    "crs": "WGS84_ELLIPSOIDAL",
    "allow_float": false,
    "allow_partial": false
  }
}
```

UTF-8 CSV veya TXT. Ayraç virgül, sekme veya noktalı virgül olabilir. Ondalık nokta kullan.
Başlık zorunlu. Aşağıdaki satır yapay örnektir.

```csv
photo,lon,lat,height,sigma_e,sigma_n,sigma_u,quality
DJI_0001.JPG,30.000000,40.000000,450.000,0.023,0.017,0.045,FIX
```

- `photo` tam dosya yolu, tekil dosya adı veya kamera etiketi. Aynı isim farklı klasörlerde varsa tam yolu kullan.
- Boylam ve enlem derece, WGS84 elipsoidal yükseklik metre. Sigma doğu, kuzey, yukarı sırasıyla pozitif metre.
  Projeksiyon koordinatlarını, ortometrik kotları ya da anten konumlarını doğrudan yükleme.
  Kamera merkezine daha önce ofset uygulanmışsa tekrar uygulama. Metashape sensöründe ek GNSS ofseti bulunmadığını kontrol et.
- Çözüm sınıfları FIX, FLOAT, SBAS, DGPS, SINGLE, PPP veya RTKLIB 1–6. Varsayılan olarak yalnız FIX referansları etkin.
  `allow_float` yalnız kullanıcı kaliteyi değerlendirip kabul ederse açılır. Diğer fotoğraflar hizalamada kalır.
  Kısmi listeler varsayılan olarak durdurulur. RTK ve PPK karışık uçuşlarda `allow_partial` ile eksik satırların
  kamera konumları mevcut WGS84 referanslarından korunur. Bu kameraların doğruluğunu ayrıca incele.

## Ham ölçülerden hesap

Sadece doğrulanmış DJI N/E/V (kuzey, doğu, aşağı, mm) formatını kullan.
[DJI PPK iş akışı](https://enterprise-insights.dji.com/blog/ppk-post-processed-kinematics-workflow)
ve [RTKLIB](https://github.com/tomojitakasu/RTKLIB) belgelerine bak.
`setup.sh` veya `setup.ps1` RTKLIB’in `rnx2rtkp` aracını otomatik kurar. Alternatif bir güvenilir kurulum için
`MSD_RNX2RTKP` ortam değişkenine çalıştırıcının tam yolunu yazın. Önce bu değişken, ardından kullanıcıya özel
kurulum, son olarak PATH kontrol edilir. Hazır kamera listesi için RTKLIB gerekmez. Kaynak arşivi ve
çalıştırıcı bu depoda saklanmaz. [RTKLIB lisansı](https://github.com/tomojitakasu/RTKLIB/blob/71db0ffa0d9735697c6adfd06fdf766d0e5ce807/readme.txt#L104) geçerlidir.

```json
{
  "ppk": {
    "max_gap_s": 0.5,
    "flights": [
      {
        "mrk": "/Proje/_Sources/Ucus01/Timestamp.MRK",
        "rover": "/Proje/_Sources/Ucus01/PPKOBS.obs",
        "nav": "/Proje/_Sources/Ucus01/PPKNAV.nav",
        "base": "/Proje/_References/PPK/BASE/base.obs",
        "base_ecef_m": [],
        "offset": "dji_ned_mm"
      }
    ]
  }
}
```

1. Her uçuş için bir kayıt ekle. `base_ecef_m` alanına baz anteni için doğrulanmış jeosantrik X,Y,Z (metre)
   gir. Anten yüksekliği, faz merkezi, datum ve epok uyumunu doğrula. Baz koordinatını tahmin etme.
   Baz ve drone RINEX gözlemleri zaman bakımından örtüşmeli. BIN/RTCM ve sıkıştırılmış veriler önce uygun RINEX'e çevrilmeli.
2. MRK dosyası o uçuşun fotoğraflarıyla aynı klasörde olmalı. MRK poz numarası ile DJI adının son sayısal
   bölümü bire bir eşleşmeli (ör. DJI_20250907144410_0001_V.JPG). Eksik veya yinelenen pozlarda dur.
3. `ppk-process` RTKLIB kinematik modunu (`-p 2 -d 6 -r X Y Z`) kullanır. Diğer ayarlar yüklü RTKLIB
   sürümünün varsayılanlarıdır. Çıkış GPST hafta ve saniye, WGS84 enlem, boylam, elipsoidal yükseklik olmalıdır.
   Çekim anında komşu iki ölçü arasındaki doğrusal enterpolasyon için en fazla 0,5 s aralık kabul edilir.
   İki ölçünün daha düşük çözüm sınıfını ve eksen başına büyük sigmayı kullanır. Bu değerler zamanlama,
   enterpolasyon ve ofset belirsizliklerini içermez. Ofset `dji_ned_mm` için V yükseklikten çıkarılır.
   `zero_confirmed` yalnız bütün ofsetler sıfırsa ve bunun uygunluğu doğrulanmışsa kullanılabilir.
4. Yeni `ppk-*/` alt klasöründe her uçuş için POS ve günlük, tüm uçuşlar için `cameras.csv` oluşur.
   `ppk-process.json` içindeki `file` yolunu `ppk.file` olarak yaz, koordinat sistemini doğrulayıp
   `ppk.crs` alanını hazır liste örneğindeki gibi ayarla. Yeniden hesaplamak için `ppk.file` alanını boşalt.

## İnceleme ve aktarım

- `ppk-review` raporunda FIX oranını, uçuş başına çözüm sınıflarını, en büyük sigmaları, eşleşmeyen fotoğrafları
  ve WGS84 referanslarına göre konum farklarını incele. Büyük veya sistematik farklarda datum, zaman,
  anten ofseti, eksen sırası ve fotoğraf eşleşmesini kontrol etmeden devam etme.
- `ppk-import <config.json> --dry-run` ile doğrula. Ardından `ppk-import <config.json>` kamera referanslarını
  kaydeder. Eski referanslar `ppk-before-*.json` içinde tutulur. Bu dosya tam proje yedeğinin yerini tutmaz.
- `optimize.use_camera_reference` açıkken PPK kameralarının ayrı doğrulukları ve çözüm sınıfları korunur.
  Son doğruluğu bağımsız check point'lerle değerlendir. FIX tek başına doğruluk kanıtı değildir.
- Türkiye dahil Romanya dışındaki projelerde hedef yatay ve düşey sistemi kullanıcıdan al.
  Stereo70, H_MN ve sınır EPSG varsayılanlarını otomatik kullanma.
