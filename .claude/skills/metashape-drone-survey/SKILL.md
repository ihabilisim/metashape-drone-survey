---
name: metashape-drone-survey
description: Agisoft Metashape Professional 2.1 ile drone fotogrametri işleme hattı (PPK, RTKLIB, GNSS, RINEX, MRK, Image Quality, Align Photos, YKN/GCP marker, check point, camera optimization, MASTER_FINAL_ALIGNMENT, 4 PART, point cloud, ground classification, Stereo70 + H_MN, DEM, Arc/Info ASCII Grid). Kullanıcı drone ölçülerini/fotoğraflarını işlemek, dengelemek, render almak, hizalamak, YKN/marker/check point, nokta bulutu, zemin sınıflandırma, DEM/ASC ya da Metashape/Agisoft dediğinde, yalnız tek bir adımı istese bile bu skill'i kullan. Kullanıcı yalnız "Yeni Projeye Başla" (İngilizce "Start New Project") yazdığında da (başka ayrıntı vermese bile) bu skill'i kullan ve proje klasörünü sor. Kurulum ("Kur"), Metashape yolunun ayarlanması ve kamulaştırma ya da başka bir sınır dosyasıyla (DXF/DWG) tie point temizliği için de kullan.
compatibility: macOS (denendi), Windows ve Linux (denenmedi), Agisoft Metashape Professional 2.1.x (lisanslı). Ek Python paketi gerekmez.
---

# Metashape drone ölçü hattı

Scriptler Metashape'in kendi Python'unda, arayüz olmadan çalışır:

```bash
<skill>/scripts/msdrone.sh <komut> <config.json> [seçenek]
```

Windows'ta: `powershell -ExecutionPolicy Bypass -File <skill>\scripts\msdrone.ps1 <komut> <config.json>`.

**RTKLIB ve Metashape kurulumu** — Kurucu PPK için `rnx2rtkp` aracını otomatik kurar. Çıktıda RTKLIB yolunu doğrula.

**Metashape yolu:** ilk kullanımda `scripts/setup.sh` (Windows: `setup.ps1`) çalıştır, bulunan yolu kullanıcıya göster ve
onaylat (örn. `/Applications/MetashapePro.app`, `C:\Program Files\Agisoft\Metashape Pro\metashape.exe`). Başka yerdeyse
`--set "<yol>"` (Windows: `-Set`).

Her komut `[MSD] OK`, `[MSD] STOP <neden>` ya da `[MSD] ERROR` ile biter. STOP beklenen bir durmadır: nedeni
kullanıcıya söyle, eşiği gevşetip ya da adımı atlayıp geçme. Raporlar `<proje>_msdrone/`, loglar config'in yanındaki `logs/`.

## İşlem sırası
**Her projede önce `references/islem-sirasi.md` dosyasını oku ve o sırayı izle**; kullanıcıya adımları yeniden sorma.

Çalışma klasörü: `_Sources` (fotoğraflar), `_Project` (`.psx`, `config.json`, MASTER, raporlar),
`_References` (YKN listeleri), `_DataExport` (teslim; varsa `DEM_1m.asc` buraya yazılır).

## Başlamadan
**Yeni proje** (kullanıcı projeye başladığını söylüyor ya da `.psx` yolu vermiyor): önce
[references/proje-baslangic.md](references/proje-baslangic.md) dosyasını oku ve oradan başla; ilk işin proje klasörünü sormak.

Proje hazırsa:
1. Kullanıcı projeyi kaydedip **Metashape'te kapatmış olmalı**.
2. `assets/config.example.json` dosyasını `_Project/config.json` olarak kopyalayıp doldur. Bilmediğin değeri uydurma:
   `_References` içindeki dosya adlarına ve ilk satırlarına bak, check point adlarını kullanıcıdan al.
3. `status` çalıştır; hangi adımda kalındığını buradan anla, yapılmış adımı tekrarlama.
4. `.psx` + `.files` yedeği olup olmadığını sor.

Uzun komutları (align, cloud, dem) arka planda çalıştır; büyük setlerde saatler sürer.
`optimize` ve `transform` sonrasında RMSE tablosunu kullanıcıya göster. Check point hatası kontrolün 2-3 katıysa ya da
10 cm'yi aşıyorsa dur, hatalı YKN/pini ara. `export-asc` PART bindirme farkının medyanı birkaç cm olmalı.

## GNSS ve PPK
Yeni projede `status` sonrası `gnss-audit` çalıştır. PPK için [ppk.md](references/ppk.md) adımlarını hizalamadan önce izle.
Kamera koordinatları ve YKN listelerini ayrı işle. Romanya dışında hedef datum, yükseklik ve sınır CRS ayarlarını doğrula.

