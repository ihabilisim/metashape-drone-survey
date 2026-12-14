---
name: metashape-drone-survey
description: Agisoft Metashape Professional 2.1 ile drone fotogrametri işleme hattı (Image Quality, Align Photos, YKN/GCP marker, check point, camera optimization, MASTER_FINAL_ALIGNMENT, 4 PART, point cloud, ground classification, Stereo70 + H_MN, DEM, Arc/Info ASCII Grid). Kullanıcı drone ölçülerini/fotoğraflarını işlemek, dengelemek, render almak, hizalamak, YKN/marker/check point, nokta bulutu, zemin sınıflandırma, DEM/ASC ya da Metashape/Agisoft dediğinde, yalnız tek bir adımı istese bile bu skill'i kullan.
compatibility: macOS, Agisoft Metashape Professional 2.1.x (lisanslı). Ek Python paketi gerekmez.
---

# Metashape drone ölçü hattı

Scriptler Metashape'in kendi Python'unda, arayüz olmadan çalışır:

```bash
<skill>/scripts/msdrone.sh <komut> <config.json> [seçenek]
```

Her komut `[MSD] OK`, `[MSD] STOP <neden>` ya da `[MSD] ERROR` ile biter. STOP beklenen bir durmadır: nedeni
kullanıcıya söyle, eşiği gevşetip ya da adımı atlayıp geçme. Raporlar `<proje>_msdrone/`, loglar config'in yanındaki `logs/`.

## İşlem sırası
**Her projede önce `references/islem-sirasi.md` dosyasını oku ve o sırayı izle**; kullanıcıya adımları yeniden sorma.

Çalışma klasörü: `_Sources` (fotoğraflar), `_Project` (`.psx`, `config.json`, MASTER, raporlar),
`_References` (YKN listeleri), `_DataExport` (teslim; varsa `DEM_1m.asc` buraya yazılır).

## Başlamadan
1. Kullanıcı projeyi kaydedip **Metashape'te kapatmış olmalı**.
2. `assets/config.example.json` dosyasını `_Project/config.json` olarak kopyalayıp doldur. Bilmediğin değeri uydurma:
   `_References` içindeki dosya adlarına ve ilk satırlarına bak, check point adlarını kullanıcıdan al.
3. `status` çalıştır; hangi adımda kalındığını buradan anla, yapılmış adımı tekrarlama.
4. `.psx` + `.files` yedeği olup olmadığını sor.

Uzun komutları (align, cloud, dem) arka planda çalıştır; büyük setlerde saatler sürer.
`optimize` ve `transform` sonrasında RMSE tablosunu kullanıcıya göster. Check point hatası kontrolün 2-3 katıysa ya da
10 cm'yi aşıyorsa dur, hatalı YKN/pini ara. `export-asc` PART bindirme farkının medyanı birkaç cm olmalı.

## Marker işaretleme (adım 4)
Kodlu hedef yoksa markerları görüntüden sen işaretlersin.
1. `import-ykn` BLh listesinden markerları oluşturur (kullanıcı elle içe aktardıysa gerek yok).
2. `markers-preview` → `<proje>_msdrone/crops/*.jpg` ve `crops.json`. İlk tur geniş penceredir (1200 px).
3. Her kırpımı Read ile aç. YKN hedefinin merkezini kırpım pikselinde bul (sol üst 0,0). Kaba konumları
   `{"<crop_id>": [x, y]}` olarak yaz ve `markers-set picks.json --approx`.
4. `markers-preview <config> 200` (5x büyütülmüş) → merkezi hassas seç → `markers-set picks.json` (pinli).
5. Her YKN'de 6-10, farklı hat ve konumlardan pinli fotoğraf hedefle. **Hedefi açıkça göremiyorsan `null` yaz**: tahmini konuma pin
   koymak bütün dengelemeyi bozar. Belirsiz olanları kullanıcıya Metashape'te işaretlemesi için listele.
6. İlk turdan sonra kullanıcıdan Metashape'te pinleri gözden geçirmesini iste (yeşil bayraklar), sonra devam et.

## Sınırlar
- Metashape 2.1 DEM'i veri çözünürlüğünde kurar; 1 m grid ASC export'ta uygulanır.
- PART'lar alanın uzun ekseni boyunca eşit uzunlukta, bindirmeli kesilir; kıvrımlı koridorda bazıları boşa düşebilir.
- Gradual selection tie point siler; MASTER'dan önceki yedek yoksa geri alınamaz.
- Ground classification'da "Low Points" hedefi script arayüzünde yoktur.
