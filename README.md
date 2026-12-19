<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo/iha-logo-dark.webp">
    <img src="assets/logo/iha-logo.webp" alt="İHA" width="280">
  </picture>
</p>

# metashape-drone-survey

**Türkçe** | [English](README.en.md) | [Română](README.ro.md) | [Deutsch](README.de.md) | [العربية](README.ar.md)

![Lisans: kullanım serbest, satış yasak](https://img.shields.io/badge/Lisans-kullan%C4%B1m%20serbest%2C%20sat%C4%B1%C5%9F%20yasak-green)
![Metashape Pro 2.1.3](https://img.shields.io/badge/Metashape%20Pro-2.1.3-blue)
![macOS](https://img.shields.io/badge/Denendi-macOS%20Apple%20Silicon-lightgrey)
![Durum: deneysel](https://img.shields.io/badge/Durum-deneysel-orange)

> **Drone fotoğraflarından 1 m Arc/Info ASCII Grid'e: Agisoft Metashape iş akışını yapay zekâ ajanınızla adım adım yürütün.**

Fotoğrafları tek chunk'a alıp YKN listelerini verirsiniz; hizalama, dengeleme, nokta bulutu, zemin
sınıflandırma, koordinat dönüşümü ve DEM adımlarını scriptler yapar. Scriptler Metashape'in kendi Python'unda,
arayüz açılmadan çalışır. Sunucu kurulmaz, ek Python paketi gerekmez.

> ⚠️ **Deneysel sürüm.** Doğruluğu gerçek bir haritalama uçuşuyla henüz kanıtlanmadı.
> Teslim etmeden önce [Doğrulama durumu](#doğrulama-durumu) bölümünü okuyun.

**[PPK](.claude/skills/metashape-drone-survey/references/ppk.md)**  GNSS kayıtlarını denetleyin, hazır kamera koordinatlarını aktarın veya RTKLIB ile DJI MRK ve RINEX verilerinden hesaplayın. Gerçek PPK uçuşuyla henüz doğrulanmadı.

## Neler yapar?

- **Kalite kontrolü:** Image Quality < 0.5 olanları listeler; kendiliğinden silmez.
- **Dengeleme:** Align Photos, YKN markerları, check point ayrımı, camera optimization.
- **Güvenli ana kopya:** `MASTER_FINAL_ALIGNMENT` chunk'ı ve ayrı `.psx` yedeği oluşturur.
- **Büyük alanı parçalama:** Uzun eksen boyunca bindirmeli 4 PART, her birinde High + Mild nokta bulutu.
- **Romanya koordinatları:** Stereo70 (EPSG:3844) + Marea Neagră 1975 (H_MN).
- **Teslim dosyası:** Zemin noktalarından DEM, PART'ları birleştirip tek `.asc` + `.prj`.
- **Kontrol raporları:** Kontrol ve check point RMSE'si, PART bindirme farkı.

## İş akışı

```
 SİZ                              SCRIPTLER
 ───────────────────────          ──────────────────────────────────────────
 Fotoğrafları yükle        ──►    quality ─► align
 YKN koordinatlarını yükle ──►    markers-preview / markers-set ─► checkpoints
                                  optimize ─► review ─► save-master
                                  parts ─► cloud ─► ground
 H_MN koordinat listesi    ──►    transform ─► dem ─► export-asc ─► DEM_1m.asc
```

| # | Adım | Komut | Kim |
|---|------|-------|-----|
| 1 | Fotoğraflar tek chunk'a (*Workflow → Add Folder*) | yok | Siz |
| 1a | GNSS ve isteğe bağlı PPK | `gnss-audit`, `ppk-process`, `ppk-review`, `ppk-import` | Ajan ve ham hesapta RTKLIB |
| 2 | Image Quality | `quality` | Script |
| 3 | Align Photos | `align` | Script |
| 4 | YKN markerları | `import-ykn`, `markers-preview`, `markers-set` | Liste sizden, işaretleme ajandan, kontrol sizden |
| 5 | Check point ayrımı | `checkpoints` | Script |
| 5b | Sınır dışı tie point temizliği (isteğe bağlı, DXF/DWG) | `boundary-clean` | Sınır dosyası sizden; zarar veriyorsa silinmez |
| 6 | Camera optimization | `optimize` | Script |
| 6b | Hatalı YKN incelemesi | `review` | Ajan düzeltir; çözemediğini size gösterir |
| 7 | MASTER_FINAL_ALIGNMENT | `save-master` | Script |
| 8 | PART'lara bölme | `parts` | Script |
| 9 | Nokta bulutu | `cloud` | Script |
| 10 | Ground classification | `ground` | Script |
| 11–12 | Stereo70 + H_MN, Update Transform | `transform` | Script |
| 13 | DEM | `dem` | Script |
| 14–16 | DEM birleştirme ve 1 m ASC | `export-asc` | Script |

Yardımcı komut: `status` (hangi adımda kaldığınızı gösterir).

## Gerekenler

- Lisanslı **Agisoft Metashape Professional** (2.1.3 ile denendi). Bu repo Agisoft yazılımı ya da lisansı içermez.
- Terminal komutu çalıştırabilen bir yapay zekâ ajanı (Claude Code ile geliştirildi) **ya da** yalnız komut satırı.
- YKN koordinat listesi ve check point adları.

## Kurulum

Terminal komutu çalıştırabilen ajanınıza (Claude Code, Codex, Gemini CLI, Cursor…) şunu yazın:

```
https://github.com/ihabilisim/metashape-drone-survey.git
Kur
```

Ajan [KURULUM.md](KURULUM.md) adımlarını izler:

1. Git kurulu mu, bakar.
2. Depoyu ev klasörünüze indirir.
3. PPK için [RTKLIB](https://github.com/tomojitakasu/RTKLIB) `rnx2rtkp` aracını kontrol eder ve eksikse otomatik kurar.
4. İşletim sisteminize göre Metashape'i bulur ve yolunu size onaylatır
   (örnek: `/Applications/MetashapePro.app` ya da `C:\Program Files\Agisoft\Metashape Pro\metashape.exe`).
5. Claude Code kullanıyorsanız skill'i `~/.claude/skills` altına kurar.

macOS ve Linux’ta C derleyicisi ve make gerekir. Windows kurucusu resmî çalıştırıcıyı indirir. İndirmeler SHA-256 ile kontrol edilir. RTKLIB kendi lisansına tabidir.

**Güncelleme:** aynı mesajı yeniden yazın; ajan depoyu günceller ve skill kopyasını yeniler.

<details>
<summary>Elle kurulum</summary>

macOS / Linux:

```bash
git clone https://github.com/ihabilisim/metashape-drone-survey.git ~/metashape-drone-survey
```

```bash
~/metashape-drone-survey/.claude/skills/metashape-drone-survey/scripts/setup.sh --claude
```

Windows (denenmedi):

```
git clone https://github.com/ihabilisim/metashape-drone-survey.git %USERPROFILE%\metashape-drone-survey
powershell -ExecutionPolicy Bypass -File %USERPROFILE%\metashape-drone-survey\.claude\skills\metashape-drone-survey\scripts\setup.ps1 -Claude
```

`--claude` / `-Claude` yalnız Claude Code içindir. Metashape bulunamazsa `--set "<yol>"` (Windows: `-Set "<yol>"`) verin.
</details>

## Hangi ajanla çalışır?

Talimatlar [AGENTS.md](AGENTS.md) dosyasındadır. Claude Code dışındaki ajanlarda oturumu indirilen klasörde açın.

| Ajan | Talimatı nasıl görür |
|------|----------------------|
| OpenAI Codex, Cursor ve `AGENTS.md` okuyan diğerleri | `AGENTS.md` |
| Claude Code | `CLAUDE.md` ve `.claude/skills/` |
| Gemini CLI | `GEMINI.md` |
| Yalnız sohbet (terminali olmayan ChatGPT, Gemini, Claude) | Dosyayı yapıştırın; komutları siz çalıştırırsınız |

Claude Code dışındaki ajanlarla henüz denenmedi.

## Kullanım

### İlk talimat

Kurulumdan sonra **yeni bir oturum açın** ve ajanınıza şunu yazın:

```
Yeni Projeye Başla
```

Claude Code dışındaki ajanlarda oturumu depoyu indirdiğiniz klasörde açın.

### Sonrasında ne olur

1. Ajan **proje klasörünüzün yerini** sorar (örnek: `/Users/ad/Projeler/2026-11-30/` ya da `D:\Projeler\2026-11-30\`).
2. Eksikse, izninizle dört klasörü oluşturur:

```
2026-11-30/
├── _DataExport/    # teslim dosyaları (DEM_1m.asc buraya yazılır)
├── _Project/       # .psx, config.json, yedekler, raporlar
├── _References/    # YKN ve check point listeleri
└── _Sources/       # drone fotoğrafları (her uçuş ayrı alt klasör)
```

3. YKN listelerinizi `_References` içine, fotoğraflar yoksa `_Sources` içine eklemenizi ister.
4. Siz Metashape'te *Workflow → Add Folder* ile fotoğrafları **tek chunk**'a alır, projeyi
   `_Project/01_RAW_IMPORT.psx` olarak kaydedip **uygulamayı kapatırsınız**.
5. Gerisini ajan [işlem sırasına](.claude/skills/metashape-drone-survey/references/islem-sirasi.md) göre yürütür.

Akış sırasında ajan size şunları sorar ya da gösterir:

- **Check point adları:** hangi YKN'ler bağımsız denetim için ayrılacak.
- **Sınır dosyası:** "Yüklemek ister misiniz?" (kamulaştırma ya da başka alan; DXF, ya da dönüştürücü varsa DWG).
  Temizlik check point hatasını kötüleştirirse hiçbir şey silinmez.
- **Hatalı YKN:** pinleri kendisi denetler; çözemediği olursa "şu YKN'nin görsellerini sen incele" der.

### Komut satırından

[`config.example.json`](.claude/skills/metashape-drone-survey/assets/config.example.json) dosyasını projenizin
yanına `config.json` adıyla kopyalayıp doldurun. Repo klasöründen:

```bash
.claude/skills/metashape-drone-survey/scripts/msdrone.sh status /Projeler/config.json
```

`status` yerine yukarıdaki tablodaki komutları sırayla yazın. Metashape yolu `setup.sh` ile kaydedilir;
`METASHAPE_BIN` ortam değişkeni de kullanılabilir.

<details>
<summary>Windows (denenmedi)</summary>

```
powershell -ExecutionPolicy Bypass -File .claude\skills\metashape-drone-survey\scripts\msdrone.ps1 status C:\Projeler\config.json
```

</details>

Her komut şu üç durumdan biriyle biter:

| Çıktı | Anlamı |
|-------|--------|
| `[MSD] OK` | Adım tamamlandı |
| `[MSD] STOP` | Sizin bir şey yapmanız gerekiyor; nedeni yazar |
| `[MSD] ERROR` | Beklenmeyen hata; ayrıntı log dosyasında |

## Ayarlar

`config.json` içinde yalnız değiştirmek istediklerinizi yazmanız yeterlidir.

| Ayar | Varsayılan | Açıklama |
|------|-----------|----------|
| `project` | zorunlu | `.psx` dosyasının yolu |
| `markers.ykn_file` | boş | BLh listesi (ad, enlem, boylam, yükseklik) |
| `markers.check_points` | boş | Check point marker adları |
| `boundary.file` / `boundary.buffer_m` | boş / `100` | Sınır dosyası ve tampon (m) |
| `quality.auto_disable` | `false` | `true` ise eşik altını devre dışı bırakır |
| `align.keypoint_limit` / `tiepoint_limit` | `80000` / `0` | Generic preselection kapalı |
| `reference.camera_accuracy_m` | `0.04/0.04/0.06` | RTK fix uçuşlar için |
| `optimize.use_camera_reference` | `true` | PPK için kamera bazlı doğruluklar korunur |
| `review.pixel_error` / `error_factor` | `1.5` / `2.0` | Hangi YKN'nin incelemeye düşeceği |
| `optimize.reprojection_error` | `0.5` | Tie point temizlik eşiği (en çok %10 siler) |
| `parts.count` / `parts.groups` | `4` / boş | PART sayısı; PART başına uçuş grupları |
| `cloud.downscale` / `cloud.filter` | `2` / `mild` | `2` = High kalite |
| `target.ykn_file` | boş | Stereo70 + H_MN listesi (ad, kuzey, doğu, yükseklik) |
| `dem.resolution` | `1.0` | Çıktı hücre boyu (m) |
| `export.asc_path` | `_DataExport/DEM_1m.asc`, klasör yoksa proje yanında | Teslim dosyası |

Tüm varsayılanlar: [`msd_common.py`](.claude/skills/metashape-drone-survey/scripts/msd_common.py).

## Koordinat ve yükseklik: en çok hata burada çıkar

- **X/Y sırası:** Varsayılan sıra ad, **kuzey**, **doğu**, yükseklik (`nyxz`). Listeniz doğu-kuzey ise `"columns": "nxyz"` yazın.
- **H_MN:** Metashape ile gelen EGM96 geoidi H_MN yerine geçmez. En güvenli yol YKN'lerin Stereo70 + H_MN listesidir.
- **RTK:** DJI fotoğraflarında `RtkFlag=50` fix demektir; `16` ya da `34` fix değildir.

Ayrıntı: [koordinat.md](.claude/skills/metashape-drone-survey/references/koordinat.md).

## Sorun giderme

| Belirti | Çözüm |
|---------|-------|
| Proje salt okunur açıldı / kaydedilemiyor | Projeyi Metashape arayüzünde kaydedip kapatın |
| `Chunk zaten hizalı` | Yeniden hizalamak için Metashape'te *Reset Camera Alignment* yapın |
| `Stereo70 listesinde işaretli marker eksik` | Marker adları iki listede aynı olmalı |
| `Hiç check point yok` | Adları `markers.check_points` içine yazın |
| Marker "fotoğraf kapsamı dışında" | X/Y sırasını ve marker koordinat sistemini kontrol edin |
| Dönüşümden sonra hata metrelerce | X/Y sırası, düşey sistem ve yanlış konmuş pinleri kontrol edin |
| Optimizasyon kamera hizalamasını düşürdü | `optimize.gradual_selection: false` ile çalıştırın |
| PART için 3'ten az kamera | `parts.count` değerini azaltın; eğik fotoğraflar kapsamı bozar |
| PART bindirme farkı yüksek | Teslim etmeyin; uçuş geometrisini ve zemin sınıfını inceleyin |

## Doğrulama durumu

| Konu | Durum |
|------|-------|
| Metashape 2.1.3, macOS Apple Silicon | ✅ `quality`'den `export-asc`'ye kadar çalıştı |
| Deneme verisi | ⚠️ 24 fotoğraf, haritalama uçuşu değil, **sahte** YKN'ler |
| Ölçü doğruluğu | ❌ Kanıtlanmadı |
| 4 PART bölme | ❌ Deneme verisinde yalnız 2 PART tamamlandı |
| Kurulum ("Kur"), macOS | ✅ Yerel depo kopyasıyla denendi |
| Sınır temizliği | ⚠️ DXF ile deneme verisinde çalıştı; DWG okuma denenmedi |
| Hatalı YKN incelemesi | ⚠️ Deneme verisinde bilerek bozulan pini yakaladı |
| Gerçek YKN hedefi işaretleme | ⚠️ İlk gerçek projede kullanılıyor; doğruluk sonucu henüz paylaşılmadı |
| Geoid grid ile dönüşüm | ❌ Denenmedi |
| Büyük veri setleri, Windows, Linux | ❌ Denenmedi |

Sonuçları kullanmadan önce check point hatalarını kendiniz kontrol edin. Gerçek veriyle deneyenlerin
[geri bildirimi](https://github.com/ihabilisim/metashape-drone-survey/issues) çok değerli.

## Sık sorulanlar

**Verilerim bir yere gönderiliyor mu?**
Scriptler yerelde çalışır ve ağ bağlantısı kurmaz. Claude Code kullanırsanız komut çıktıları (koordinatlar dahil)
ve marker işaretlemek için açtığı fotoğraf kırpımları Claude'a iletilir. Gizlilik şartı olan işlerde buna dikkat edin.

**Projem bozulur mu?**
Scriptler projeyi kaydeder ve değiştirir; gradual selection tie point siler. Başlamadan önce `.psx` ve `.files`
klasörünü yedekleyin.

**Romanya dışında kullanabilir miyim?**
Varsayılanlar Romanya'ya göredir. `target.epsg`, `boundary.epsg` ve `columns` ayarlarını kendi sisteminize göre
değiştirebilirsiniz; başka sistemlerle denenmedi.

## Dosya yapısı

```
KURULUM.md                    # "Kur" adımları
AGENTS.md                     # her ajan için talimat
.claude/skills/metashape-drone-survey/
├── SKILL.md                  # ajanın izlediği adımlar
├── scripts/
│   ├── setup.sh / setup.ps1  # Metashape yolunu bulma
│   ├── msdrone.sh / .ps1     # çalıştırıcı (macOS-Linux / Windows)
│   ├── msdrone.py            # komut yönlendirici
│   ├── msd_common.py         # ayarlar, RMSE, ortak işlevler
│   ├── stage_align.py        # status, quality, align
│   ├── stage_georef.py       # marker, check point, sınır temizliği, optimize, inceleme, master
│   ├── boundary.py           # DXF/DWG sınır okuma
│   └── stage_products.py     # PART, nokta bulutu, zemin, dönüşüm, DEM, ASC
├── assets/config.example.json
└── references/               # proje-baslangic, islem-sirasi, koordinat
```

## Teşekkür

Başlangıçta [jenkinsm13/metashape-mcp](https://github.com/jenkinsm13/metashape-mcp) projesi incelendi. O proje
Metashape 2.3+ gerektirdiği için burada ayrı scriptler yazıldı; bu repo ondan kod içermez.

## Lisans

Bireysel ve ticari kullanım ücretsizdir. Ayrıntı ve bağlayıcı metin: [LICENSE](LICENSE).

| ✅ Serbest | ❌ Yazılı izin gerektirir |
|-----------|--------------------------|
| Kendi ölçü işlerinizde kullanmak, ücretli işler dahil | Satmak, kiralamak, ücretli pakete koymak |
| Ürettiğiniz DEM, harita ve raporları satmak | Kodu ya da skill'i başka bir uygulama, ürün ya da hizmete katmak |
| Kendi kullanımınız için değiştirmek | Telif satırını kaldırmak, kendi eseriniz gibi göstermek |
| Lisansıyla birlikte ücretsiz paylaşmak | |

Bu bir açık kaynak lisansı değildir; garanti verilmez.
Agisoft ve Metashape, Agisoft LLC'nin markalarıdır; bu proje Agisoft ile bağlantılı değildir.
