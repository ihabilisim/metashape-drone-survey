# Kurulum (ajan için)

Kullanıcı bu deponun adresini verip **"Kur"** (ya da "Install") dediğinde bu adımları sırayla uygula. Kullanıcının dilinde konuş.
Adres: kullanıcının verdiği adres (asıl depo: `https://github.com/ihabilisim/metashape-drone-survey.git`).
Bu dosyayı okumak için ayrı bir deneme klonu açma; depoyu doğrudan 2. adımdaki klasöre indir.

## 1. Kontrol
- İşletim sistemini belirle (macOS, Windows, Linux).
- `git --version`. Git yoksa dur ve kurulmasını iste (macOS: `xcode-select --install`, Windows: git-scm.com).
  İzin almadan program kurma.

## 2. İndir
- Kurulum klasörü: ev dizininde `metashape-drone-survey`. Kullanıcı başka yer istediyse orası.
- Klasör yoksa `git clone <adres> <klasör>`. Varsa `git -C <klasör> remote get-url origin` aynı adresi veriyorsa
  `git -C <klasör> pull --ff-only`. Adres farklıysa ya da `pull` başarısız olursa dokunma, kullanıcıya sor.
- Erişim hatası alırsan depo özel olabilir: kullanıcı depo sahibinden erişim istemeli. Parola ya da token isteme.

## 3. Metashape'i bul (ve Claude Code için skill'i kur)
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
Kullanıcıya kurulan klasörü, Metashape yolunu ve (okunabildiyse) sürümü söyle. Windows ve Linux'ta scriptlerin
henüz denenmediğini belirt.

Sonra kullanıcıya **yeni bir oturum açmasını** söyle ve ilk talimatı kopyalanabilir biçimde ver:

```
Yeni Projeye Başla
```

Türkçe konuşmayan kullanıcıya `Start New Project` yazmasını söyle.

Claude Code skill'i kurduysan yeni oturum herhangi bir klasörde açılabilir. Diğer ajanlarda yeni oturum kurulum
klasöründe açılmalıdır (kullanıcıya klasör yolunu yaz).
