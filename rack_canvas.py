"""Wiederverwendbares Rack-Canvas-Widget fuer die Rack-Visualisierung.

Kontur basiert auf OpenCV-Konturfindung (Floodfill + findContours) des Rack.png.
71 Rohpunkte, normalisiert auf (0,0)-(1,1) Referenzrahmen.
"""

import tkinter as tk
from rack_model import (
    COLS, ROWS_LOWER, ROWS_UPPER, ROWS_TOTAL, NUM_POSITIONS,
    PositionState, pos_to_grid,
)


# Farben
COLOR_EMPTY = "#C0C0C0"
COLOR_GOOD = "#2ECC71"
COLOR_BAD = "#E74C3C"
COLOR_UPPER = "#E8E8E8"
COLOR_UPPER_OUTLINE = "#D0D0D0"
COLOR_RACK_FILL = "#F5F5F0"
COLOR_RACK_OUTLINE = "#333333"
COLOR_HIGHLIGHT = "#FF8C00"
COLOR_TEXT = "#333333"
COLOR_TEXT_SMALL = "#666666"

# --- Kontur-Rohpunkte aus OpenCV-Analyse ---
# Referenzrahmen: Bounding-Box (12,13)-(289,276) = 277x263 px
# Normalisiert: x_norm = (x-12)/277, y_norm = (y-13)/263
# Reihenfolge: im Uhrzeigersinn, Start oben-links
_REF_W, _REF_H = 277, 263
_REF_OX, _REF_OY = 12, 13

_RAW_CONTOUR_PX = [
    # Obere Kante links -> rechts (mit Eckenrundung + 2 Stapelnuten)
    (18,  13), (30,  13),                           # Oberkante Start
    (30,  18), (31,  19), (40,  19), (41,  18),     # Linke Nut oben
    (41,  13), (262, 13),                           # Oberkante Mitte
    (262, 18), (263, 19), (272, 19), (273, 18),     # Rechte Nut oben
    (273, 13), (285, 13),                           # Oberkante Ende
    # Ecke oben-rechts
    (286, 14), (287, 14), (288, 15), (288, 17), (289, 18),
    # Rechte Kante oben -> unten (mit 2 Stapelnuten)
    (289, 29),
    (288, 30), (285, 30), (284, 31),                # Obere Nut rechts
    (284, 40),
    (285, 41), (289, 41),                           # Zurueck zur Kante
    (289, 249),
    (288, 250), (285, 250), (284, 251),             # Untere Nut rechts
    (284, 259),
    (285, 260), (288, 260), (289, 261),             # Zurueck
    # Ecke unten-rechts
    (289, 272), (288, 273), (288, 274), (286, 276),
    # Untere Kante rechts -> links (mit Mittel-Nut = Poka-Yoke)
    (157, 276), (156, 275), (156, 272), (155, 271), # Rechte Flanke der Nut
    (147, 271),                                      # Nut-Boden
    (146, 272), (146, 276),                          # Linke Flanke der Nut
    (16,  276),                                      # Unterkante Ende
    # Ecke unten-links
    (14,  274), (14,  273), (13,  272),
    # Linke Kante unten -> oben (mit 2 Stapelnuten)
    (13,  261),
    (14,  260), (18,  260), (19,  259),             # Untere Nut links
    (19,  251),
    (18,  250), (14,  250), (12,  248),             # Zurueck
    (13,  236),                                      # Linke Kante Mitte
    (13,  41),
    (18,  41), (19,  40),                           # Obere Nut links
    (19,  31),
    (14,  30), (13,  29),                           # Zurueck
    # Ecke oben-links
    (13,  18), (14,  17), (14,  16), (16,  14), (17,  14),
]

# Normalisierte Kontur berechnen
CONTOUR_NORMALIZED = [
    ((x - _REF_OX) / _REF_W, (y - _REF_OY) / _REF_H)
    for x, y in _RAW_CONTOUR_PX
]

# Rack-Aspekt aus Konturdaten
RACK_ASPECT = _REF_H / _REF_W  # 263/277 = 0.9495

MARGIN_FRAC = 0.06
CIRCLE_RADIUS_FRAC = 0.022

# Kreis-Positionen (Mitte, Fraktion der Rack-Breite/Hoehe)
COL_FRACS = [
    (27-_REF_OX)/_REF_W, (44-_REF_OX)/_REF_W, (62-_REF_OX)/_REF_W,
    (79-_REF_OX)/_REF_W, (97-_REF_OX)/_REF_W, (115-_REF_OX)/_REF_W,
    (133-_REF_OX)/_REF_W, (151-_REF_OX)/_REF_W, (169-_REF_OX)/_REF_W,
    (187-_REF_OX)/_REF_W, (205-_REF_OX)/_REF_W, (223-_REF_OX)/_REF_W,
    (241-_REF_OX)/_REF_W, (258-_REF_OX)/_REF_W, (275-_REF_OX)/_REF_W,
]

