# Yeni proje başlangıcı (ajan için)

Kullanıcı yeni bir projeye başladığını söylediğinde bu sırayı izle. Adımları sırayla yürüt, her adımın cevabını bekle, sonra
diske bakarak doğrula. Zaten yapılmış adımı yeniden isteme.

## 1. Proje klasörünü sor
"Proje dosya konumu nedir?" Örnek göster:
- macOS: `/Users/<ad>/Projeler/2026-11-30/`
- Windows: `D:\Projeler\2026-11-30\`

Yolda boşluk ve Türkçe karakter olabilir; komutlarda tırnak içine al. Klasör yoksa yolu teyit ettir.

## 2. Dört klasör
`_DataExport`, `_Project`, `_References`, `_Sources`. Eksik olanları söyle, **izin al**, sonra oluştur (adlar aynen).
Var olan dosyaları taşıma, silme, yeniden adlandırma.

## 3. YKN listeleri → `_References`
Önce hedef yatay ve düşey sistemi öğren. Aşağıdaki Stereo70 ve H_MN örnekleri yalnız Romanya içindir. Eksik listeleri iste.
- BLh listesi (ilk hizalama): virgül ayraçlı; ad, enlem, boylam, elipsoidal (WGS84) yükseklik
- Stereo70 listesi (son dönüşüm): sekme ayraçlı; ad, kuzey, doğu, yükseklik (H_MN)

Listelerden biri yoksa [koordinat.md](koordinat.md) içindeki diğer H_MN yollarına bak; koordinat uydurma.
Check point adlarını da sor. Dosyalar gelince ilk satırlarını okuyup sütun sırasını doğrula.

## 4. Drone fotoğrafları → `_Sources`
İçinde fotoğraf yoksa (her uçuş kendi alt klasöründe) eklemesini iste. Varsa uçuş klasörlerini ve fotoğraf sayılarını
söyle; eksik uçuş olup olmadığını sor. RTK uçuşlarının `.MRK` / `Timestamp` dosyaları yerinde kalsın.

## 5. Metashape projesi (kullanıcı yapar)
Kullanıcıdan şunu iste:
1. Metashape Professional'ı aç.
2. **Workflow → Add Folder** ile `_Sources` altındaki tüm uçuşları **tek chunk**'a ekle; her uçuş ayrı **Camera Group**.
   (Gruplar kendiliğinden oluşmazsa uçuş klasörlerini tek tek Add Folder ile ekle.)
3. Projeyi `_Project/01_RAW_IMPORT.psx` olarak kaydet.
4. Metashape'i **kapat**, sonra "kapattım" yaz.

## 6. Devam
1. `_Project/01_RAW_IMPORT.psx` dosyasını doğrula. `assets/config.example.json` → `_Project/config.json`; yolları ve
   check point adlarını doldur.
2. `~/.metashape-drone-survey/metashape_path` yoksa `scripts/setup.sh` (Windows: `setup.ps1`) çalıştır ve bulunan
   yolu kullanıcıya onaylat. Sonra `status`: tek chunk, camera group'lar, fotoğraf sayısı `_Sources` ile tutuyor mu? Tutmuyorsa söyle.
3. `.psx` ve `.files` yedeğini sor.
4. [islem-sirasi.md](islem-sirasi.md) sırasıyla `gnss-audit` adımından devam et. PPK varsa [ppk.md](ppk.md) kılavuzunu izle.
