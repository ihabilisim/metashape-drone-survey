# Ajan talimatları: metashape-drone-survey

Bu depo, Agisoft Metashape Professional ile drone ölçülerini işleyen bir iş akışıdır. Hangi yapay zekâ ajanı
olursan ol (Claude Code, OpenAI Codex, Gemini CLI, Cursor, Copilot ya da başka biri) aynı talimatları izle.
(Instructions are in Turkish. Reply to the user in the user's own language.)

## Kurulum
Kullanıcı deponun adresini verip "Kur" veya "Install" derse RTKLIB kurulumu dahil [KURULUM.md](KURULUM.md) adımlarını izle.

## Yeni proje
Kullanıcı "Yeni Projeye Başla" ya da "Start New Project" derse ya da yeni bir drone projesine başlıyorsa [proje-baslangic.md](.claude/skills/metashape-drone-survey/references/proje-baslangic.md)
adımlarını izle; ilk işin proje klasörünü sormak.

## Önce oku
1. [SKILL.md](.claude/skills/metashape-drone-survey/SKILL.md): nasıl çalışılır (`.claude` altında olması yalnız
   klasör adıdır; içerik her ajan içindir).
2. [islem-sirasi.md](.claude/skills/metashape-drone-survey/references/islem-sirasi.md): her projede izlenen sıra.
3. [koordinat.md](.claude/skills/metashape-drone-survey/references/koordinat.md): `transform` adımından önce.

SKILL.md içindeki `<skill>` = `.claude/skills/metashape-drone-survey`. "Read ile aç" = görüntüyü kendi görsel
okuma aracınla aç.

## Gerekenler
- Kullanıcının bilgisayarında **terminal komutu çalıştırabilmen** gerekir. Yalnız sohbet edebiliyorsan komutları
  kullanıcıya sırayla ver ve çıktıyı yapıştırmasını iste.
- Marker işaretlemek için **görüntü okuyabilmen** gerekir. Okuyamıyorsan pin koyma; kullanıcıdan Metashape
  arayüzünde işaretlemesini iste.
- Lisanslı Metashape Professional (2.1.3 ile denendi).

## Komut

```bash
.claude/skills/metashape-drone-survey/scripts/msdrone.sh <komut> <config.json>
```

Windows (denenmedi):

```
powershell -ExecutionPolicy Bypass -File .claude\skills\metashape-drone-survey\scripts\msdrone.ps1 <komut> <config.json>
```

PPK için [kılavuzu](.claude/skills/metashape-drone-survey/references/ppk.md) oku. Ham verilerde `ppk-process`,
hazır ve üretilmiş listelerde `ppk-review`, ardından `ppk-import` komutlarını hizalamadan önce çalıştır.

Komutlar sırayla: `status`, `gnss-audit`, isteğe bağlı PPK, `quality`, `align`, `import-ykn`, `markers-preview`, `markers-set`, `checkpoints`,
`boundary-clean` (yalnız sınır dosyası verildiyse), `optimize`, `review`, `save-master`, `parts`, `cloud`, `ground`, `transform`, `dem`, `export-asc`.
Her komut `[MSD] OK`, `[MSD] STOP` ya da `[MSD] ERROR` ile biter.

## Kurallar
- `STOP` aldığında nedeni kullanıcıya söyle; eşiği gevşeterek ya da adımı atlayarak geçme.
- Koordinat, check point adı ya da yükseklik kaynağını uydurma; kullanıcıya sor.
- Kullanıcının fotoğraflarını ve listelerini silme ya da değiştirme. Başlamadan proje yedeğini sor.
- Hedefi açıkça göremediğin fotoğrafa marker pinleme.
- Sonucu olduğu gibi bildir: RMSE, check point hatası, PART bindirme farkı. Bu akışın doğruluğu gerçek bir
  haritalama uçuşuyla henüz kanıtlanmadı.
- Saha verisini ve koordinat listelerini depoya ekleme.
- Lisans koşulları [LICENSE](LICENSE) dosyasındadır: satış ve başka bir ürüne katma izne bağlıdır.
