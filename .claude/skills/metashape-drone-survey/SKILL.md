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

## Başlamadan
1. Kullanıcı fotoğrafları tek chunk'a alıp projeyi kaydeder ve **Metashape'te projeyi kapatır** (açıksa kayıt yapılamaz).
2. `assets/config.example.json` dosyasını projenin yanına kopyalayıp doldur. Bilmediğin değeri uydurma:
   YKN/H_MN kaynağı ve check point adlarını kullanıcıya sor. Ayar anahtarları ve varsayılanlar `scripts/msd_common.py` içinde.
3. `status` çalıştır: chunk, kamera, GPS doğruluğu, marker durumu. Hangi adımda kalındığını buradan anla;
   yapılmış adımı tekrarlama.
4. İlk kez çalışıyorsan önemli projenin `.psx` + `.files` yedeği olup olmadığını sor.

Uzun komutları (align, cloud, dem) arka planda çalıştır; binlerce fotoğrafta saatler sürer.

## Adımlar
| # | İş | Komut | Sonrasında kontrol et |
|---|---|---|---|
| 1 | Fotoğraflar tek chunk | (kullanıcı) | |
| 2 | Image Quality | `quality` | <0.5 olanlar devre dışı kalır, silinmez; %10'u aşarsa sor |
| 3 | Align Photos (High) | `align` | Hizalanmayanlar |
| 4 | YKN markerları | `markers-preview` / `markers-set` | aşağıya bak; **önce kullanıcı koordinatları yükler** |
| 5 | Check point'ler unchecked | `checkpoints` | kontrol ve check listesi |
| 6 | Camera optimization | `optimize` | RMSE; check hatası kontrolün 2-3 katıysa ya da >10 cm ise dur, hatalı YKN/pini ara |
| 7 | MASTER_FINAL_ALIGNMENT | `save-master` | proje yanında ayrı .psx yedeği; var olanın üzerine yazmaz |
| 8 | 4 PART | `parts` | kamera sayıları |
| 9 | High + Mild point cloud | `cloud [PART_n]` | nokta sayıları birbirine yakın mı |
| 10 | Ground classification | `ground` | kullanıcıdan bir PART'ı arayüzde gözle kontrol etmesini iste |
| 11-12 | Stereo70 + H_MN, Update Transform | `transform` | **önce `references/koordinat.md` oku**; RMSE |
| 13 | Ground'dan DEM | `dem` | Z aralığı mantıklı mı |
| 14, 16 | Birleştir + 1 m ASC | `export-asc` | PART bindirme farkı (medyan birkaç cm olmalı); .prj yanında |

15 (Outer Boundary) istenmiyor. 6. adımdan sonra ve 11-12'den sonra RMSE tablosunu kullanıcıya göster.

## Marker işaretleme (adım 4)
Kodlu hedef yoksa markerları görüntüden sen işaretlersin.
1. Kullanıcı YKN koordinatlarını Reference panelinden içe aktarır (Create new markers), kaydeder, projeyi kapatır.
2. `markers-preview` → `<proje>_msdrone/crops/*.jpg` ve `crops.json`. İlk tur geniş penceredir (1200 px).
3. Her kırpımı Read ile aç. YKN hedefinin merkezini kırpım pikselinde bul (sol üst 0,0). Kaba konumları
   `{"<crop_id>": [x, y]}` olarak yaz ve `markers-set picks.json --approx`.
4. `markers-preview <config> 200` (5x büyütülmüş) → merkezi hassas seç → `markers-set picks.json` (pinli).
5. Her YKN'de en az 3-4 pinli fotoğraf hedefle. **Hedefi açıkça göremiyorsan `null` yaz**: tahmini konuma pin
   koymak bütün dengelemeyi bozar. Belirsiz olanları kullanıcıya Metashape'te işaretlemesi için listele.
6. İlk turdan sonra kullanıcıdan Metashape'te pinleri gözden geçirmesini iste (yeşil bayraklar), sonra devam et.

## Sınırlar
- Metashape 2.1 DEM'i veri çözünürlüğünde kurar; 1 m grid ASC export'ta uygulanır.
- PART'lar alanın uzun ekseni boyunca eşit uzunlukta, bindirmeli kesilir; kıvrımlı koridorda bazıları boşa düşebilir.
- Gradual selection tie point siler; MASTER'dan önceki yedek yoksa geri alınamaz.
