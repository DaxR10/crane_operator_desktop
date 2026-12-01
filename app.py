"""Tkinter desktop version of the Crane Operator training game."""

from __future__ import annotations

import sys
import json
import csv
import tkinter as tk
from tkinter import filedialog, messagebox, ttk


CHART = ((50, 20_000), (75, 13_000), (100, 9_000), (125, 7_000), (150, 5_500))
JOBS = (4_000, 6_000, 8_000, 10_000, 12_000, 15_000)
STARTING_LOAD = 8_000
STARTING_TIME = 90
TARGET_HEIGHT = 30


def capacity_for_radius(radius_ft: int) -> tuple[int, int]:
    """Return the conservative chart row and capacity for a radius in feet."""
    radius_ft = max(50, min(150, int(radius_ft)))
    for chart_radius, capacity_lb in CHART:
        if radius_ft <= chart_radius:
            return chart_radius, capacity_lb
    return CHART[-1]


def assess_load(radius_ft: int, load_lb: int) -> dict[str, int | float | bool]:
    chart_radius, capacity_lb = capacity_for_radius(radius_ft)
    utilization = load_lb / capacity_lb * 100
    return {
        "chart_radius": chart_radius,
        "capacity_lb": capacity_lb,
        "utilization_pct": utilization,
        "warning": utilization >= 90,
        "tipped": utilization > 100,
    }


def validate_cases() -> list[dict[str, object]]:
    """Run the hand-worked chart thresholds using the same game calculations."""
    cases = []
    for radius, expected_row, expected_capacity, threshold in (
        (74, 75, 13_000, 11_700),
        (76, 100, 9_000, 8_100),
        (101, 125, 7_000, 6_300),
    ):
        row, capacity = capacity_for_radius(radius)
        warn_result = assess_load(radius, threshold)
        tip_result = assess_load(radius, capacity + 10)
        cases.append({
            "radius": radius,
            "expected_row": expected_row,
            "actual_row": row,
            "expected_capacity": expected_capacity,
            "actual_capacity": capacity,
            "threshold": threshold,
            "warning": bool(warn_result["warning"]),
            "warning_tipped": bool(warn_result["tipped"]),
            "tip_load": capacity + 10,
            "tip": bool(tip_result["tipped"]),
        })
    return cases


