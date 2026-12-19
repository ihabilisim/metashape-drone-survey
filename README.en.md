<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo/iha-logo-dark.webp">
    <img src="assets/logo/iha-logo.webp" alt="İHA" width="280">
  </picture>
</p>

# metashape-drone-survey

[Türkçe](README.md) | **English** | [Română](README.ro.md) | [Deutsch](README.de.md) | [العربية](README.ar.md)

![License: free to use, no resale](https://img.shields.io/badge/License-free%20to%20use%2C%20no%20resale-green)
![Metashape Pro 2.1.3](https://img.shields.io/badge/Metashape%20Pro-2.1.3-blue)
![macOS](https://img.shields.io/badge/Tested-macOS%20Apple%20Silicon-lightgrey)
![Status: experimental](https://img.shields.io/badge/Status-experimental-orange)

> **From drone photos to a 1 m Arc/Info ASCII Grid: run an Agisoft Metashape workflow step by step with your AI agent.**

You put the photos into one chunk and provide your ground control point (GCP) lists; scripts handle alignment,
adjustment, point cloud, ground classification, coordinate transformation and DEM. They run inside Metashape's own
Python without opening the interface. No server, no extra Python packages.

> ⚠️ **Experimental.** Accuracy has not yet been proven. Read [Verification status](#verification-status) before
> delivering any result.

The agent talks to you in your own language. The instruction files and script messages are written in Turkish.

**[PPK](.claude/skills/metashape-drone-survey/references/ppk.md)**  Audit GNSS files, import camera centres or process DJI MRK and RINEX with RTKLIB. No field validation yet. Guide in Turkish.

## What it does

- Image Quality check (lists photos below 0.5; does not delete them)
- Align Photos, GCP markers, check points, camera optimization
- Reviews its own marker pins and asks you only about the GCPs it cannot resolve
- Optional tie point cleanup outside a boundary file (DXF/DWG); refuses if it would worsen check point error
- `MASTER_FINAL_ALIGNMENT` backup, split into 4 parts, High + Mild point cloud, ground classification
- Transformation to Stereo70 (EPSG:3844) + Black Sea 1975 heights (Romania)
- One merged 1 m `.asc` + `.prj`, with RMSE and overlap reports

## Requirements

- A licensed **Agisoft Metashape Professional** (tested with 2.1.3). No Agisoft software or license is included.
- An AI agent that can run terminal commands, or the command line alone.
- A GCP coordinate list and the names of your check points.

## Installation

Tell your agent (Claude Code, Codex, Gemini CLI, Cursor…):

```
https://github.com/ihabilisim/metashape-drone-survey.git
Install
```

The agent follows [KURULUM.md](KURULUM.md): checks git, downloads the repository, finds Metashape for your operating

Setup checks for RTKLIB’s `rnx2rtkp` and installs it automatically if missing. macOS and Linux require a C compiler and make. Windows downloads the official executable. Downloads are verified with SHA-256.
system and asks you to confirm the path. With Claude Code it also installs the skill into `~/.claude/skills`.
To update, send the same message again.

<details>
<summary>Manual installation</summary>

macOS / Linux:

```bash
git clone https://github.com/ihabilisim/metashape-drone-survey.git ~/metashape-drone-survey
```

```bash
~/metashape-drone-survey/.claude/skills/metashape-drone-survey/scripts/setup.sh --claude
```

Windows (untested):

```
git clone https://github.com/ihabilisim/metashape-drone-survey.git %USERPROFILE%\metashape-drone-survey
powershell -ExecutionPolicy Bypass -File %USERPROFILE%\metashape-drone-survey\.claude\skills\metashape-drone-survey\scripts\setup.ps1 -Claude
```

Use `--claude` / `-Claude` only for Claude Code. If Metashape is not found, pass `--set "<path>"` (`-Set` on Windows).
</details>

## Usage

Open a **new session** and write:

```
Start New Project
```

With agents other than Claude Code, open the session in the downloaded folder.

1. The agent asks where your project folder is.
2. With your permission it creates the missing folders:

```
2026-11-30/
├── _DataExport/    # deliverables (DEM_1m.asc)
├── _Project/       # .psx, config.json, backups, reports
├── _References/    # GCP and check point lists
└── _Sources/       # drone photos (one subfolder per flight)
```

3. It asks you to put the GCP lists into `_References` and, if missing, the photos into `_Sources`:
   - first alignment: comma separated; name, latitude, longitude, ellipsoidal height
   - final transformation: tab separated; name, northing, easting, height
4. In Metashape you use *Workflow → Add Folder* to add all flights to **one chunk**, save the project as
   `_Project/01_RAW_IMPORT.psx` and **close the application**.
5. The agent does the rest, asking for check point names and an optional boundary file on the way.

## Verification status

| Item | Status |
|------|--------|
| Metashape 2.1.3, macOS Apple Silicon | ✅ Ran from `quality` to `export-asc` |
| Test data | ⚠️ 24 photos, not a mapping flight, **synthetic** GCPs |
| Survey accuracy | ❌ Not proven |
| Installation, macOS | ✅ Tested with a local copy of the repository |
| Boundary cleanup | ⚠️ Worked with DXF on test data; DWG reading untested |
| Marker review | ⚠️ Caught a deliberately misplaced pin on test data |
| Real GCP target marking | ⚠️ In use on the first real project; no accuracy result shared yet |
| 4-part split, geoid grid, large datasets, Windows, Linux | ❌ Untested |

Always check the check point errors yourself. Feedback from real projects is very welcome in
[Issues](https://github.com/ihabilisim/metashape-drone-survey/issues).

## Outside Romania

Defaults target Romania. You can change `target.epsg`, `boundary.epsg` and the column order (`columns`) in
`config.json`; other coordinate systems have not been tested.

## Privacy

The scripts run locally and make no network connections. If you use a cloud AI agent, command output (including
coordinates) and the photo crops it opens to place markers are sent to that provider.

Back up your `.psx` and `.files` before you start: the scripts modify the project and delete tie points.

## License

Free for personal and commercial use. The binding text is in [LICENSE](LICENSE) (Turkish and English; Turkish prevails).

| ✅ Allowed | ❌ Needs written permission |
|-----------|----------------------------|
| Using it in your own survey work, including paid work | Selling, renting or bundling it in a paid package |
| Selling the DEMs, maps and reports you produce | Embedding the code or skill into another app, product or service |
| Modifying it for your own use | Removing the copyright notice |
| Sharing it free of charge with its license | |

This is not an open source license; there is no warranty. Agisoft and Metashape are trademarks of Agisoft LLC; this
project is not affiliated with Agisoft.
