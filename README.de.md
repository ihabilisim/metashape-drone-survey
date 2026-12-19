<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo/iha-logo-dark.webp">
    <img src="assets/logo/iha-logo.webp" alt="İHA" width="280">
  </picture>
</p>

# metashape-drone-survey

[Türkçe](README.md) | [English](README.en.md) | [Română](README.ro.md) | **Deutsch** | [العربية](README.ar.md)

![License](https://img.shields.io/badge/License-free%20to%20use%2C%20no%20resale-green)
![Metashape Pro 2.1.3](https://img.shields.io/badge/Metashape%20Pro-2.1.3-blue)
![macOS](https://img.shields.io/badge/Tested-macOS%20Apple%20Silicon-lightgrey)
![Status: experimental](https://img.shields.io/badge/Status-experimental-orange)

> **Von Drohnenfotos zum 1-m-Arc/Info-ASCII-Grid: der Agisoft-Metashape-Workflow Schritt für Schritt mit Ihrem KI-Agenten.**

Sie laden die Fotos in einen Chunk und liefern die Passpunktlisten (GCP). Skripte übernehmen Ausrichtung, Ausgleichung, Punktwolke, Bodenklassifizierung, Koordinatentransformation und DEM. Sie laufen im Python von Metashape, ohne die Oberfläche zu öffnen. Kein Server, keine zusätzlichen Python-Pakete.

> ⚠️ **Experimentell.** Die Genauigkeit ist noch nicht nachgewiesen. Lesen Sie den [Prüfstand](#prüfstand), bevor Sie Ergebnisse abgeben.

Der Agent antwortet in Ihrer Sprache. Die Anleitungsdateien und Skriptmeldungen sind auf Türkisch.

**[PPK](.claude/skills/metashape-drone-survey/references/ppk.md)**  GNSS-Daten prüfen, Kamerapositionen importieren oder DJI-MRK und RINEX mit RTKLIB auswerten. Noch kein Feldtest. Anleitung auf Türkisch.

## Funktionen

- Prüfung der Bildqualität (listet Fotos unter 0,5; löscht nichts)
- Fotoausrichtung, Passpunktmarker, Kontrollpunkte (Check Points), Kameraoptimierung
- Prüft die selbst gesetzten Marker und fragt nur bei Passpunkten nach, die er nicht klären kann
- Optionale Bereinigung der Verknüpfungspunkte außerhalb einer Grenzdatei (DXF/DWG); wird verweigert, wenn sich der Kontrollpunktfehler verschlechtern würde
- Sicherung `MASTER_FINAL_ALIGNMENT`, Teilung in 4 Abschnitte, Punktwolke (High + Mild), Bodenklassifizierung
- Transformation nach Stereo70 (EPSG:3844) mit Höhen Schwarzes Meer 1975 (Rumänien)
- Ein zusammengeführtes 1-m-`.asc` + `.prj` mit Berichten zu RMSE und Überlappung

## Voraussetzungen

- Lizenziertes **Agisoft Metashape Professional** (getestet mit 2.1.3). Software und Lizenz sind nicht enthalten.
- Ein KI-Agent, der Terminalbefehle ausführen kann, oder nur die Kommandozeile.
- Eine Koordinatenliste der Passpunkte und die Namen der Kontrollpunkte.

## Installation

Schreiben Sie Ihrem Agenten (Claude Code, Codex, Gemini CLI, Cursor …):

```
https://github.com/ihabilisim/metashape-drone-survey.git
Install
```

Der Agent folgt [KURULUM.md](KURULUM.md): Er prüft git, lädt das Repository herunter, sucht Metashape für Ihr Betriebssystem und lässt Sie den Pfad bestätigen. Mit Claude Code installiert er zusätzlich den Skill nach `~/.claude/skills`. Zum Aktualisieren senden Sie dieselbe Nachricht erneut.

Die Installation prüft, ob `rnx2rtkp` aus RTKLIB vorhanden ist, und installiert es bei Bedarf automatisch. macOS und Linux benötigen einen C-Compiler und make. Windows lädt die offizielle Programmdatei herunter. Downloads werden mit SHA-256 geprüft.

<details>
<summary>Manuelle Installation</summary>

macOS / Linux:

```bash
git clone https://github.com/ihabilisim/metashape-drone-survey.git ~/metashape-drone-survey
```

```bash
~/metashape-drone-survey/.claude/skills/metashape-drone-survey/scripts/setup.sh --claude
```

Windows (ungetestet):

```
git clone https://github.com/ihabilisim/metashape-drone-survey.git %USERPROFILE%\metashape-drone-survey
powershell -ExecutionPolicy Bypass -File %USERPROFILE%\metashape-drone-survey\.claude\skills\metashape-drone-survey\scripts\setup.ps1 -Claude
```

`--claude` / `-Claude` nur für Claude Code verwenden. Wird Metashape nicht gefunden, geben Sie `--set "<Pfad>"` an (Windows: `-Set`).
</details>

## Verwendung

Öffnen Sie eine **neue Sitzung** und schreiben Sie:

```
Start New Project
```

Bei anderen Agenten als Claude Code öffnen Sie die Sitzung im heruntergeladenen Ordner.

1. Der Agent fragt nach Ihrem Projektordner.
2. Mit Ihrer Erlaubnis legt er fehlende Ordner an:

```
2026-11-30/
├── _DataExport/    # Abgabedateien (DEM_1m.asc)
├── _Project/       # .psx, config.json, Sicherungen, Berichte
├── _References/    # Passpunkt- und Kontrollpunktlisten
└── _Sources/       # Drohnenfotos (ein Unterordner je Flug)
```

3. Er bittet Sie, die Passpunktlisten in `_References` und, falls sie fehlen, die Fotos in `_Sources` zu legen:
   - erste Ausrichtung: durch Komma getrennt; Name, Breite, Länge, ellipsoidische Höhe
   - abschließende Transformation: durch Tabulator getrennt; Name, Hochwert (Nord), Rechtswert (Ost), Höhe
4. In Metashape fügen Sie mit *Workflow → Add Folder* alle Flüge in **einen Chunk** ein, speichern das Projekt als `_Project/01_RAW_IMPORT.psx` und **schließen das Programm**.
5. Den Rest erledigt der Agent; unterwegs fragt er nach den Kontrollpunkten und optional nach einer Grenzdatei.

## Prüfstand

| Punkt | Stand |
|------|-------|
| Metashape 2.1.3, macOS Apple Silicon | ✅ Von `quality` bis `export-asc` durchgelaufen |
| Testdaten | ⚠️ 24 Fotos, kein Kartierungsflug, **synthetische** Passpunkte |
| Messgenauigkeit | ❌ Nicht nachgewiesen |
| Installation, macOS | ✅ Mit einer lokalen Kopie des Repositorys getestet |
| Grenzbereinigung | ⚠️ Mit DXF auf Testdaten gelaufen; DWG ungetestet |
| Markerprüfung | ⚠️ Fand einen absichtlich falsch gesetzten Marker auf Testdaten |
| Markieren echter Passpunkte | ⚠️ Im ersten echten Projekt im Einsatz; noch keine Genauigkeitswerte |
| Teilung in 4 Abschnitte, Geoidgitter, große Datensätze, Windows, Linux | ❌ Ungetestet |

Prüfen Sie die Fehler der Kontrollpunkte immer selbst. Rückmeldungen aus echten Projekten sind unter [Issues](https://github.com/ihabilisim/metashape-drone-survey/issues) sehr willkommen.

## Außerhalb Rumäniens

Die Voreinstellungen gelten für Rumänien. In `config.json` können Sie `target.epsg`, `boundary.epsg` und die Spaltenreihenfolge (`columns`) ändern; andere Koordinatensysteme wurden nicht getestet.

## Datenschutz

Die Skripte laufen lokal und bauen keine Netzwerkverbindung auf. Mit einem Cloud-KI-Agenten werden Befehlsausgaben (auch Koordinaten) und die zum Markieren geöffneten Bildausschnitte an den Anbieter übertragen.

Sichern Sie vor Beginn `.psx` und `.files`: Die Skripte verändern das Projekt und löschen Verknüpfungspunkte.

## Lizenz

Kostenlos für private und gewerbliche Nutzung. Verbindlich ist [LICENSE](LICENSE) (Türkisch und Englisch; Türkisch hat Vorrang).

| ✅ Erlaubt | ❌ Nur mit schriftlicher Genehmigung |
|-----------|----------------------------|
| Nutzung für eigene Vermessungsarbeiten, auch bezahlte | Verkaufen, vermieten oder in ein kostenpflichtiges Paket aufnehmen |
| Verkauf der erzeugten DEM, Karten und Berichte | Code oder Skill in eine andere App, ein Produkt oder einen Dienst einbauen |
| Anpassen für den eigenen Gebrauch | Den Urheberrechtsvermerk entfernen |
| Kostenlose Weitergabe mit Lizenz | |

Dies ist keine Open-Source-Lizenz; es gibt keine Gewährleistung. Agisoft und Metashape sind Marken von Agisoft LLC; dieses Projekt steht in keiner Verbindung zu Agisoft.
