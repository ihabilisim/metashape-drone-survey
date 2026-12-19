# Koordinat ve yükseklik (transform adımından önce oku)

Hedef: Stereo70 (EPSG:3844) + Marea Neagră 1975 (H_MN). Kamera GPS'i WGS84 elipsoidal yüksekliktir;
Romanya'da H_MN ile arası onlarca metredir. Metashape yalnız EGM96 ile gelir; H_MN yerine geçmez.

## H_MN kaynağı: üç yoldan biri
| Durum | Ayar | transform ne yapar |
|---|---|---|
| Aynı YKN'lerin Stereo70+H_MN listesi var (hizalama başka sistemde yapıldı) | `target.ykn_file` | Referansları listeyle değiştirir, CRS'i 3844 yapar, Update Transform |
| YKN'ler baştan Stereo70+H_MN yüklendi | `target.ykn_already_target: true` | CRS'i 3844 yapar, Update Transform |
| Yalnız elipsoidal koordinat + kuasigeoid grid var | `target.geoid_file`, `target.geoid_crs` | Dönüştürür; yükseklik farkı 20-60 m değilse durur. **Bu yol gerçek grid dosyasıyla henüz denenmedi**; sonucu bilinen bir noktayla doğrulat. |

## YKN dosyası
`columns` Metashape sırasıdır: n=ad, x=DOĞU, y=KUZEY, z=yükseklik. Romanya listelerinde "X" çoğu zaman
KUZEY, "Y" DOĞU'dur; varsayılan `"nyxz"` buna göredir. Listeniz doğu, kuzey sırasındaysa `"nxyz"` yazın. Yanlış sıra: preview "kapsam dışında" der ya da hata metrelerce çıkar.

## Kamera referansı
Optimizasyonda kamera GPS'i varsayılan olarak **açıktır** (`optimize.use_camera_reference: true`, 0.04/0.04/0.06 m).
Özel kamera doğrulukları korunur. [PPK](ppk.md) aktarılmış kameralar kendi çözüm kalitelerini kullanır.
Diğer fotoğraflarda RTK fix yoksa (DJI RtkFlag != 50) `optimize` uyarır; o durumda ayarı `false` yapmayı kullanıcıya sorun.
`transform` kamera referanslarını her zaman kapatır (düşey sistem farkı).
