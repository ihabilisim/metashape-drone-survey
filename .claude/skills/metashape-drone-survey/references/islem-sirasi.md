# İşlem sırası (her yeni projede bu liste izlenir)

Sıra ve ayarlar sahada kullanılan çalışma reçetesidir; varsayılanlar `scripts/msd_common.py` içinde bunlarla aynıdır.
Projeye özel bilgiler (check point adları, YKN dosyaları, PART grupları) projenin `config.json` dosyasına yazılır.

## A. Başlangıç
Ayrıntısı [proje-baslangic.md](proje-baslangic.md): ajan proje klasörünü sorar, dört klasörü (`_DataExport`, `_Project`,
`_References`, `_Sources`) hazırlar, YKN listelerini ve fotoğrafları ister; kullanıcı fotoğrafları tek chunk'a alıp
projeyi `_Project/01_RAW_IMPORT.psx` olarak kaydeder ve Metashape'i kapatır.

## B. Ajan yapar
| Sıra | İşlem | Komut | Ayar |
|---|---|---|---|
| 1 | Durum | `status` | tek chunk, camera group'lar |
| 1a | GNSS denetimi | `gnss-audit` | DJI bayrakları, uçuş klasörleri ve kayıtlar |
| 1b | PPK varsa | `ppk-process` (ham), `ppk-review`, `ppk-import` | [PPK kılavuzu](ppk.md), önce önizleme |
| 2 | Image Quality | `quality` | yalnız puana bakıp silme / devre dışı bırakma yok; düşükleri görsel kontrol et |
| 3 | Align Photos | `align` | High; Generic preselection **OFF** (uzun koridorda yanlış eşleşme); Reference: Source; Key point 80000; Tie point 0; Exclude stationary ON; Guided OFF; Adaptive OFF; key point'ler saklanır |
| 4 | Kontrol | | tüm kameralar hizalı, component = 1, koridor geometrisi düzgün |
| 4b | Sınır dosyası sorusu | | "Sınır dosyasını yüklemek ister misiniz?" (kamulaştırma ya da başka alan; DXF/DWG) |
| 5 | YKN yükleme | `import-ykn` | BLh listesi, WGS 84 (EPSG:4326) |
| 6 | YKN işaretleme | `markers-preview`, `markers-set` | her YKN için 6–10 iyi dağılmış projeksiyon; belirsiz olanı pinleme |
| 7 | Check point | `checkpoints` | listedekiler unchecked, diğerleri control |
| 7b | Sınır dışı tie point temizliği | `boundary-clean --dry-run`, sonra `boundary-clean` | yalnız sınır dosyası verildiyse; check point hatası kötüleşiyorsa silinmez |
| 8 | Temizlik + Optimize | `optimize` | yalnız Reprojection Error; f, cx, cy, k1–k3, p1, p2; k4, b1, b2 OFF; kamera referansı açık, kamera bazlı doğruluk korunur |
| 8b | YKN incelemesi | `review` | hatası yüksek YKN'leri ajan düzeltir; çözemediğini kullanıcıya gösterir; sonra `optimize --no-gradual` |
| 9 | MASTER | `save-master` | `MASTER_FINAL_ALIGNMENT.psx` |
| 10 | PART | `parts` | önce hangi uçuşların girdiğini sor; 3 ya da 4; `parts.groups` ile yalnız ilgili uçuşlar |
| 11 | Point cloud | `cloud` | High, Mild, renk ve confidence ON, depth map yeniden kullanılmaz |
| 12 | Kontrol | | bariz artefaktları kullanıcı temizler; düşük confidence tek başına silme sebebi değil |
| 13 | Ground | `ground` | açı 30°, mesafe 0.50 m, arazi eğimi 90°, hücre 20 m, erosion 0.50 m |
| 14 | Stereo70 + H_MN | `transform` | kamera referansları kapalı; Stereo70 listesi; Update Transform; **Optimize Cameras yapılmaz** |
| 15 | DEM | `dem` | Ground, EPSG:3844 |
| 16 | Birleştir + ASC | `export-asc` | 1 m, `_DataExport` |

## C. Sonrasında kullanıcı
- Civil 3D'de yüzeyi oluşturur, bağımsız yersel ölçülerle karşılaştırır, önceki dönemle kıyaslar.

## Kurallar
- Stereo70/H_MN geçişi **başta yapılmaz**; yalnız ground classification'dan sonra.
- Nokta bulutu üretildikten sonra Optimize Cameras çalıştırılmaz.
- Hata düşsün diye check point dağılımı ya da marker accuracy değiştirilmez.
- Listeden bir YKN uçuş alanı dışındaysa işaretlenmez ve çözüme katılmaz.
- Bu dönüşüm kontrol ağına yeniden oturtmadır; resmi grid/datum dönüşümüne eşdeğer sayılmaz. H_MN kotları yersel ölçüyle doğrulanır.

## Scriptlerin yapamadıkları (arayüzde elle)
- "Ground + Low Points" seçeneği: Metashape 2.1.3 script arayüzünde yok; script yalnız Ground sınıflar.
- Nokta bulutunun gözle temizlenmesi.
- Outer Boundary: bu akışta kullanılmıyor; gerekirse kullanıcı istediğinde elle tanımlanır.