_upper_rows = [
    (27-_REF_OY)/_REF_H, (44-_REF_OY)/_REF_H, (62-_REF_OY)/_REF_H,
    (79-_REF_OY)/_REF_H, (97-_REF_OY)/_REF_H, (115-_REF_OY)/_REF_H,
    (134-_REF_OY)/_REF_H,
]
_lower_rows = [
    (155-_REF_OY)/_REF_H, (175-_REF_OY)/_REF_H, (192-_REF_OY)/_REF_H,
    (210-_REF_OY)/_REF_H, (228-_REF_OY)/_REF_H, (246-_REF_OY)/_REF_H,
    (264-_REF_OY)/_REF_H,
]
ROW_FRACS = _upper_rows + _lower_rows


class RackCanvas(tk.Canvas):
    """Canvas-Widget das ein Rack mit 105 interaktiven Positionen zeichnet."""

    def __init__(self, parent, width=450, interactive=True, title="", on_change=None, **kwargs):
        height = int(width * (1 + 2 * MARGIN_FRAC) * RACK_ASPECT)
        super().__init__(parent, width=width, height=height,
                         bg="white", highlightthickness=0, **kwargs)
        self._canvas_width = width
        self._canvas_height = height
        self._interactive = interactive
        self._title = title
        self._on_change = on_change

        # Zustand: 105 Positionen
        self._states = [PositionState.EMPTY] * NUM_POSITIONS
        self._highlights = set()
        self._circle_items = {}
        self._circle_centers = {}
        self._tooltip = None
        self._tooltip_item = None

        # Rack-Zeichenbereich berechnen
        margin = width * MARGIN_FRAC
        self._rack_x = margin
        self._rack_y = margin
        self._rack_w = width - 2 * margin
        self._rack_h = self._rack_w * RACK_ASPECT

        new_height = int(self._rack_h + 2 * margin)
        self._canvas_height = new_height
        self.config(height=new_height)

        self._draw()

        if self._interactive:
            self.bind("<Button-1>", self._on_click)
            self.bind("<Motion>", self._on_motion)
            self.bind("<Leave>", self._on_leave)

    def _draw(self):
        """Komplette Neuzeichnung."""
        self.delete("all")
        self._circle_items.clear()
        self._circle_centers.clear()
        self._draw_rack_outline()
        self._draw_circles()
        if self._title:
            self._draw_title()

    def _draw_title(self):
        margin = self._canvas_width * MARGIN_FRAC
        self.create_text(
            margin, margin * 0.4,
            text=self._title, anchor="w",
            font=("Segoe UI", 10, "bold"), fill=COLOR_TEXT
        )

    def _draw_rack_outline(self):
        """Rack-Kontur 1:1 aus OpenCV-Konturdaten (71 Punkte, normalisiert)."""
        rx, ry, w, h = self._rack_x, self._rack_y, self._rack_w, self._rack_h

        # Normalisierte Konturpunkte auf Canvas-Koordinaten umrechnen
        points = []
        for nx, ny in CONTOUR_NORMALIZED:
            points.append(rx + nx * w)
            points.append(ry + ny * h)

        self.create_polygon(points, fill=COLOR_RACK_FILL,
                           outline=COLOR_RACK_OUTLINE, width=2, smooth=False)

        # Trennlinie zwischen oberer und unterer Haelfte
        divider_y = ry + h * 0.50
        self.create_line(rx + w * 0.03, divider_y, rx + w * 0.97, divider_y,
                         fill="#AAAAAA", width=1, dash=(4, 4))

    def _draw_circles(self):
        """Zeichnet alle Kreise (obere Haelfte inaktiv, untere interaktiv)."""
        x, y, w, h = self._rack_x, self._rack_y, self._rack_w, self._rack_h
        cr = w * CIRCLE_RADIUS_FRAC

        # Obere Haelfte (nicht-interaktiv)
        for row_idx in range(ROWS_UPPER):
            cy = y + h * ROW_FRACS[row_idx]
            for col_idx in range(COLS):
                cx = x + w * COL_FRACS[col_idx]
                self.create_oval(
                    cx - cr, cy - cr, cx + cr, cy + cr,
                    fill=COLOR_UPPER, outline=COLOR_UPPER_OUTLINE, width=1
                )

        # Untere Haelfte (interaktiv, Positionen 1-105)
        for pos_num in range(1, NUM_POSITIONS + 1):
            col, row = pos_to_grid(pos_num)
            frac_row_idx = ROWS_UPPER + (ROWS_LOWER - 1 - row)
            cx = x + w * COL_FRACS[col]
            cy = y + h * ROW_FRACS[frac_row_idx]
            self._circle_centers[pos_num] = (cx, cy)

            state = self._states[pos_num - 1]
            fill_color = self._state_color(state)
            outline_color = COLOR_RACK_OUTLINE
            outline_width = 1.5

            if pos_num in self._highlights:
                outline_color = COLOR_HIGHLIGHT
                outline_width = 3

            item = self.create_oval(
                cx - cr, cy - cr, cx + cr, cy + cr,
                fill=fill_color, outline=outline_color, width=outline_width,
                tags=f"pos_{pos_num}"
            )
            self._circle_items[pos_num] = item

            if cr >= 8:
                font_size = max(6, int(cr * 0.7))
                self.create_text(
                    cx, cy, text=str(pos_num),
                    font=("Segoe UI", font_size), fill=COLOR_TEXT_SMALL,
                    tags=f"label_{pos_num}"
                )

    def _state_color(self, state: PositionState) -> str:
        if state == PositionState.GOOD:
            return COLOR_GOOD
        elif state == PositionState.BAD:
            return COLOR_BAD
        return COLOR_EMPTY

    def _find_position(self, event_x: float, event_y: float) -> int:
        """Findet die Position unter dem Mauszeiger. Gibt 0 zurueck wenn keine."""
        cr = self._rack_w * CIRCLE_RADIUS_FRAC * 1.5
        for pos_num, (cx, cy) in self._circle_centers.items():
            dx = event_x - cx
            dy = event_y - cy
            if dx * dx + dy * dy <= cr * cr:
                return pos_num
        return 0

    def _on_click(self, event):
        pos = self._find_position(event.x, event.y)
        if pos == 0:
            return
        current = self._states[pos - 1]
        cycle = {
            PositionState.EMPTY: PositionState.GOOD,
            PositionState.GOOD: PositionState.BAD,
            PositionState.BAD: PositionState.EMPTY,
        }
        self._states[pos - 1] = cycle[current]
        self._redraw_position(pos)
        if self._on_change:
            self._on_change()

    def _on_motion(self, event):
        pos = self._find_position(event.x, event.y)
        if pos == self._tooltip_item:
            return
        self._hide_tooltip()
        if pos > 0:
            self._show_tooltip(event.x, event.y, pos)

    def _on_leave(self, event):
        self._hide_tooltip()

    def _show_tooltip(self, x: float, y: float, pos_num: int):
        state = self._states[pos_num - 1]
        state_text = {"leer": "Leer", "gut": "Gut", "schlecht": "Schlecht"}[state.value]
        text = f"Position {pos_num}: {state_text}"
        self._tooltip_item = pos_num

        tx, ty = x + 15, y - 10
        self._tooltip = [
            self.create_rectangle(tx - 2, ty - 12, tx + len(text) * 7 + 4, ty + 6,
                                  fill="#FFFFDD", outline="#999999", tags="tooltip"),
            self.create_text(tx + 2, ty - 3, text=text, anchor="w",
                             font=("Segoe UI", 9), fill="#333333", tags="tooltip")
        ]

    def _hide_tooltip(self):
        self.delete("tooltip")
        self._tooltip = None
        self._tooltip_item = None

    def _redraw_position(self, pos_num: int):
        """Einzelne Position neu zeichnen."""
        if pos_num not in self._circle_items:
            return
        state = self._states[pos_num - 1]
        fill_color = self._state_color(state)
        outline_color = COLOR_HIGHLIGHT if pos_num in self._highlights else COLOR_RACK_OUTLINE
        outline_width = 3 if pos_num in self._highlights else 1.5
        self.itemconfig(self._circle_items[pos_num],
                        fill=fill_color, outline=outline_color, width=outline_width)

    # --- Oeffentliche API ---

    def set_pattern(self, positions: list):
        """Setzt alle 105 Positionen. positions ist list[PositionState]."""
        if len(positions) != NUM_POSITIONS:
            raise ValueError(f"Erwartet {NUM_POSITIONS} Positionen")
        self._states = list(positions)
        self._highlights.clear()
        self._draw()

    def get_pattern(self) -> list:
        """Gibt die aktuellen 105 PositionStates zurueck."""
        return list(self._states)

    def set_highlights(self, pos_numbers: list, color: str = COLOR_HIGHLIGHT):
        """Markiert die angegebenen Positionen mit Highlight-Rahmen."""
        self._highlights = set(pos_numbers)
        for pos_num in range(1, NUM_POSITIONS + 1):
            self._redraw_position(pos_num)

    def clear_highlights(self):
        self._highlights.clear()
        for pos_num in range(1, NUM_POSITIONS + 1):
            self._redraw_position(pos_num)

    def clear_all(self):
        """Setzt alle Positionen auf EMPTY."""
        self._states = [PositionState.EMPTY] * NUM_POSITIONS
        self._highlights.clear()
        self._draw()

    def get_state(self, pos_num: int) -> PositionState:
        return self._states[pos_num - 1]

    def set_state(self, pos_num: int, state: PositionState):
        self._states[pos_num - 1] = state
        self._redraw_position(pos_num)
