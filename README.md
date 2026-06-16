<div align="center">

# Rack-Position Qualifizierungstool

**Visuelle Qualitaetskontrolle fuer Bauteiltraeger mit 105 Positionen**

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Tkinter](https://img.shields.io/badge/GUI-Tkinter-FF6F00?style=for-the-badge)](https://docs.python.org/3/library/tkinter.html)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D4?style=for-the-badge&logo=windows&logoColor=white)](https://www.microsoft.com/windows)

---

Desktop-Anwendung zur Qualifizierung von Bauteiltraeger-Positionen (Racks).
Definiere Soll-Muster, erfasse Ist-Zustaende und vergleiche beide mit detaillierter Abweichungsanalyse.

<br>

<img src="Rack.png" alt="Rack Schema" width="280">

*15x7 Raster mit 105 qualifizierbaren Positionen*

</div>

---

## Highlights

<table>
<tr>
<td width="50%" valign="top">

### Soll / Ist Vergleich
Definiere ein Soll-Muster (Dummy Rack) und vergleiche es mit dem erkannten Ist-Zustand. Abweichungen werden farblich hervorgehoben und einzeln aufgelistet.

</td>
<td width="50%" valign="top">

### Export & Reporting
Exportiere Vergleichsergebnisse als **PNG-Bild** oder **PDF-Report** mit allen Metriken, visueller Darstellung und Abweichungsdetails.

</td>
</tr>
<tr>
<td width="50%" valign="top">

### Projekt-Persistenz
Speichere den kompletten App-Zustand (Soll + Ist + Vergleich) als Projektdatei und lade ihn jederzeit wieder.

</td>
<td width="50%" valign="top">

### Interaktives Canvas
Klicke direkt auf Positionen um den Zustand zu aendern: `Leer` → `Gut` → `Schlecht` → `Leer`. Tooltips zeigen den aktuellen Status.

</td>
</tr>
</table>

---

## Screenshots

> Starte die App und erstelle eigene Screenshots.
> Lege sie unter `docs/images/` ab und ersetze die Platzhalter.

| Soll-Muster definieren | Vergleich ausfuehren |
|:-:|:-:|
| *`docs/images/screenshot_soll.png`* | *`docs/images/screenshot_vergleich.png`* |

---

## Schnellstart

### Voraussetzungen

- **Python 3.10+**
- Tkinter (in den meisten Python-Installationen enthalten)

### Installation

```bash
git clone https://github.com/martymichel/rack_position_app.git
cd rack_position_app
pip install Pillow reportlab
```

### Starten

```bash
python rack_app.py
```

---

## Bedienung

| Aktion | Shortcut | Beschreibung |
|--------|----------|--------------|
| Neuer Dummy | `Ctrl+N` | Erstellt ein neues leeres Soll-Rack |
| Speichern | `Ctrl+S` | Speichert das aktuelle Dummy-Rack |
| Vergleichen | `F5` | Fuehrt Soll/Ist-Vergleich durch |
| Position aendern | `Klick` | Toggelt: Leer → Gut → Schlecht |

### Workflow

```
1. Neuen Dummy erstellen oder aus Liste waehlen
2. Soll-Muster per Klick oder Preset definieren
3. Ist-Muster im rechten Panel eintragen
4. F5 druecken → Vergleichsergebnis mit Metriken
5. Optional: Als PNG/PDF exportieren oder Projekt speichern
```

### Presets

| Preset | Beschreibung |
|--------|-------------|
| Leer | Alle 105 Positionen leer |
| Nur Gut | Alle Positionen auf "Gut" |
| Nur Schlecht | Alle Positionen auf "Schlecht" |
| Gut/Schlecht gemischt | Schachbrettmuster |

---

## Vergleichsmetriken

Das Tool berechnet bei jedem Vergleich:

| Metrik | Beschreibung |
|--------|-------------|
| **Uebereinstimmung** | Anzahl identischer Positionen (z.B. `98/105`) |
| **Quote** | Prozentualer Match (`93.3%`) |
| **Falsch Positiv** | Soll = Schlecht, Ist = Gut |
| **Falsch Negativ** | Soll = Gut, Ist = Schlecht |
| **Abweichungen** | Gesamtzahl abweichender Positionen |

Farbcodierung der Quote:
- `>= 100%` → Gruen
- `>= 90%` → Orange
- `< 90%` → Rot

---

## Architektur

```
rack_position_app/
├── rack_app.py          # Hauptanwendung (UI, Toolbar, Projektlogik)
├── rack_canvas.py       # Wiederverwendbares Canvas-Widget (105 Positionen)
├── rack_model.py        # Datenmodell, Vergleichslogik, RackManager
├── rack_export.py       # PDF-Export mit reportlab
├── Rack.png             # Referenzbild (OpenCV-Konturquelle)
├── data/                # Gespeicherte Dummy-Racks
│   └── dummy_racks.json
└── projects/            # Gespeicherte Projektzustaende
    └── *.json
```

### Moduluebersicht

```mermaid
graph LR
    A[rack_app.py] --> B[rack_canvas.py]
    A --> C[rack_model.py]
    A --> D[rack_export.py]
    D --> B
    B --> C
```

| Modul | Verantwortung |
|-------|--------------|
| `rack_model.py` | `RackPattern`, `RackManager`, `compare()`, Preset-Generatoren |
| `rack_canvas.py` | `RackCanvas` Widget mit OpenCV-Kontur, interaktive Positionen |
| `rack_app.py` | `RackPositionApp` GUI, Dummy-Verwaltung, Bild-Export, Projekte |
| `rack_export.py` | PDF-Report-Generierung mit reportlab |

---

## Tech Stack

| Komponente | Technologie |
|-----------|------------|
| GUI | Tkinter + ttk |
| Canvas-Rendering | Tk Canvas mit OpenCV-Konturdaten |
| Bild-Export | Pillow (PIL) |
| PDF-Export | reportlab |
| Datenhaltung | JSON (Dateisystem) |

---

## Lizenz

Dieses Projekt steht unter der [MIT-Lizenz](LICENSE).

---

<div align="center">

**Built with Python & Tkinter**

</div>