class CraneOperatorApp:
    BG = "#e9f0ed"
    CARD = "#ffffff"
    INK = "#20332d"
    MUTED = "#61736c"
    GREEN = "#287a58"
    AMBER = "#bd7900"
    RED = "#ad3a30"

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Crane Operator — Desktop Training Game")
        self.root.geometry("1240x850")
        self.root.minsize(1080, 760)
        self.root.configure(bg=self.BG)

        self.radius = 50
        self.height = 0
        self.load_lb = STARTING_LOAD
        self.carried = False
        self.job_index = 0
        self.score = 0
        self.seconds_left = STARTING_TIME
        self.game_over = False
        self.tipped = False
        self.max_utilization = 0.0
        self.completed: list[int] = []
        self.history: list[dict[str, object]] = []
        self.status_text = "Lower hook at the staging pad, then pick up the load."
        self.status_kind = "safe"

        self.radius_var = tk.StringVar(value=str(self.radius))
        self.load_var = tk.StringVar(value=str(self.load_lb))
        self.metric_vars = {name: tk.StringVar() for name in (
            "Load", "Radius", "Capacity", "Utilization", "Remaining", "Hook", "Time", "Score"
        )}

        self._build_menu()
        self._build_ui()
        self._draw_scene()
        self._update_view()
        self.root.bind_all("<Left>", lambda _event: self.move_radius(-5))
        self.root.bind_all("<Right>", lambda _event: self.move_radius(5))
        self.root.bind_all("<Up>", lambda _event: self.move_height(5))
        self.root.bind_all("<Down>", lambda _event: self.move_height(-5))
        self.root.bind_all("<space>", lambda _event: self.act())
        self.root.after(1000, self._tick)

    def _build_menu(self) -> None:
        menu_bar = tk.Menu(self.root)
        file_menu = tk.Menu(menu_bar, tearoff=False)
        file_menu.add_command(label="Save Game…", accelerator="Ctrl+S", command=self.save_game)
        file_menu.add_command(label="Open Game…", accelerator="Ctrl+O", command=self.open_game)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.destroy)
        menu_bar.add_cascade(label="File", menu=file_menu)
        self.root.configure(menu=menu_bar)
        self.root.bind_all("<Control-s>", lambda _event: self.save_game())
        self.root.bind_all("<Control-o>", lambda _event: self.open_game())
        self.root.bind_all("<Command-s>", lambda _event: self.save_game())
        self.root.bind_all("<Command-o>", lambda _event: self.open_game())

    def _build_ui(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background=self.BG)
        style.configure("Card.TFrame", background=self.CARD)
        style.configure("TLabel", background=self.BG, foreground=self.INK, font=("Arial", 10))
        style.configure("Card.TLabel", background=self.CARD, foreground=self.INK, font=("Arial", 10))
        style.configure("Title.TLabel", background=self.BG, foreground=self.INK, font=("Arial", 21, "bold"))
        style.configure("Section.TLabel", background=self.CARD, foreground=self.INK, font=("Arial", 12, "bold"))
        style.configure("Metric.TLabel", background=self.CARD, foreground=self.INK, font=("Arial", 11, "bold"))
        style.configure("Muted.TLabel", background=self.CARD, foreground=self.MUTED, font=("Arial", 9))
        style.configure("TButton", padding=(9, 6), font=("Arial", 10))
        style.configure("Accent.TButton", background=self.GREEN, foreground="white", padding=(10, 7), font=("Arial", 10, "bold"))
        style.map("Accent.TButton", background=[("active", "#1d6246")])
        style.configure("Treeview", rowheight=24, font=("Arial", 9))
        style.configure("Treeview.Heading", font=("Arial", 9, "bold"))

        header = ttk.Frame(self.root, padding=(18, 14, 18, 8))
        header.pack(fill="x")
        ttk.Label(header, text="Crane Operator", style="Title.TLabel").pack(side="left")
        ttk.Label(header, text="Training game · sample chart only", foreground=self.MUTED).pack(side="right", anchor="s", pady=6)

        body = ttk.Frame(self.root, padding=(18, 4, 18, 12))
        body.pack(fill="both", expand=True)
        left = ttk.Frame(body)
        left.pack(side="left", fill="both", expand=True, padx=(0, 14))
        right = ttk.Frame(body, width=460)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)

        scene_card = ttk.Frame(left, style="Card.TFrame", padding=10)
        scene_card.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(scene_card, width=690, height=450, bg="#e5eee9", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        controls = ttk.Frame(left, style="Card.TFrame", padding=12)
        controls.pack(fill="x", pady=(12, 0))
        ttk.Label(controls, text="Controls", style="Section.TLabel").grid(row=0, column=0, sticky="w", columnspan=3, pady=(0, 7))
        ttk.Button(controls, text="◀ In 5 ft", command=lambda: self.move_radius(-5)).grid(row=1, column=0, padx=(0, 6), pady=3)
        ttk.Button(controls, text="Out 5 ft ▶", command=lambda: self.move_radius(5)).grid(row=1, column=1, padx=6, pady=3)
        ttk.Button(controls, text="▲ Raise 5 ft", command=lambda: self.move_height(5)).grid(row=1, column=2, padx=6, pady=3)
        ttk.Button(controls, text="▼ Lower 5 ft", command=lambda: self.move_height(-5)).grid(row=1, column=3, padx=6, pady=3)
        self.action_button = ttk.Button(controls, text="Pick up load", style="Accent.TButton", command=self.act)
        self.action_button.grid(row=1, column=4, padx=(12, 4), pady=3)
        ttk.Button(controls, text="New game", command=self.new_game).grid(row=1, column=5, padx=4, pady=3)
        ttk.Label(controls, text="Keys: ← / → radius · ↑ / ↓ hook height · Space pick up / set down", style="Muted.TLabel").grid(row=2, column=0, columnspan=6, sticky="w", pady=(7, 0))

        self._build_metrics(right)
        self._build_chart(right)
        self._build_jobs_and_history(right)

    def _card(self, parent: ttk.Frame, title: str, pad: int = 12) -> ttk.Frame:
        frame = ttk.Frame(parent, style="Card.TFrame", padding=pad)
        frame.pack(fill="x", pady=(0, 10))
        ttk.Label(frame, text=title, style="Section.TLabel").pack(anchor="w", pady=(0, 8))
        return frame

    def _build_metrics(self, parent: ttk.Frame) -> None:
        card = self._card(parent, "Lift status")
        metrics = ttk.Frame(card, style="Card.TFrame")
        metrics.pack(fill="x")
        for i, name in enumerate(self.metric_vars):
            r, c = divmod(i, 2)
            cell = ttk.Frame(metrics, style="Card.TFrame", padding=(4, 2))
            cell.grid(row=r, column=c, sticky="ew")
            ttk.Label(cell, text=name, style="Muted.TLabel").pack(anchor="w")
            ttk.Label(cell, textvariable=self.metric_vars[name], style="Metric.TLabel").pack(anchor="w", pady=(1, 4))
        metrics.columnconfigure(0, weight=1)
        metrics.columnconfigure(1, weight=1)
        self.status_label = ttk.Label(card, text=self.status_text, wraplength=400, style="Card.TLabel")
        self.status_label.pack(fill="x", pady=(4, 8))
        inputs = ttk.Frame(card, style="Card.TFrame")
        inputs.pack(fill="x")
        ttk.Label(inputs, text="Trolley radius (ft)", style="Card.TLabel").grid(row=0, column=0, sticky="w", pady=3)
        radius_entry = ttk.Spinbox(inputs, from_=50, to=150, increment=1, width=8, textvariable=self.radius_var, command=self._set_radius_from_field)
        radius_entry.grid(row=0, column=1, sticky="e", padx=(5, 0))
        radius_entry.bind("<Return>", self._set_radius_event)
        radius_entry.bind("<FocusOut>", self._set_radius_event)
        ttk.Label(inputs, text="Staged load (lb)", style="Card.TLabel").grid(row=1, column=0, sticky="w", pady=3)
        load_entry = ttk.Spinbox(inputs, from_=1000, to=25000, increment=10, width=8, textvariable=self.load_var, command=self._set_load_from_field)
        load_entry.grid(row=1, column=1, sticky="e", padx=(5, 0))
        load_entry.bind("<Return>", self._set_load_event)
        load_entry.bind("<FocusOut>", self._set_load_event)
        self.progress = ttk.Progressbar(card, maximum=130, mode="determinate")
        self.progress.pack(fill="x", pady=(8, 0))

    def _build_chart(self, parent: ttk.Frame) -> None:
        card = self._card(parent, "Example load chart")
        self.chart_tree = ttk.Treeview(card, columns=("radius", "capacity"), show="headings", height=5)
        self.chart_tree.heading("radius", text="Radius (ft)")
        self.chart_tree.heading("capacity", text="Capacity (lb)")
        self.chart_tree.column("radius", width=150, anchor="center")
        self.chart_tree.column("capacity", width=170, anchor="center")
        for row in CHART:
            self.chart_tree.insert("", "end", iid=str(row[0]), values=(f"{row[0]} ft", f"{row[1]:,} lb"))
        self.chart_tree.pack(fill="x")
        self.chart_tree.tag_configure("current", background="#d9eee3")
        ttk.Label(card, text="Between rows, the next larger radius sets capacity.", style="Muted.TLabel").pack(anchor="w", pady=(6, 0))

    def _build_jobs_and_history(self, parent: ttk.Frame) -> None:
        jobs = self._card(parent, "Completed jobs")
        self.jobs_label = ttk.Label(jobs, text="No loads delivered yet.", style="Card.TLabel", wraplength=410)
        self.jobs_label.pack(anchor="w")
        hist = self._card(parent, "Lift history")
        cols = ("load", "radius", "util", "error", "points")
        self.history_tree = ttk.Treeview(hist, columns=cols, show="headings", height=5)
        labels = ("Load (lb)", "Radius (ft)", "Max util. (%)", "Error (ft)", "Points")
        widths = (83, 75, 90, 75, 60)
        for col, label, width in zip(cols, labels, widths):
            self.history_tree.heading(col, text=label)
            self.history_tree.column(col, width=width, anchor="center")
        history_tools = ttk.Frame(hist, style="Card.TFrame")
        history_tools.pack(fill="x", pady=(0, 6))
        ttk.Button(history_tools, text="Export CSV…", command=self.export_history).pack(side="right")
        self.history_tree.pack(fill="x")
        self.history_placeholder = ttk.Label(hist, text="No lifts completed yet.", style="Muted.TLabel")
        self.history_placeholder.pack(anchor="w", pady=(4, 0))

    def _draw_scene(self) -> None:
        canvas = self.canvas
        canvas.delete("all")
        w = max(canvas.winfo_width(), 690)
        h = max(canvas.winfo_height(), 450)
        ground = h - 54
        mast_x = int(w * .24)
        mast_top = 78
        arm_end = int(w * .92)
        scale = (arm_end - mast_x) / 100
        canvas.create_rectangle(0, ground, w, h, fill="#c9d8ce", outline="")
        canvas.create_text(20, 22, anchor="nw", text="TOWER CRANE · SIDE VIEW", fill=self.MUTED, font=("Arial", 10, "bold"))
        # Building and target area.
        building_left = int(w * .65)
        canvas.create_rectangle(building_left, ground - 165, w - 24, ground, fill="#b8c8c1", outline="#82968e", width=2)
        for y in range(ground - 145, ground - 15, 35):
            canvas.create_line(building_left, y, w - 24, y, fill="#91a69d", width=1)
        for x in range(building_left + 25, w - 25, 44):
            canvas.create_rectangle(x, ground - 151, x + 18, ground - 131, fill="#e8efe9", outline="")
        self.target_radius = self._target_radius(self.load_lb)
        target_x = mast_x + int((self.target_radius - 50) * scale)
        target_y = ground - 30 * 2.2
        canvas.create_line(target_x, ground - 176, target_x, ground - 4, fill=self.AMBER, dash=(4, 3), width=2)
        canvas.create_text(target_x, ground - 187, text=f"TARGET · {self.target_radius} ft", fill=self.AMBER, font=("Arial", 9, "bold"))
        # Tower base, mast, jib, and counter-jib.
        canvas.create_rectangle(mast_x - 30, ground - 14, mast_x + 30, ground, fill="#64756f", outline="")
        canvas.create_rectangle(mast_x - 12, mast_top, mast_x + 12, ground - 12, fill="#d39a2c", outline="#a87512", width=2)
        for y in range(mast_top + 12, ground - 14, 25):
            canvas.create_line(mast_x - 12, y, mast_x + 12, y + 25, fill="#a87512", width=1)
            canvas.create_line(mast_x + 12, y, mast_x - 12, y + 25, fill="#a87512", width=1)
        canvas.create_line(mast_x, mast_top, arm_end, mast_top, fill="#d39a2c", width=10)
        canvas.create_line(mast_x, mast_top, int(w * .08), mast_top, fill="#d39a2c", width=10)
        canvas.create_line(mast_x, mast_top + 5, arm_end - 10, mast_top + 54, fill="#a87512", width=2)
        canvas.create_line(arm_end - 10, mast_top + 54, mast_x, mast_top + 5, fill="#a87512", width=2)
        canvas.create_line(mast_x, mast_top + 5, int(w * .08), mast_top + 35, fill="#a87512", width=2)
        canvas.create_line(int(w * .08), mast_top + 35, mast_x, mast_top + 5, fill="#a87512", width=2)
        canvas.create_text(mast_x, ground + 19, text="MAST", fill=self.INK, font=("Arial", 9, "bold"))
        # Staging pad.
        stage_x = mast_x
        canvas.create_rectangle(stage_x - 35, ground - 10, stage_x + 38, ground - 3, fill="#596c63", outline="")
        if not self.carried:
            canvas.create_rectangle(stage_x + 7, ground - 43, stage_x + 29, ground - 12, fill="#d97931", outline="#9a4e1f", width=2)
            canvas.create_text(stage_x + 18, ground - 50, text=f"{self.load_lb:,} lb", fill=self.INK, font=("Arial", 9, "bold"))
            canvas.create_text(stage_x, ground + 19, text="STAGING · 50 ft", fill=self.INK, font=("Arial", 8, "bold"))
        trolley_x = mast_x + int((self.radius - 50) * scale)
        trolley_y = mast_top
        canvas.create_rectangle(trolley_x - 15, trolley_y - 12, trolley_x + 15, trolley_y + 12, fill="#526a60", outline="#263c33", width=2)
        hook_y = ground - self.height * 2.2
        canvas.create_line(trolley_x, trolley_y + 10, trolley_x, hook_y - 8, fill="#3d4e47", width=3)
        canvas.create_arc(trolley_x - 9, hook_y - 8, trolley_x + 9, hook_y + 8, start=200, extent=260, style="arc", outline="#263c33", width=3)
        if self.carried:
            canvas.create_rectangle(trolley_x - 17, hook_y + 7, trolley_x + 17, hook_y + 34, fill="#d97931", outline="#9a4e1f", width=2)
            canvas.create_text(trolley_x, hook_y + 45, text=f"{self.load_lb:,} lb", fill=self.INK, font=("Arial", 9, "bold"))
        canvas.create_text(trolley_x, mast_top - 24, text=f"{self.radius} ft", fill=self.INK, font=("Arial", 9, "bold"))
        if self.tipped:
            canvas.create_text(w / 2, h / 2, text="CRANE TIPPED", fill=self.RED, font=("Arial", 26, "bold"))

    def _target_radius(self, load_lb: int) -> int:
        possible = [radius for radius, capacity in CHART if capacity >= load_lb]
        return max(possible) if possible else 50

    def _set_status(self, text: str, kind: str = "safe") -> None:
        self.status_text = text
        self.status_kind = kind
        colors = {"safe": self.GREEN, "warning": self.AMBER, "danger": self.RED}
        self.status_label.configure(foreground=colors.get(kind, self.INK))

    def _update_view(self) -> None:
        assessment = assess_load(self.radius, self.load_lb)
        capacity = int(assessment["capacity_lb"])
        utilization = float(assessment["utilization_pct"])
        self.metric_vars["Load"].set(f"{self.load_lb:,} lb")
        self.metric_vars["Radius"].set(f"{self.radius} ft")
        self.metric_vars["Capacity"].set(f"{capacity:,} lb")
        self.metric_vars["Utilization"].set(f"{utilization:.1f}%")
        self.metric_vars["Remaining"].set(f"{capacity - self.load_lb:,} lb")
        self.metric_vars["Hook"].set(f"{self.height} ft")
        self.metric_vars["Time"].set(f"{self.seconds_left} s")
        self.metric_vars["Score"].set(f"{self.score} points")
        self.radius_var.set(str(self.radius))
        self.progress["value"] = min(utilization, 130)
        self.progress.configure(value=min(utilization, 130))
        self.chart_tree.selection_set(str(assessment["chart_radius"]))
        if utilization >= 90 and not self.game_over:
            self._set_status(f"Warning: load is at {utilization:.1f}% of capacity.", "warning")
        elif not self.game_over and self.status_kind in ("warning", "danger"):
            self._set_status("Safe operating range. Continue the lift.", "safe")
        self.action_button.configure(text="Set down load" if self.carried else "Pick up load")
        if self.completed:
            self.jobs_label.configure(text="Delivered loads: " + " · ".join(f"{weight:,} lb" for weight in self.completed))
        if not self.history:
            self.history_placeholder.pack(anchor="w", pady=(4, 0))
        else:
            self.history_placeholder.pack_forget()
        self._draw_scene()

    def move_radius(self, change: int) -> None:
        if self.game_over:
            return
        self.radius = max(50, min(150, self.radius + change))
        self._check_tip()
        self._update_view()

    def move_height(self, change: int) -> None:
        if self.game_over:
            return
        self.height = max(0, min(100, self.height + change))
        self._update_view()

    def _set_radius_from_field(self) -> None:
        try:
            self.radius = max(50, min(150, int(float(self.radius_var.get()))))
        except ValueError:
            self.radius = 50
        self._check_tip()
        self._update_view()

    def _set_radius_event(self, _event: tk.Event) -> None:
        self._set_radius_from_field()

    def _set_load_from_field(self) -> None:
        try:
            self.load_lb = max(1_000, min(25_000, int(round(float(self.load_var.get()) / 10) * 10)))
        except ValueError:
            self.load_lb = STARTING_LOAD
        self.load_var.set(str(self.load_lb))
        if not self.carried:
            self.max_utilization = 0.0
        self._check_tip()
        self._update_view()

    def _set_load_event(self, _event: tk.Event) -> None:
        self._set_load_from_field()

    def _check_tip(self) -> None:
        if self.carried:
            assessment = assess_load(self.radius, self.load_lb)
            self.max_utilization = max(self.max_utilization, float(assessment["utilization_pct"]))
            if bool(assessment["tipped"]):
                self.tipped = True
                self.game_over = True
                self._set_status("Crane tipped: load exceeded 100% of chart capacity. Game over.", "danger")

    def act(self) -> None:
        if self.game_over:
            return
        if not self.carried:
            if self.radius != 50 or self.height != 0:
                self._set_status("Move to the staging pad at 50 ft radius and lower the hook to 0 ft.", "warning")
                return
            assessment = assess_load(self.radius, self.load_lb)
            if bool(assessment["tipped"]):
                self.carried = True
                self._check_tip()
                self._update_view()
                return
            self.carried = True
            self.max_utilization = float(assessment["utilization_pct"])
            self._set_status("Load attached. Move to its target radius and raise hook to 30 ft.", "safe")
        else:
            target = self._target_radius(self.load_lb)
            error = abs(self.radius - target)
            if error > 5 or self.height != TARGET_HEIGHT:
                self._set_status(f"To deliver: reach {target} ft radius (within 5 ft) and {TARGET_HEIGHT} ft hook height.", "warning")
                return
            bonus = max(0, 50 - 10 * error)
            points = 100 + bonus
            self.score += points
            self.history.append({
                "load_lb": self.load_lb,
                "radius_ft": self.radius,
                "max_utilization_pct": self.max_utilization,
                "placement_error_ft": error,
                "points": points,
            })
            self.history_tree.insert("", "end", values=(
                f"{self.load_lb:,}", str(self.radius), f"{self.max_utilization:.1f}", str(error), str(points)
            ))
            self.completed.append(self.load_lb)
            self.carried = False
            self.job_index += 1
            self.height = 0
            self.radius = 50
            self.max_utilization = 0.0
            if self.job_index >= len(JOBS):
                self.game_over = True
                self._set_status("All scheduled loads delivered. Great work!", "safe")
            else:
                self.load_lb = JOBS[self.job_index]
                self.load_var.set(str(self.load_lb))
                self._set_status(f"Delivered for {points} points. Next load is staged.", "safe")
        self._update_view()

    def new_game(self) -> None:
        self.radius, self.height, self.load_lb = 50, 0, STARTING_LOAD
        self.carried = False
        self.job_index = 0
        self.score = 0
        self.seconds_left = STARTING_TIME
        self.game_over = False
        self.tipped = False
        self.max_utilization = 0.0
        self.completed.clear()
        self.history.clear()
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)
        self.load_var.set(str(STARTING_LOAD))
        self._set_status("Lower hook at the staging pad, then pick up the load.", "safe")
        self._update_view()

    def save_game(self) -> None:
        path = filedialog.asksaveasfilename(
            title="Save Crane Operator Game",
            defaultextension=".json",
            filetypes=(("Crane game file", "*.json"), ("All files", "*.*")),
        )
        if not path:
            return
        game = {
            "format_version": 1,
            "radius_ft": self.radius,
            "hook_height_ft": self.height,
            "load_lb": self.load_lb,
            "carried": self.carried,
            "job_index": self.job_index,
            "score_points": self.score,
            "seconds_left": self.seconds_left,
            "game_over": self.game_over,
            "tipped": self.tipped,
            "max_utilization_pct": self.max_utilization,
            "completed_loads_lb": self.completed,
            "lift_history": self.history,
        }
        try:
            with open(path, "w", encoding="utf-8") as output:
                json.dump(game, output, indent=2)
                output.write("\n")
        except OSError as exc:
            messagebox.showerror("Save failed", f"Could not save the game file.\n\n{exc}")
            return
        self._set_status(f"Game saved to {path}.", "safe")
        self._update_view()

    def open_game(self) -> None:
        path = filedialog.askopenfilename(
            title="Open Crane Operator Game",
            filetypes=(("Crane game file", "*.json"), ("All files", "*.*")),
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as source:
                game = json.load(source)
            if not isinstance(game, dict):
                raise ValueError("The selected file must contain a saved game object.")
            if game.get("format_version") != 1:
                raise ValueError("This file has an unsupported game format.")
            radius = int(game["radius_ft"])
            hook_height = int(game["hook_height_ft"])
            load = int(game["load_lb"])
            job_index = int(game["job_index"])
            score = int(game["score_points"])
            seconds_left = int(game["seconds_left"])
            completed = game["completed_loads_lb"]
            history = game["lift_history"]
            if not 50 <= radius <= 150 or not 0 <= hook_height <= 100:
                raise ValueError("The saved radius or hook height is outside the allowed range.")
            if not 1_000 <= load <= 25_000 or not 0 <= job_index <= len(JOBS):
                raise ValueError("The saved load or job number is invalid.")
            if not 0 <= seconds_left <= STARTING_TIME or not isinstance(completed, list) or not isinstance(history, list):
                raise ValueError("The saved timer or lift history is invalid.")
            required_history_fields = {
                "load_lb", "radius_ft", "max_utilization_pct", "placement_error_ft", "points"
            }
            if len(completed) != len(history) or any(
                not isinstance(row, dict) or not required_history_fields.issubset(row)
                for row in history
            ):
                raise ValueError("The saved completed jobs do not match the lift history.")
        except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            messagebox.showerror("Open failed", f"Could not open this game file.\n\n{exc}")
            return
        self.radius = radius
        self.height = hook_height
        self.load_lb = load
        self.load_var.set(str(load))
        self.carried = bool(game.get("carried", False))
        self.job_index = job_index
        self.score = score
        self.seconds_left = seconds_left
        self.game_over = bool(game.get("game_over", False))
        self.tipped = bool(game.get("tipped", False))
        self.max_utilization = float(game.get("max_utilization_pct", 0.0))
        self.completed = [int(value) for value in completed]
        self.history = history
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)
        for row in self.history:
            self.history_tree.insert("", "end", values=(
                f"{int(row['load_lb']):,}",
                str(row["radius_ft"]),
                f"{float(row['max_utilization_pct']):.1f}",
                str(row["placement_error_ft"]),
                str(row["points"]),
            ))
        self._set_status(f"Game opened from {path}.", "safe")
        self._update_view()

    def export_history(self) -> None:
        if not self.history:
            messagebox.showinfo("No lift history", "Complete a lift before exporting history.")
            return
        path = filedialog.asksaveasfilename(
            title="Export Lift History",
            defaultextension=".csv",
            filetypes=(("CSV spreadsheet", "*.csv"), ("All files", "*.*")),
        )
        if not path:
            return
        columns = (
            ("load_lb", "Load (lb)"),
            ("radius_ft", "Delivery radius (ft)"),
            ("max_utilization_pct", "Maximum utilization (%)"),
            ("placement_error_ft", "Placement error (ft)"),
            ("points", "Points earned"),
        )
        try:
            with open(path, "w", newline="", encoding="utf-8") as output:
                writer = csv.DictWriter(output, fieldnames=[key for key, _label in columns])
                writer.writerow({key: label for key, label in columns})
                writer.writerows(self.history)
        except OSError as exc:
            messagebox.showerror("Export failed", f"Could not export the lift history.\n\n{exc}")
            return
        self._set_status(f"Lift history exported to {path}.", "safe")
        self._update_view()

    def _tick(self) -> None:
        if not self.game_over:
            self.seconds_left = max(0, self.seconds_left - 1)
            if self.seconds_left == 0:
                self.game_over = True
                self._set_status("Time is up. Game over.", "danger")
            self._update_view()
        self.root.after(1000, self._tick)


def main() -> None:
    if "--validate" in sys.argv:
        all_passed = True
        for case in validate_cases():
            passed = (
                case["actual_row"] == case["expected_row"]
                and case["actual_capacity"] == case["expected_capacity"]
                and case["warning"] is True
                and case["warning_tipped"] is False
                and case["tip"] is True
            )
            all_passed &= passed
            print(
                f"radius={case['radius']} ft | chart row={case['actual_row']} ft "
                f"| capacity={case['actual_capacity']:,} lb | warning at "
                f"{case['threshold']:,} lb={case['warning']} | tip at "
                f"{case['tip_load']:,} lb={case['tip']} | {'PASS' if passed else 'FAIL'}"
            )
        print("Property check: capacity at 76 ft <= capacity at 74 ft: " + str(
            capacity_for_radius(76)[1] <= capacity_for_radius(74)[1]
        ))
        if not all_passed:
            raise SystemExit(1)
        return
    root = tk.Tk()
    CraneOperatorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
