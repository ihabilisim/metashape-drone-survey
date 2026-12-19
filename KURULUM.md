# Kurulum (ajan için)

Kullanıcı bu deponun adresini verip **"Kur"** (ya da "Install") dediğinde bu adımları sırayla uygula. Kullanıcının dilinde konuş.
Adres: kullanıcının verdiği adres (asıl depo: `https://github.com/ihabilisim/metashape-drone-survey.git`).
Bu dosyayı okumak için ayrı bir deneme klonu açma; depoyu doğrudan 2. adımdaki klasöre indir.

## 1. Kontrol
- İşletim sistemini belirle (macOS, Windows, Linux).
- `git --version`. Git yoksa dur ve kurulmasını iste (macOS: `xcode-select --install`, Windows: git-scm.com).
  Bu projenin kurulumuna RTKLIB’in PPK komut satırı aracı da dahildir.

## 2. İndir
- Kurulum klasörü: ev dizininde `metashape-drone-survey`. Kullanıcı başka yer istediyse orası.
- Klasör yoksa `git clone <adres> <klasör>`. Varsa `git -C <klasör> remote get-url origin` aynı adresi veriyorsa
  `git -C <klasör> pull --ff-only`. Adres farklıysa ya da `pull` başarısız olursa dokunma, kullanıcıya sor.
- Erişim hatası alırsan depo özel olabilir: kullanıcı depo sahibinden erişim istemeli. Parola ya da token isteme.

## 3. RTKLIB’i kur ve Metashape’i bul

Aşağıdaki kurucuyu her kurulum ve güncellemede çalıştır. Kurucu `rnx2rtkp` aracını arar ve doğrular.
Yoksa yönetici yetkisi gerektirmeden kullanıcı için otomatik kurar. İndirmeler sabit Git sürümlerinden yapılır
ve SHA-256 ile doğrulanır. Mevcut çalıştırıcı doğrulanamazsa dosyanın üzerine yazılmaz.

- macOS ve Linux’ta [RTKLIB 2.4.2 p13](https://github.com/tomojitakasu/RTKLIB/tree/71db0ffa0d9735697c6adfd06fdf766d0e5ce807)
  derlenir. `cc`, `make`, `curl`, `tar` ve SHA-256 aracı gerekir. Kurulum yolu `~/.local/bin/rnx2rtkp`.
- Windows’ta [RTKLIB_bin](https://github.com/tomojitakasu/RTKLIB_bin/tree/a28fe19b627956c7bc7f447472b752b74e9d2cbe)
  içindeki resmî çalıştırıcı `%USERPROFILE%\.metashape-drone-survey\bin\rnx2rtkp.exe` konumuna indirilir.
- İndirme veya doğrulama başarısız olursa hatayı bildir. Sağlama kontrolünü atlama.
  Yalnız kullanıcı RTKLIB istemiyorsa `--skip-rtklib` (Windows’ta `-SkipRtklib`) kullanılabilir.
  Bu durumda ham PPK hesabı için ayrıca çalıştırıcı gerekir. Hazır kamera listesi aktarımı çalışır.

**Claude Code isen** aşağıdaki komuta `--claude` (Windows: `-Claude`) ekle; skill `~/.claude/skills` altına kopyalanır.
Güncellemeden sonra kopyanın yenilenmesi için bu adım yeniden çalıştırılır. Diğer ajanlar eklemez.

macOS / Linux:

```bash
<klasör>/.claude/skills/metashape-drone-survey/scripts/setup.sh
```

Windows:

```
powershell -ExecutionPolicy Bypass -File <klasör>\.claude\skills\metashape-drone-survey\scripts\setup.ps1
```

## 4. Yolu kullanıcıya göster ve onaylat
Script'in bulduğu yolu aynen yaz, örneğin:
- macOS: `/Applications/MetashapePro.app`
- Windows: `C:\Program Files\Agisoft\Metashape Pro\metashape.exe`

"Metashape burada mı?" diye sor. Başka yerdeyse ya da `STOP` verdiyse yolunu al ve
aynı script'i `--set "<yol>"` (Windows: `-Set "<yol>"`) ile yeniden çalıştır. Yol `~/.metashape-drone-survey/metashape_path`
dosyasına kaydedilir; sonraki komutlar onu kullanır.

## 5. Bitir
Kullanıcıya kurulan klasörü, doğrulanan RTKLIB çalıştırıcısının yolunu, Metashape yolunu ve (okunabildiyse) sürümü söyle. Windows ve Linux'ta scriptlerin
henüz denenmediğini belirt.

Sonra kullanıcıya **yeni bir oturum açmasını** söyle ve ilk talimatı kopyalanabilir biçimde ver:

```
Yeni Projeye Başla
```

Türkçe konuşmayan kullanıcıya `Start New Project` yazmasını söyle.

Claude Code skill'i kurduysan yeni oturum herhangi bir klasörde açılabilir. Diğer ajanlarda yeni oturum kurulum
klasöründe açılmalıdır (kullanıcıya klasör yolunu yaz).
