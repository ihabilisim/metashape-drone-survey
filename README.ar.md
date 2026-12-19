<div dir="rtl">

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo/iha-logo-dark.webp">
    <img src="assets/logo/iha-logo.webp" alt="İHA" width="280">
  </picture>
</p>

# metashape-drone-survey

[Türkçe](README.md) | [English](README.en.md) | [Română](README.ro.md) | [Deutsch](README.de.md) | **العربية**

![License](https://img.shields.io/badge/License-free%20to%20use%2C%20no%20resale-green)
![Metashape Pro 2.1.3](https://img.shields.io/badge/Metashape%20Pro-2.1.3-blue)
![macOS](https://img.shields.io/badge/Tested-macOS%20Apple%20Silicon-lightgrey)
![Status: experimental](https://img.shields.io/badge/Status-experimental-orange)

> **من صور الطائرة المسيّرة إلى شبكة Arc/Info ASCII بدقة 1 متر: سير عمل Agisoft Metashape خطوة بخطوة مع وكيل الذكاء الاصطناعي.**

تضع الصور في Chunk واحد وتقدّم قوائم نقاط الضبط الأرضي (GCP)، وتتولى البرامج النصية المحاذاة والتعديل وسحابة النقاط وتصنيف الأرض وتحويل الإحداثيات ونموذج الارتفاع (DEM). تعمل داخل Python الخاص بـ Metashape دون فتح الواجهة، بلا خادم وبلا حزم إضافية.

> ⚠️ **نسخة تجريبية.** لم تثبت الدقة بعد. اقرأ [حالة التحقق](#حالة-التحقق) قبل تسليم أي نتيجة.

يتحدث الوكيل معك بلغتك. ملفات التعليمات ورسائل البرامج النصية مكتوبة بالتركية.

**[PPK](.claude/skills/metashape-drone-survey/references/ppk.md)**  افحص ملفات GNSS واستورد مراكز الكاميرات أو عالج بيانات DJI MRK وRINEX باستخدام RTKLIB. لم يُختبر ميدانياً بعد. الدليل بالتركية.

## ماذا يفعل

- فحص جودة الصور (يعرض الصور الأقل من 0.5 ولا يحذفها)
- محاذاة الصور، علامات نقاط الضبط، نقاط التحقق (check points)، تحسين الكاميرا
- يراجع العلامات التي وضعها بنفسه ولا يسألك إلا عن النقاط التي لا يستطيع حلها
- اختيارياً: تنظيف نقاط الربط خارج ملف حدود (DXF/DWG)، ويرفض ذلك إذا كان سيزيد خطأ نقاط التحقق
- نسخة احتياطية `MASTER_FINAL_ALIGNMENT`، تقسيم إلى 4 أجزاء، سحابة نقاط (High + Mild)، تصنيف الأرض
- التحويل إلى Stereo70 (EPSG:3844) مع ارتفاعات البحر الأسود 1975 (رومانيا)
- ملف `.asc` واحد مدمج بدقة 1 متر مع `.prj` وتقارير RMSE والتداخل

## المتطلبات

- نسخة مرخّصة من **Agisoft Metashape Professional** (جُرّب مع 2.1.3). البرنامج والترخيص غير مشمولين.
- وكيل ذكاء اصطناعي يستطيع تنفيذ أوامر الطرفية، أو سطر الأوامر وحده.
- قائمة إحداثيات نقاط الضبط وأسماء نقاط التحقق.

## التثبيت

اكتب لوكيلك (Claude Code أو Codex أو Gemini CLI أو Cursor…):


</div>

```
https://github.com/ihabilisim/metashape-drone-survey.git
Install
```
<div dir="rtl">


يتّبع الوكيل الملف [KURULUM.md](KURULUM.md): يتحقق من git، وينزّل المستودع، ويبحث عن Metashape حسب نظام التشغيل، ويطلب منك تأكيد المسار. ومع Claude Code يثبّت المهارة أيضاً في `~/.claude/skills`. للتحديث أرسل الرسالة نفسها مرة أخرى.

يتحقق برنامج التثبيت من وجود أداة `rnx2rtkp` من RTKLIB ويثبّتها تلقائياً عند الحاجة. يتطلب macOS وLinux مترجم C وأداة make. على Windows يُنزّل الملف التنفيذي الرسمي. يجري التحقق من التنزيلات باستخدام SHA-256.


</div>

<details>
<summary>التثبيت اليدوي</summary>
<div dir="rtl">


macOS / Linux:


</div>

```bash
git clone https://github.com/ihabilisim/metashape-drone-survey.git ~/metashape-drone-survey
```

```bash
~/metashape-drone-survey/.claude/skills/metashape-drone-survey/scripts/setup.sh --claude
```
<div dir="rtl">


Windows (لم يُجرَّب):


</div>

```
git clone https://github.com/ihabilisim/metashape-drone-survey.git %USERPROFILE%\metashape-drone-survey
powershell -ExecutionPolicy Bypass -File %USERPROFILE%\metashape-drone-survey\.claude\skills\metashape-drone-survey\scripts\setup.ps1 -Claude
```
<div dir="rtl">


استخدم `--claude` / `-Claude` مع Claude Code فقط. إذا لم يُعثر على Metashape فأضف `--set "<path>"` (في Windows: `-Set`).

</div>

</details>
<div dir="rtl">


## الاستخدام

افتح **جلسة جديدة** واكتب:


</div>

```
Start New Project
```
<div dir="rtl">


مع الوكلاء غير Claude Code، افتح الجلسة داخل المجلد المنزَّل.

1. يسألك الوكيل عن مكان مجلد المشروع.
2. بعد إذنك ينشئ المجلدات الناقصة:


</div>

```
2026-11-30/
├── _DataExport/    # deliverables (DEM_1m.asc)
├── _Project/       # .psx, config.json, backups, reports
├── _References/    # GCP and check point lists
└── _Sources/       # drone photos (one subfolder per flight)
```
<div dir="rtl">


3. يطلب منك وضع قوائم النقاط في `_References`، والصور في `_Sources` إن لم تكن موجودة:
   - المحاذاة الأولى: مفصولة بفواصل؛ الاسم، خط العرض، خط الطول، الارتفاع الإهليلجي
   - التحويل النهائي: مفصولة بعلامة الجدولة (Tab)؛ الاسم، الشمال، الشرق، الارتفاع
4. في Metashape أضف كل الطلعات إلى **Chunk واحد** عبر *Workflow → Add Folder*، واحفظ المشروع باسم `_Project/01_RAW_IMPORT.psx` ثم **أغلق البرنامج**.
5. يُكمل الوكيل الباقي، ويسألك أثناء ذلك عن نقاط التحقق وعن ملف حدود اختياري.

## حالة التحقق

| البند | الحالة |
|------|-------|
| Metashape 2.1.3 على macOS Apple Silicon | ✅ عمل من `quality` حتى `export-asc` |
| بيانات الاختبار | ⚠️ 24 صورة، ليست طلعة مسح، ونقاط ضبط **اصطناعية** |
| دقة القياس | ❌ لم تثبت |
| التثبيت على macOS | ✅ جُرّب بنسخة محلية من المستودع |
| تنظيف الحدود | ⚠️ عمل مع DXF على بيانات الاختبار؛ قراءة DWG لم تُجرَّب |
| مراجعة العلامات | ⚠️ اكتشف علامة وُضعت خطأً عمداً في بيانات الاختبار |
| تعليم نقاط حقيقية | ⚠️ قيد الاستخدام في أول مشروع حقيقي؛ لا نتيجة دقة بعد |
| التقسيم إلى 4 أجزاء، شبكة الجيويد، البيانات الكبيرة، Windows وLinux | ❌ لم تُجرَّب |

تحقق دائماً من أخطاء نقاط التحقق بنفسك. ملاحظاتكم من المشاريع الحقيقية مرحَّب بها في [Issues](https://github.com/ihabilisim/metashape-drone-survey/issues).

## خارج رومانيا

الإعدادات الافتراضية خاصة برومانيا. يمكنك تغيير `target.epsg` و`boundary.epsg` وترتيب الأعمدة (`columns`) في `config.json`؛ ولم تُجرَّب أنظمة إحداثيات أخرى.

## الخصوصية

تعمل البرامج النصية محلياً ولا تتصل بالشبكة. عند استخدام وكيل ذكاء اصطناعي سحابي، تُرسل مخرجات الأوامر (ومنها الإحداثيات) ومقاطع الصور المفتوحة لوضع العلامات إلى مزوّد الخدمة.

انسخ `.psx` و`.files` احتياطياً قبل البدء: البرامج النصية تعدّل المشروع وتحذف نقاط الربط.

## الترخيص

مجاني للاستخدام الشخصي والتجاري. النص الملزم في [LICENSE](LICENSE) (بالتركية والإنجليزية، والتركية هي المرجع).

| ✅ مسموح | ❌ يتطلب إذناً خطياً |
|-----------|----------------------------|
| استخدامه في أعمالك المساحية، ومنها المدفوعة | بيعه أو تأجيره أو ضمّه إلى حزمة مدفوعة |
| بيع نماذج الارتفاع والخرائط والتقارير التي تنتجها | دمج الشيفرة أو المهارة في تطبيق أو منتج أو خدمة أخرى |
| تعديله لاستخدامك الخاص | إزالة إشعار حقوق النشر |
| مشاركته مجاناً مع ترخيصه | |

هذا ليس ترخيصاً مفتوح المصدر ولا ضمان معه. Agisoft وMetashape علامتان تجاريتان لشركة Agisoft LLC، وهذا المشروع غير مرتبط بها.


</div>
