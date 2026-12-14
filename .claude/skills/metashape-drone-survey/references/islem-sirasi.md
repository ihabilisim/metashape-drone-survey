# İşlem sırası (her yeni projede bu liste izlenir)

Sıra ve ayarlar sahada kullanılan çalışma reçetesidir; varsayılanlar `scripts/msd_common.py` içinde bunlarla aynıdır.
Projeye özel bilgiler (check point adları, YKN dosyaları, PART grupları) projenin `config.json` dosyasına yazılır.

## A. Kullanıcı yapar
1. Metashape Professional'ı açar, yeni proje oluşturur: `_Project/01_RAW_IMPORT.psx`.
2. **Workflow → Add Folder**: `_Sources` altındaki tüm uçuşlar **tek chunk**'a; her uçuş ayrı **Camera Group**.
3. Eksik uçuş ya da bariz hatalı görüntü seti olmadığına bakar.
4. YKN listelerini `_References` klasörüne koyar:
   - BLh listesi (ilk hizalama): virgül ayraçlı; ad, enlem, boylam, yükseklik
   - Stereo70 listesi (son dönüşüm): sekme ayraçlı; ad, **kuzey**, **doğu**, yükseklik (H_MN)
5. Check point adlarını söyler.
6. Projeyi kaydeder ve **kapatır**. Gerisini ajan yürütür.

## B. Ajan yapar
| Sıra | İşlem | Komut | Ayar |
|---|---|---|---|
| 1 | Durum | `status` | tek chunk, camera group'lar |
| 2 | Image Quality | `quality` | yalnız puana bakıp silme / devre dışı bırakma yok; düşükleri görsel kontrol et |
| 3 | Align Photos | `align` | High; Generic preselection **OFF** (uzun koridorda yanlış eşleşme); Reference: Source; Key point 80000; Tie point 0; Exclude stationary ON; Guided OFF; Adaptive OFF; key point'ler saklanır |
| 4 | Kontrol | | tüm kameralar hizalı, component = 1, koridor geometrisi düzgün |
| 5 | YKN yükleme | `import-ykn` | BLh listesi, WGS 84 (EPSG:4326) |
| 6 | YKN işaretleme | `markers-preview`, `markers-set` | her YKN için 6–10 iyi dağılmış projeksiyon; belirsiz olanı pinleme |
| 7 | Check point | `checkpoints` | listedekiler unchecked, diğerleri control |
| 8 | Temizlik + Optimize | `optimize` | yalnız Reprojection Error; f, cx, cy, k1–k3, p1, p2; k4, b1, b2 OFF; kamera referansı açık (0.04/0.04/0.06 m) |
| 9 | MASTER | `save-master` | `MASTER_FINAL_ALIGNMENT.psx` |
| 10 | PART | `parts` | 3 ya da 4; `parts.groups` ile yalnız ilgili uçuşlar |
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
