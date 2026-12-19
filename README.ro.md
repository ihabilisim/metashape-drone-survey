<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo/iha-logo-dark.webp">
    <img src="assets/logo/iha-logo.webp" alt="İHA" width="280">
  </picture>
</p>

# metashape-drone-survey

[Türkçe](README.md) | [English](README.en.md) | **Română** | [Deutsch](README.de.md) | [العربية](README.ar.md)

![License](https://img.shields.io/badge/License-free%20to%20use%2C%20no%20resale-green)
![Metashape Pro 2.1.3](https://img.shields.io/badge/Metashape%20Pro-2.1.3-blue)
![macOS](https://img.shields.io/badge/Tested-macOS%20Apple%20Silicon-lightgrey)
![Status: experimental](https://img.shields.io/badge/Status-experimental-orange)

> **De la fotografii din dronă la un grid Arc/Info ASCII de 1 m: fluxul de lucru Agisoft Metashape, pas cu pas, cu agentul dumneavoastră AI.**

Puneți fotografiile într-un singur chunk și furnizați listele punctelor de sprijin (GCP). Scripturile fac alinierea, compensarea, norul de puncte, clasificarea terenului, transformarea de coordonate și DEM-ul. Rulează în Python-ul din Metashape, fără a deschide interfața. Fără server și fără pachete Python suplimentare.

> ⚠️ **Experimental.** Precizia nu a fost încă demonstrată. Citiți [Starea verificării](#starea-verificării) înainte de a preda rezultate.

Agentul vă răspunde în limba dumneavoastră. Fișierele de instrucțiuni și mesajele scripturilor sunt în limba turcă.

**[PPK](.claude/skills/metashape-drone-survey/references/ppk.md)**  Verificați datele GNSS, importați pozițiile camerelor sau procesați DJI MRK și RINEX cu RTKLIB. Fără validare în teren. Ghid în turcă.

## Ce face

- Verificarea calității imaginilor (listează fotografiile sub 0,5; nu le șterge)
- Alinierea fotografiilor, markeri pe punctele de sprijin, puncte de control (check points), optimizarea camerei
- Își verifică singur markerii și vă întreabă doar despre punctele pe care nu le poate rezolva
- Opțional, curățarea punctelor de legătură din afara unei limite (DXF/DWG), de exemplu limita de expropriere; refuză dacă eroarea punctelor de control s-ar înrăutăți
- Copie de siguranță `MASTER_FINAL_ALIGNMENT`, împărțire în 4 părți, nor de puncte (High + Mild), clasificarea terenului
- Transformare în Stereo70 (EPSG:3844) cu cote Marea Neagră 1975
- Un singur fișier `.asc` de 1 m + `.prj`, cu rapoarte RMSE și de suprapunere

## Cerințe

- **Agisoft Metashape Professional** cu licență (testat cu 2.1.3). Programul și licența nu sunt incluse.
- Un agent AI care poate rula comenzi în terminal, sau doar linia de comandă.
- Lista de coordonate a punctelor de sprijin și numele punctelor de control.

## Instalare

Scrieți agentului dumneavoastră (Claude Code, Codex, Gemini CLI, Cursor…):

```
https://github.com/ihabilisim/metashape-drone-survey.git
Install
```

Agentul urmează [KURULUM.md](KURULUM.md): verifică git, descarcă depozitul, găsește Metashape pentru sistemul dumneavoastră de operare și vă cere să confirmați calea. Cu Claude Code instalează și skill-ul în `~/.claude/skills`. Pentru actualizare, trimiteți din nou același mesaj.

Instalarea verifică dacă există `rnx2rtkp` din RTKLIB și îl instalează automat dacă lipsește. Pe macOS și Linux sunt necesare un compilator C și make. Pe Windows se descarcă executabilul oficial. Descărcările sunt verificate prin SHA-256.

<details>
<summary>Instalare manuală</summary>

macOS / Linux:

```bash
git clone https://github.com/ihabilisim/metashape-drone-survey.git ~/metashape-drone-survey
```

```bash
~/metashape-drone-survey/.claude/skills/metashape-drone-survey/scripts/setup.sh --claude
```

Windows (netestat):

```
git clone https://github.com/ihabilisim/metashape-drone-survey.git %USERPROFILE%\metashape-drone-survey
powershell -ExecutionPolicy Bypass -File %USERPROFILE%\metashape-drone-survey\.claude\skills\metashape-drone-survey\scripts\setup.ps1 -Claude
```

Folosiți `--claude` / `-Claude` doar pentru Claude Code. Dacă Metashape nu este găsit, adăugați `--set "<cale>"` (Windows: `-Set`).
</details>

## Utilizare

Deschideți o **sesiune nouă** și scrieți:

```
Start New Project
```

Cu alți agenți decât Claude Code, deschideți sesiunea în folderul descărcat.

1. Agentul vă întreabă unde este folderul proiectului.
2. Cu permisiunea dumneavoastră, creează folderele lipsă:

```
2026-11-30/
├── _DataExport/    # fișiere de predat (DEM_1m.asc)
├── _Project/       # .psx, config.json, copii de siguranță, rapoarte
├── _References/    # liste de puncte de sprijin și de control
└── _Sources/       # fotografii din dronă (un subfolder pentru fiecare zbor)
```

3. Vă cere să puneți listele punctelor în `_References` și, dacă lipsesc, fotografiile în `_Sources`:
   - prima aliniere: separată prin virgulă; nume, latitudine, longitudine, înălțime elipsoidală
   - transformarea finală: separată prin tab; nume, nord (X), est (Y), cotă
4. În Metashape adăugați cu *Workflow → Add Folder* toate zborurile într-un **singur chunk**, salvați proiectul ca `_Project/01_RAW_IMPORT.psx` și **închideți aplicația**.
5. Restul îl face agentul; pe parcurs întreabă numele punctelor de control și, opțional, un fișier cu limita.

## Starea verificării

| Element | Stare |
|------|-------|
| Metashape 2.1.3, macOS Apple Silicon | ✅ A rulat de la `quality` până la `export-asc` |
| Date de test | ⚠️ 24 de fotografii, nu un zbor de cartografiere, puncte **fictive** |
| Precizia măsurătorilor | ❌ Nedemonstrată |
| Instalare, macOS | ✅ Testată cu o copie locală a depozitului |
| Curățarea după limită | ⚠️ A funcționat cu DXF pe date de test; DWG netestat |
| Verificarea markerilor | ⚠️ A detectat un marker pus intenționat greșit, pe date de test |
| Marcarea punctelor reale | ⚠️ În uz la primul proiect real; încă fără rezultat de precizie |
| Împărțirea în 4 părți, grid de geoid, seturi mari, Windows, Linux | ❌ Netestate |

Verificați întotdeauna singuri erorile punctelor de control. Observațiile din proiecte reale sunt binevenite în [Issues](https://github.com/ihabilisim/metashape-drone-survey/issues).

## În afara României

Setările implicite sunt pentru România. Puteți schimba în `config.json` valorile `target.epsg`, `boundary.epsg` și ordinea coloanelor (`columns`); alte sisteme de coordonate nu au fost testate.

## Confidențialitate

Scripturile rulează local și nu fac conexiuni de rețea. Dacă folosiți un agent AI în cloud, rezultatele comenzilor (inclusiv coordonatele) și decupajele de fotografii deschise pentru marcare ajung la acel furnizor.

Faceți o copie a fișierelor `.psx` și `.files` înainte de a începe: scripturile modifică proiectul și șterg puncte de legătură.

## Licență

Gratuit pentru uz personal și comercial. Textul obligatoriu este în [LICENSE](LICENSE) (turcă și engleză; prevalează turca).

| ✅ Permis | ❌ Necesită acord scris |
|-----------|----------------------------|
| Folosirea în propriile lucrări, inclusiv plătite | Vânzarea, închirierea sau includerea într-un pachet plătit |
| Vânzarea DEM-urilor, hărților și rapoartelor produse | Integrarea codului sau a skill-ului în altă aplicație, produs sau serviciu |
| Modificarea pentru uz propriu | Eliminarea mențiunii de drepturi de autor |
| Distribuirea gratuită împreună cu licența | |

Aceasta nu este o licență open source; nu se oferă garanții. Agisoft și Metashape sunt mărci ale Agisoft LLC; proiectul nu este afiliat cu Agisoft.
