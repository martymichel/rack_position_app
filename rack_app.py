"""Rack-Position Qualifizierungstool - Hauptanwendung.

A) Dummy-Rack-Liste links mit Sofortwechsel
B) Bild-Export ohne Datei-Sperre (PIL-basiertes Rendering statt Screenshot)
C) Persistentes Speichern als Projekte (Soll + Ist + Vergleich)
"""

import json
import os
import tkinter as tk
from datetime import datetime
from tkinter import ttk, messagebox, filedialog

from rack_model import (
    NUM_POSITIONS, PositionState, RackPattern, RackManager, compare,
)
from rack_canvas import RackCanvas


DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
PROJECTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "projects")

PRESETS = {
    "Leer": "create_empty",
    "Nur Gut": "create_all_good",
    "Nur Schlecht": "create_all_bad",
    "Gut/Schlecht gemischt": "create_mixed",
}


class RackPositionApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Rack-Position Qualifizierungstool")
        self.root.configure(bg="#F0F0F0")
        self.root.minsize(1200, 680)

        self.manager = RackManager(DATA_DIR)
        self.manager.load()

        self.current_rack_id = tk.StringVar(value="")
        self.current_rack_name = tk.StringVar(value="")
        self.current_project = None  # Aktueller Projektpfad
        self.comparison_result = None

        self._build_ui()
        self._refresh_rack_list()
        self._update_statusbar("Bereit")

        self.root.bind("<Control-n>", lambda e: self._new_dummy())
        self.root.bind("<Control-s>", lambda e: self._save_dummy())
        self.root.bind("<F5>", lambda e: self._run_comparison())

    # ======================= UI-Aufbau =======================

    def _build_ui(self):
        self._build_toolbar()

        main_frame = tk.Frame(self.root, bg="#F0F0F0")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # A) Linkes Panel: Rackliste + Soll-Canvas
        self.soll_frame = tk.LabelFrame(main_frame, text=" SOLL (Dummy Rack) ",
                                         font=("Segoe UI", 11, "bold"),
                                         bg="#F0F0F0", padx=8, pady=5)
        self.soll_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 3))
        self._build_soll_panel()

        # Mittleres Panel (Vergleich)
        self.vergleich_frame = tk.LabelFrame(main_frame, text=" VERGLEICH ",
                                              font=("Segoe UI", 11, "bold"),
                                              bg="#F0F0F0", padx=10, pady=5)
        self.vergleich_frame.pack(side=tk.LEFT, fill=tk.Y, padx=3)
        self._build_vergleich_panel()

        # Rechtes Panel (Ist)
        self.ist_frame = tk.LabelFrame(main_frame, text=" IST (Erkanntes Muster) ",
                                        font=("Segoe UI", 11, "bold"),
                                        bg="#F0F0F0", padx=8, pady=5)
        self.ist_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(3, 0))
        self._build_ist_panel()

        self._build_statusbar()

    def _build_toolbar(self):
        toolbar = tk.Frame(self.root, bg="#E0E0E0", padx=5, pady=4)
        toolbar.pack(fill=tk.X)

        btn_style = {"font": ("Segoe UI", 9), "padx": 8, "pady": 3, "bg": "#FFFFFF",
                     "activebackground": "#D0D0D0", "relief": "flat", "bd": 1}

        tk.Button(toolbar, text="Neuer Dummy", command=self._new_dummy, **btn_style).pack(side=tk.LEFT, padx=2)
        tk.Button(toolbar, text="Speichern", command=self._save_dummy, **btn_style).pack(side=tk.LEFT, padx=2)

        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=8, pady=2)

        tk.Label(toolbar, text="Preset:", font=("Segoe UI", 9), bg="#E0E0E0").pack(side=tk.LEFT, padx=(4, 2))
        self.preset_var = tk.StringVar(value="Leer")
        preset_combo = ttk.Combobox(toolbar, textvariable=self.preset_var,
                                     values=list(PRESETS.keys()), state="readonly", width=20)
        preset_combo.pack(side=tk.LEFT, padx=2)
        tk.Button(toolbar, text="Anwenden", command=self._apply_preset, **btn_style).pack(side=tk.LEFT, padx=2)

        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=8, pady=2)

        compare_style = dict(btn_style)
        compare_style.update(bg="#4CAF50", fg="white", font=("Segoe UI", 9, "bold"))
        tk.Button(toolbar, text="Vergleichen (F5)", command=self._run_comparison, **compare_style).pack(side=tk.LEFT, padx=2)

        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=8, pady=2)

        # C) Projekt-Buttons
        tk.Button(toolbar, text="Projekt speichern", command=self._save_project, **btn_style).pack(side=tk.LEFT, padx=2)
        tk.Button(toolbar, text="Projekt laden", command=self._load_project, **btn_style).pack(side=tk.LEFT, padx=2)

    def _build_soll_panel(self):
        # A) Dummy-Rack-Liste oben im Soll-Panel
        list_label_frame = tk.Frame(self.soll_frame, bg="#F0F0F0")
        list_label_frame.pack(fill=tk.X, pady=(0, 3))
        tk.Label(list_label_frame, text="Gespeicherte Dummy-Racks:",
                 font=("Segoe UI", 9, "bold"), bg="#F0F0F0").pack(side=tk.LEFT)
        tk.Button(list_label_frame, text="Loeschen", command=self._delete_selected_rack,
                  font=("Segoe UI", 8), padx=4, fg="#E74C3C").pack(side=tk.RIGHT)

        rack_list_frame = tk.Frame(self.soll_frame, bg="#F0F0F0")
        rack_list_frame.pack(fill=tk.X, pady=(0, 5))

        self.rack_listbox = tk.Listbox(rack_list_frame, font=("Consolas", 9),
                                        height=5, selectmode=tk.SINGLE,
                                        activestyle="dotbox")
        scrollbar = ttk.Scrollbar(rack_list_frame, orient=tk.VERTICAL,
                                   command=self.rack_listbox.yview)
        self.rack_listbox.configure(yscrollcommand=scrollbar.set)
        self.rack_listbox.pack(side=tk.LEFT, fill=tk.X, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.rack_listbox.bind("<<ListboxSelect>>", self._on_rack_select)

        ttk.Separator(self.soll_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=3)

        # ID und Name
        info_frame = tk.Frame(self.soll_frame, bg="#F0F0F0")
        info_frame.pack(fill=tk.X, pady=(0, 3))

        tk.Label(info_frame, text="ID:", font=("Segoe UI", 9), bg="#F0F0F0").grid(row=0, column=0, sticky="w", padx=(0, 3))
        self.id_entry = tk.Entry(info_frame, textvariable=self.current_rack_id, font=("Segoe UI", 9), width=12)
        self.id_entry.grid(row=0, column=1, sticky="w", padx=(0, 10))

        tk.Label(info_frame, text="Name:", font=("Segoe UI", 9), bg="#F0F0F0").grid(row=0, column=2, sticky="w", padx=(0, 3))
        self.name_entry = tk.Entry(info_frame, textvariable=self.current_rack_name, font=("Segoe UI", 9), width=20)
        self.name_entry.grid(row=0, column=3, sticky="w")

        # Rack Canvas
        self.soll_canvas = RackCanvas(self.soll_frame, width=420, interactive=True,
                                       on_change=self._on_soll_change)
        self.soll_canvas.pack(pady=3)

        # Statistik + Buttons
        bottom_frame = tk.Frame(self.soll_frame, bg="#F0F0F0")
        bottom_frame.pack(fill=tk.X, pady=(3, 0))

        self.soll_stats = tk.Label(bottom_frame, text="Gut: 0 | Schlecht: 0 | Leer: 105",
                                    font=("Segoe UI", 9), bg="#F0F0F0", anchor="w")
        self.soll_stats.pack(side=tk.LEFT)

        tk.Button(bottom_frame, text="Soll -> Ist", command=self._copy_soll_to_ist,
                  font=("Segoe UI", 8), padx=5).pack(side=tk.RIGHT, padx=2)
        tk.Button(bottom_frame, text="Leeren", command=self._clear_soll,
                  font=("Segoe UI", 8), padx=5).pack(side=tk.RIGHT, padx=2)

    def _build_ist_panel(self):
        info_frame = tk.Frame(self.ist_frame, bg="#F0F0F0")
        info_frame.pack(fill=tk.X, pady=(0, 3))
        tk.Label(info_frame, text="Positionen anklicken um erkanntes Muster einzugeben",
                 font=("Segoe UI", 9, "italic"), bg="#F0F0F0", fg="#666666").pack(anchor="w")

        self.ist_canvas = RackCanvas(self.ist_frame, width=420, interactive=True,
                                      on_change=self._on_ist_change)
        self.ist_canvas.pack(pady=3)

        bottom_frame = tk.Frame(self.ist_frame, bg="#F0F0F0")
        bottom_frame.pack(fill=tk.X, pady=(3, 0))

        self.ist_stats = tk.Label(bottom_frame, text="Gut: 0 | Schlecht: 0 | Leer: 105",
                                   font=("Segoe UI", 9), bg="#F0F0F0", anchor="w")
        self.ist_stats.pack(side=tk.LEFT)

        tk.Button(bottom_frame, text="Leeren", command=lambda: (self.ist_canvas.clear_all(), self._on_ist_change()),
                  font=("Segoe UI", 8), padx=5).pack(side=tk.RIGHT, padx=2)

    def _build_vergleich_panel(self):
        self.vergleich_frame.configure(width=200)

        tk.Label(self.vergleich_frame, text="Ergebnis:", font=("Segoe UI", 10, "bold"),
                 bg="#F0F0F0").pack(anchor="w", pady=(10, 5))

        self.result_match = tk.Label(self.vergleich_frame, text="-/-",
                                      font=("Segoe UI", 18, "bold"), bg="#F0F0F0", fg="#333333")
        self.result_match.pack(anchor="center", pady=5)

        self.result_rate = tk.Label(self.vergleich_frame, text="- %",
                                     font=("Segoe UI", 14), bg="#F0F0F0", fg="#666666")
        self.result_rate.pack(anchor="center", pady=(0, 15))

        ttk.Separator(self.vergleich_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=5)

        stats_frame = tk.Frame(self.vergleich_frame, bg="#F0F0F0")
        stats_frame.pack(fill=tk.X, pady=5)

        for i, (text, attr, color) in enumerate([
            ("Falsch Positiv:", "fp_label", "#E67E22"),
            ("Falsch Negativ:", "fn_label", "#E74C3C"),
            ("Abweichungen:", "mismatch_label", "#333333"),
        ]):
            tk.Label(stats_frame, text=text, font=("Segoe UI", 9), bg="#F0F0F0",
                     anchor="w").grid(row=i, column=0, sticky="w", pady=2)
            lbl = tk.Label(stats_frame, text="-", font=("Segoe UI", 9, "bold"),
                           bg="#F0F0F0", fg=color, anchor="e")
            lbl.grid(row=i, column=1, sticky="e", padx=(10, 0), pady=2)
            setattr(self, attr, lbl)

        ttk.Separator(self.vergleich_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)

        tk.Label(self.vergleich_frame, text="Abweichungsliste:",
                 font=("Segoe UI", 9, "bold"), bg="#F0F0F0").pack(anchor="w", pady=(0, 3))

        list_frame = tk.Frame(self.vergleich_frame, bg="#F0F0F0")
        list_frame.pack(fill=tk.BOTH, expand=True)

        self.detail_list = tk.Listbox(list_frame, font=("Consolas", 8), height=10, width=28)
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.detail_list.yview)
        self.detail_list.configure(yscrollcommand=scrollbar.set)
        self.detail_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        ttk.Separator(self.vergleich_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=10)

        tk.Label(self.vergleich_frame, text="Export:", font=("Segoe UI", 9, "bold"),
                 bg="#F0F0F0").pack(anchor="w", pady=(0, 5))

        export_frame = tk.Frame(self.vergleich_frame, bg="#F0F0F0")
        export_frame.pack(fill=tk.X)

        tk.Button(export_frame, text="Als Bild", command=self._export_image,
                  font=("Segoe UI", 8), padx=8).pack(side=tk.LEFT, padx=2)
        tk.Button(export_frame, text="Als PDF", command=self._export_pdf,
                  font=("Segoe UI", 8), padx=8).pack(side=tk.LEFT, padx=2)

    def _build_statusbar(self):
        self.statusbar = tk.Label(self.root, text="", font=("Segoe UI", 8),
                                   bg="#D0D0D0", anchor="w", padx=10, pady=2)
        self.statusbar.pack(fill=tk.X, side=tk.BOTTOM)

    def _update_statusbar(self, message: str):
        rack_info = f" | Rack: {self.current_rack_id.get()}" if self.current_rack_id.get() else ""
        proj_info = f" | Projekt: {os.path.basename(self.current_project)}" if self.current_project else ""
        self.statusbar.config(text=f"{message}{rack_info}{proj_info} | {NUM_POSITIONS} Positionen")

    # ======================= A) Rack-Liste =======================

    def _refresh_rack_list(self):
        """Aktualisiert die Listbox mit gespeicherten Racks."""
        self.rack_listbox.delete(0, tk.END)
        for r in self.manager.list_racks():
            counts = r.count_by_state()
            info = f"G:{counts[PositionState.GOOD]} S:{counts[PositionState.BAD]}"
            self.rack_listbox.insert(tk.END, f"{r.rack_id} | {r.name} ({info})")

    def _on_rack_select(self, event):
        """Sofortiges Laden bei Klick auf Listbox-Eintrag."""
        sel = self.rack_listbox.curselection()
        if not sel:
            return
        display = self.rack_listbox.get(sel[0])
        rack_id = display.split(" | ")[0].strip()
        pattern = self.manager.get_rack(rack_id)
        if pattern:
            self.current_rack_id.set(pattern.rack_id)
            self.current_rack_name.set(pattern.name)
            self.soll_canvas.set_pattern(pattern.positions)
            self._update_soll_stats()
            self._clear_comparison()
            self._update_statusbar(f"Dummy {rack_id} geladen")

    def _delete_selected_rack(self):
        sel = self.rack_listbox.curselection()
        if not sel:
            return
        display = self.rack_listbox.get(sel[0])
        rack_id = display.split(" | ")[0].strip()
        if messagebox.askyesno("Loeschen", f"Dummy-Rack {rack_id} wirklich loeschen?"):
            self.manager.remove_rack(rack_id)
            self._refresh_rack_list()
            self._update_statusbar(f"Dummy {rack_id} geloescht")

    # ======================= Statistik-Updates =======================

    def _update_soll_stats(self):
        states = self.soll_canvas.get_pattern()
        counts = {s: 0 for s in PositionState}
        for s in states:
            counts[s] += 1
        self.soll_stats.config(
            text=f"Gut: {counts[PositionState.GOOD]} | Schlecht: {counts[PositionState.BAD]} | Leer: {counts[PositionState.EMPTY]}"
        )

    def _update_ist_stats(self):
        states = self.ist_canvas.get_pattern()
        counts = {s: 0 for s in PositionState}
        for s in states:
            counts[s] += 1
        self.ist_stats.config(
            text=f"Gut: {counts[PositionState.GOOD]} | Schlecht: {counts[PositionState.BAD]} | Leer: {counts[PositionState.EMPTY]}"
        )

    def _on_soll_change(self):
        self._update_soll_stats()
        self._clear_comparison()

    def _on_ist_change(self):
        self._update_ist_stats()
        self._clear_comparison()

    # ======================= Dummy-Rack-Aktionen =======================

    def _new_dummy(self):
        new_id = self.manager.next_id()
        self.current_rack_id.set(new_id)
        self.current_rack_name.set("")
        self.soll_canvas.clear_all()
        self._update_soll_stats()
        self._clear_comparison()
        self._update_statusbar(f"Neuer Dummy {new_id} erstellt")

    def _save_dummy(self):
        rack_id = self.current_rack_id.get().strip()
        name = self.current_rack_name.get().strip()
        if not rack_id:
            messagebox.showwarning("Warnung", "Bitte zuerst einen neuen Dummy erstellen.")
            return
        if not name:
            messagebox.showwarning("Warnung", "Bitte einen Namen eingeben.")
            return

        pattern = RackPattern(
            rack_id=rack_id,
            name=name,
            positions=self.soll_canvas.get_pattern(),
        )
        self.manager.add_rack(pattern)
        self._refresh_rack_list()
        self._update_statusbar(f"Dummy {rack_id} gespeichert")

    def _apply_preset(self):
        preset_name = self.preset_var.get()
        method_name = PRESETS.get(preset_name)
        if not method_name:
            return
        positions = getattr(RackManager, method_name)()
        self.soll_canvas.set_pattern(positions)
        self._update_soll_stats()
        self._clear_comparison()
        self._update_statusbar(f"Preset '{preset_name}' angewendet")

    def _clear_soll(self):
        self.soll_canvas.clear_all()
        self._update_soll_stats()
        self._clear_comparison()

    def _copy_soll_to_ist(self):
        positions = self.soll_canvas.get_pattern()
        self.ist_canvas.set_pattern(positions)
        self._update_ist_stats()
        self._clear_comparison()
        self._update_statusbar("Soll-Muster nach Ist kopiert")

    # ======================= Vergleich =======================

    def _run_comparison(self):
        soll_positions = self.soll_canvas.get_pattern()
        ist_positions = self.ist_canvas.get_pattern()

        if all(s == PositionState.EMPTY for s in soll_positions) and \
           all(s == PositionState.EMPTY for s in ist_positions):
            messagebox.showinfo("Info", "Beide Muster sind leer.")
            return

        expected = RackPattern(rack_id="soll", name="Soll", positions=soll_positions)
        recognized = RackPattern(rack_id="ist", name="Ist", positions=ist_positions)
        result = compare(expected, recognized)
        self.comparison_result = result

        self.result_match.config(text=f"{result.match_count}/{NUM_POSITIONS}")
        self.result_rate.config(text=f"{result.match_rate:.1f} %")

        if result.match_rate >= 100:
            self.result_rate.config(fg="#2ECC71")
        elif result.match_rate >= 90:
            self.result_rate.config(fg="#F39C12")
        else:
            self.result_rate.config(fg="#E74C3C")

        self.fp_label.config(text=str(len(result.false_positives)))
        self.fn_label.config(text=str(len(result.false_negatives)))
        self.mismatch_label.config(text=str(result.mismatch_count))

        self.detail_list.delete(0, tk.END)
        state_names = {"leer": "Leer", "gut": "Gut", "schlecht": "Schl."}
        for pos_num, exp, rec in result.details:
            self.detail_list.insert(
                tk.END,
                f"Pos {pos_num:3d}: {state_names[exp.value]:>5s} -> {state_names[rec.value]:>5s}"
            )

        self.soll_canvas.set_highlights(result.mismatches)
        self.ist_canvas.set_highlights(result.mismatches)
        self._update_statusbar(f"Vergleich: {result.match_rate:.1f}% Uebereinstimmung")

    def _clear_comparison(self):
        self.comparison_result = None
        self.result_match.config(text="-/-")
        self.result_rate.config(text="- %", fg="#666666")
        self.fp_label.config(text="-")
        self.fn_label.config(text="-")
        self.mismatch_label.config(text="-")
        self.detail_list.delete(0, tk.END)
        self.soll_canvas.clear_highlights()
        self.ist_canvas.clear_highlights()

    # ======================= B) Export (ohne Datei-Sperre) =======================

    def _capture_canvas(self, canvas):
        """Erfasst ein Canvas als PIL Image via Screenshot."""
        from PIL import ImageGrab
        canvas.update_idletasks()
        x = canvas.winfo_rootx()
        y = canvas.winfo_rooty()
        w = canvas.winfo_width()
        h = canvas.winfo_height()
        return ImageGrab.grab(bbox=(x, y, x + w, y + h))

    def _export_image(self):
        from PIL import Image, ImageDraw, ImageFont

        filepath = filedialog.asksaveasfilename(
            title="Vergleichsbild speichern",
            defaultextension=".png",
            filetypes=[("PNG Bilder", "*.png"), ("Alle Dateien", "*.*")],
            initialfile=f"Vergleich_{self.current_rack_id.get()}.png"
        )
        if not filepath:
            return

        try:
            soll_img = self._capture_canvas(self.soll_canvas)
            ist_img = self._capture_canvas(self.ist_canvas)

            padding = 20
            middle_width = 250
            total_width = soll_img.width + ist_img.width + middle_width + 4 * padding
            header_height = 60
            total_height = max(soll_img.height, ist_img.height) + header_height + 2 * padding

            combined = Image.new("RGB", (total_width, total_height), "white")
            draw = ImageDraw.Draw(combined)

            try:
                title_font = ImageFont.truetype("segoeui.ttf", 18)
                label_font = ImageFont.truetype("segoeui.ttf", 12)
                stat_font = ImageFont.truetype("segoeuib.ttf", 14)
            except (OSError, IOError):
                title_font = ImageFont.load_default()
                label_font = title_font
                stat_font = title_font

            draw.text((padding, padding), "Rack-Position Vergleichsergebnis",
                      fill="#333333", font=title_font)
            draw.text((padding, padding + 25),
                      f"Rack-ID: {self.current_rack_id.get()} | "
                      f"Datum: {datetime.now().strftime('%d.%m.%Y %H:%M')}",
                      fill="#666666", font=label_font)

            soll_x = padding
            soll_y = header_height + padding
            draw.text((soll_x, soll_y - 18), "SOLL (Dummy Rack)", fill="#333333", font=label_font)
            combined.paste(soll_img, (soll_x, soll_y))

            mid_x = soll_x + soll_img.width + padding
            mid_y = soll_y + 20
            draw.text((mid_x, mid_y), "VERGLEICH", fill="#333333", font=stat_font)

            if self.comparison_result:
                r = self.comparison_result
                lines = [
                    f"Treffer: {r.match_count}/{NUM_POSITIONS}",
                    f"Quote: {r.match_rate:.1f}%",
                    "",
                    f"Falsch Positiv: {len(r.false_positives)}",
                    f"Falsch Negativ: {len(r.false_negatives)}",
                    f"Abweichungen: {r.mismatch_count}",
                ]
                y_off = mid_y + 25
                for line in lines:
                    draw.text((mid_x, y_off), line, fill="#333333", font=label_font)
                    y_off += 18

            ist_x = mid_x + middle_width + padding
            draw.text((ist_x, soll_y - 18), "IST (Erkanntes Muster)", fill="#333333", font=label_font)
            combined.paste(ist_img, (ist_x, soll_y))

            combined.save(filepath, "PNG", dpi=(150, 150))
            self._update_statusbar(f"Bild exportiert: {os.path.basename(filepath)}")
            messagebox.showinfo("Export", f"Bild gespeichert:\n{filepath}")
        except Exception as e:
            messagebox.showerror("Export-Fehler", str(e))

    def _export_pdf(self):
        try:
            from rack_export import export_comparison_pdf
        except ImportError as e:
            messagebox.showerror("Fehler",
                f"Export-Modul nicht geladen:\n{e}\n\npip install reportlab Pillow")
            return

        filepath = filedialog.asksaveasfilename(
            title="PDF-Report speichern",
            defaultextension=".pdf",
            filetypes=[("PDF Dateien", "*.pdf"), ("Alle Dateien", "*.*")],
            initialfile=f"Report_{self.current_rack_id.get()}.pdf"
        )
        if not filepath:
            return

        try:
            export_comparison_pdf(
                self.soll_canvas, self.ist_canvas,
                self.comparison_result,
                self.current_rack_id.get(),
                self.current_rack_name.get(),
                filepath
            )
            self._update_statusbar(f"PDF exportiert: {os.path.basename(filepath)}")
            messagebox.showinfo("Export", f"PDF gespeichert:\n{filepath}")
        except Exception as e:
            messagebox.showerror("Export-Fehler", str(e))

    # ======================= C) Projekt-Persistenz =======================

    def _get_project_state(self) -> dict:
        """Sammelt den gesamten aktuellen App-Zustand als Dict."""
        return {
            "version": 2,
            "saved": datetime.now().isoformat(timespec="seconds"),
            "rack_id": self.current_rack_id.get(),
            "rack_name": self.current_rack_name.get(),
            "soll_positions": [s.value for s in self.soll_canvas.get_pattern()],
            "ist_positions": [s.value for s in self.ist_canvas.get_pattern()],
        }

    def _restore_project_state(self, state: dict):
        """Stellt den App-Zustand aus einem Dict wieder her."""
        state_map = {s.value: s for s in PositionState}

        self.current_rack_id.set(state.get("rack_id", ""))
        self.current_rack_name.set(state.get("rack_name", ""))

        soll = [state_map[v] for v in state["soll_positions"]]
        ist = [state_map[v] for v in state["ist_positions"]]

        self.soll_canvas.set_pattern(soll)
        self.ist_canvas.set_pattern(ist)

        self._update_soll_stats()
        self._update_ist_stats()
        self._clear_comparison()

    def _save_project(self):
        os.makedirs(PROJECTS_DIR, exist_ok=True)
        default_name = self.current_rack_id.get() or "projekt"
        filepath = filedialog.asksaveasfilename(
            title="Projekt speichern",
            defaultextension=".json",
            filetypes=[("Projekt-Dateien", "*.json"), ("Alle Dateien", "*.*")],
            initialdir=PROJECTS_DIR,
            initialfile=f"{default_name}.json"
        )
        if not filepath:
            return

        try:
            state = self._get_project_state()
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(state, f, indent=2, ensure_ascii=False)
            self.current_project = filepath
            self._update_statusbar(f"Projekt gespeichert: {os.path.basename(filepath)}")
        except Exception as e:
            messagebox.showerror("Fehler", f"Projekt konnte nicht gespeichert werden:\n{e}")

    def _load_project(self):
        os.makedirs(PROJECTS_DIR, exist_ok=True)
        filepath = filedialog.askopenfilename(
            title="Projekt laden",
            defaultextension=".json",
            filetypes=[("Projekt-Dateien", "*.json"), ("Alle Dateien", "*.*")],
            initialdir=PROJECTS_DIR,
        )
        if not filepath:
            return

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                state = json.load(f)
            self._restore_project_state(state)
            self.current_project = filepath
            self._update_statusbar(f"Projekt geladen: {os.path.basename(filepath)}")
        except Exception as e:
            messagebox.showerror("Fehler", f"Projekt konnte nicht geladen werden:\n{e}")


def main():
    root = tk.Tk()
    root.state("zoomed")
    app = RackPositionApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