## Marker işaretleme (adım 4)
Kodlu hedef yoksa markerları görüntüden sen işaretlersin.
1. `import-ykn` BLh listesinden markerları oluşturur (kullanıcı elle içe aktardıysa gerek yok).
2. `markers-preview` → `<proje>_msdrone/crops/*.jpg` ve `crops.json`. İlk tur geniş penceredir (1200 px).
3. Her kırpımı Read ile aç. YKN hedefinin merkezini kırpım pikselinde bul (sol üst 0,0). Kaba konumları
   `{"<crop_id>": [x, y]}` olarak yaz ve `markers-set picks.json --approx`.
4. `markers-preview <config> 200` (5x büyütülmüş) → merkezi hassas seç → `markers-set picks.json` (pinli).
5. Her YKN'de 6-10, farklı hat ve konumlardan pinli fotoğraf hedefle. **Hedefi açıkça göremiyorsan `null` yaz**: tahmini konuma pin
   koymak bütün dengelemeyi bozar. Belirsiz olanları kullanıcıya Metashape'te işaretlemesi için listele.

## YKN incelemesi (optimize'den sonra, save-master'dan önce)
Kullanıcıdan bütün fotoğrafları gözden geçirmesini isteme; denetimi sen yap, yalnız çözemediğini götür.
1. `review` çalıştır. Hatası diğerlerinden yüksek, pini az ya da piksel sapması büyük YKN'ler için
   `<proje>_msdrone/inceleme/INCELEME.md` ve her pinin artılı görseli oluşur (en bozuk en üstte).
2. Listenin ilk YKN'sinin görsellerini Read ile aç. Artı hedefin merkezinde değilse doğru merkezi görsel pikselinde
   ver: `{"<crop_id>": [x, y]}`; hedef seçilemiyorsa o pini kaldır: `{"<crop_id>": "sil"}` → `markers-set`.
   Kimlikler `review.json` içindedir.
3. `optimize <config> --no-gradual` (tie point'ler ikinci kez temizlenmesin) → `review`. Tek hatalı pin diğer YKN'leri
   de yüksek gösterebilir; bu yüzden her turda en üsttekinden başla.
4. Pin doğru görünüyor ama hata yüksek kalıyorsa dur ve kullanıcıya söyle: "Şu YKN'nin görsellerini sen incele",
   nedeni ve klasör yolunu ver. Metashape'te marker'a sağ tık → *Filter Photos by Markers* ile açabilir;
   düzeltip kaydedip kapatınca 3. adımı tekrarla.
5. **Check point pinini yalnız artı hedeften açıkça kaymışsa düzelt.** Hata küçülsün diye oynatmak bağımsız denetimi yok eder.

Belirli bir noktaya bakmak için: `review <config> YKN-12`. Eşikler `review` ayarındadır.

## Sınır dosyası (kamulaştırma ya da başka alan)
`align` bitip kontrol edildikten sonra sor: **"Sınır dosyasını yüklemek ister misiniz? (DXF ya da DWG)"** Hayırsa geç.
1. Dosyayı `_References` altında iste; yolunu `boundary.file`'a yaz. Koordinat sistemi Stereo70 değilse `boundary.epsg`.
2. YKN pinleme ve `checkpoints` bittikten sonra, `optimize`'den önce: `boundary-clean <config> --dry-run`.
   Birden çok katman varsa hangisinin sınır olduğunu sor → `boundary.layers`. Poligon kapalı olmalı.
3. Deneme çıktısını kullanıcıya göster: silinecek oran ve **check point hatası temizliksiz → temizlikli**.
4. Kötüleşme yoksa `boundary-clean <config>`. STOP verirse silinmez: `boundary.buffer_m` büyütülüp yeniden denenebilir
   ya da temizlik atlanır. Sınır dışındaki tie point'ler dengelemeye katkı verir; küçük test setinde temizlik
   check point hatasını 4 cm'den 1,2 m'ye çıkardı.

DWG, ancak ODA File Converter (ya da `dwg2dxf`) kuruluysa okunur; yoksa kullanıcıdan DXF olarak kaydetmesini iste.

## Sınırlar
- Metashape 2.1 DEM'i veri çözünürlüğünde kurar; 1 m grid ASC export'ta uygulanır.
- PART'lar alanın uzun ekseni boyunca eşit uzunlukta, bindirmeli kesilir; kıvrımlı koridorda bazıları boşa düşebilir.
- Gradual selection tie point siler; MASTER'dan önceki yedek yoksa geri alınamaz.
- Ground classification'da "Low Points" hedefi script arayüzünde yoktur.
