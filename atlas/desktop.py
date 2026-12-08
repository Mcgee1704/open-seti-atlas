"""Native Tk dashboard for the same queue and worker used by the CLI."""

import os
from pathlib import Path
import queue
import signal
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk

import numpy as np

from . import RELEASE_NAME, __version__, pipeline
from .review import LABELS

BG = "#0A101C"
PANEL = "#111B2B"
SIDEBAR = "#0D1625"
BORDER = "#26374C"
TEXT = "#EEF5FC"
MUTED = "#9BAEC5"
ACCENT = "#6CE4D1"
GOLD = "#F5BE75"
PALETTE = ("#0C1124", "#13265B", "#244DA0", "#238BB2", "#2AB9B4", "#8EDFBD", "#F8E3A0")


class Dashboard:
    def __init__(self, root, directory, custom_queue, model=None):
        self.root = root
        self.directory = directory.resolve()
        self.model = model.resolve() if model else None
        self.queue = custom_queue.resolve() if custom_queue else pipeline.demo_queue(self.directory, self.model)
        self.custom = custom_queue is not None
        self.process = None
        self.paused = False
        self.failed = False
        self.fullscreen = False
        self.messages = queue.SimpleQueue()
        self.completed = {}
        self.review_rows = {}
        self.review_report = {}
        self.ids = []
        self.selected = None
        self.snapshot = None
        self.images = {}
        root.title(f"Open SETI Atlas · {RELEASE_NAME}")
        root.geometry("1220x780")
        root.minsize(940, 690)
        root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.bind("<F11>", lambda _: self.toggle_fullscreen())
        root.bind("<Escape>", lambda _: self.set_fullscreen(False))
        self.styles()
        self.layout()
        self.refresh()

    def styles(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("Atlas.Treeview", background=PANEL, fieldbackground=PANEL,
                        foreground=TEXT, rowheight=27, borderwidth=0, font=("DejaVu Sans", 10))
        style.configure("Atlas.Treeview.Heading", background=SIDEBAR, foreground=MUTED,
                        borderwidth=0, font=("DejaVu Sans", 9, "bold"), padding=(6, 6))
        style.map("Atlas.Treeview", background=[("selected", "#233D55")])
        style.configure("Atlas.Vertical.TScrollbar", background=BORDER, troughcolor=SIDEBAR,
                        bordercolor=PANEL, arrowcolor=MUTED, lightcolor=BORDER, darkcolor=BORDER)
        style.configure("Atlas.Horizontal.TProgressbar", troughcolor=BORDER,
                        background=ACCENT, bordercolor=BORDER, lightcolor=ACCENT, darkcolor=ACCENT,
                        thickness=5)

    def label(self, parent, text="", *, size=10, color=TEXT, bg=BG, bold=False, **kwargs):
        font = ("DejaVu Sans", size, "bold" if bold else "normal")
        return tk.Label(parent, text=text, font=font, fg=color, bg=bg, borderwidth=0, **kwargs)

    def button(self, parent, label, action, primary=False):
        bg, fg = (ACCENT, BG) if primary else (PANEL, TEXT)
        return tk.Button(parent, text=label, command=action, bg=bg, fg=fg,
                         activebackground="#76C9C4" if primary else BORDER,
                         activeforeground=fg, disabledforeground="#71849C",
                         font=("DejaVu Sans", 10, "bold"), padx=15, pady=9, bd=0,
                         highlightbackground=BORDER, highlightcolor=ACCENT, highlightthickness=1,
                         cursor="hand2")

    def layout(self):
        outer = tk.Frame(self.root, bg=BG)
        outer.pack(fill="both", expand=True)
        sidebar = tk.Frame(outer, bg=SIDEBAR, width=228, padx=19, pady=20)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        icon_path = Path(__file__).resolve().parents[1] / "brand" / "open-seti-atlas-icon.png"
        if icon_path.is_file():
            self.brand_icon = tk.PhotoImage(file=icon_path)
            self.root.iconphoto(True, self.brand_icon)
            self.brand_thumb = self.brand_icon.subsample(8, 8)
            tk.Label(sidebar, image=self.brand_thumb, bg=SIDEBAR, bd=0).pack(anchor="w", pady=(0, 5))
        self.label(sidebar, "Open SETI Atlas", bg=SIDEBAR, bold=True, size=16).pack(anchor="w")
        self.label(sidebar, f"{RELEASE_NAME}  /  {__version__}", bg=SIDEBAR, color=MUTED).pack(anchor="w", pady=(1, 24))
        self.state = self.label(sidebar, "●  Local worker", color=ACCENT, bg=SIDEBAR, bold=True)
        self.state.pack(anchor="w")
        self.progress = ttk.Progressbar(sidebar, style="Atlas.Horizontal.TProgressbar", maximum=100)
        self.progress.pack(fill="x", pady=(10, 4))
        self.progress_text = self.label(sidebar, "0 packages", color=MUTED, bg=SIDEBAR)
        self.progress_text.pack(anchor="w", pady=(0, 20))

        self.label(sidebar, "WORK UNITS", color=MUTED, bg=SIDEBAR, size=9, bold=True).pack(anchor="w", pady=(0, 7))
        self.units = tk.Listbox(sidebar, bg=SIDEBAR, fg=TEXT, selectbackground="#254557",
                                selectforeground=TEXT, borderwidth=0, highlightthickness=1,
                                highlightbackground=BORDER, highlightcolor=ACCENT, font=("DejaVu Sans Mono", 10),
                                exportselection=False, activestyle="none", height=12)
        self.units.pack(fill="both", expand=True)
        self.units.bind("<<ListboxSelect>>", self.pick)
        self.label(sidebar, "F11  Full screen", color=MUTED, bg=SIDEBAR).pack(anchor="w", pady=(14, 0))

        main = tk.Frame(outer, bg=BG, padx=24, pady=20)
        main.pack(fill="both", expand=True)
        header = tk.Frame(main, bg=BG)
        header.pack(fill="x")
        title = tk.Frame(header, bg=BG)
        title.pack(side="left")
        self.label(title, "3I/ATLAS", size=28, bold=True).pack(anchor="w")
        description = "Neural model · " + self.model.stem if self.model else "Paired radio observations"
        self.label(title, description, size=11, color=MUTED).pack(anchor="w")
        actions = tk.Frame(header, bg=BG)
        actions.pack(side="right", pady=(9, 0))
        self.start_button = self.button(actions, "Run analysis", self.start, True)
        self.start_button.pack(side="left", padx=(0, 7))
        self.review_button = self.button(actions, "Review candidates", self.start_review)
        self.review_button.pack(side="left", padx=(0, 7))
        self.pause_button = self.button(actions, "Pause", self.toggle_pause)
        self.pause_button.pack(side="left", padx=(0, 7))
        self.stop_button = self.button(actions, "Stop", self.stop)
        self.stop_button.pack(side="left")

        metrics = tk.Frame(main, bg=BG)
        metrics.pack(fill="x", pady=(17, 15))
        self.metrics = []
        for column, title in enumerate(("Completed", "Scored packages", "Flagged channels", "Channel width")):
            metrics.columnconfigure(column, weight=1, uniform="metrics")
            card = tk.Frame(metrics, bg=PANEL, highlightbackground=BORDER, highlightthickness=1, padx=13, pady=8)
            card.grid(row=0, column=column, sticky="ew", padx=(0, 7 if column < 3 else 0))
            self.label(card, title, size=9, color=MUTED, bg=PANEL).pack(anchor="w")
            value = self.label(card, "—", size=17, bold=True, bg=PANEL)
            value.pack(anchor="w")
            self.metrics.append(value)

        charts = tk.Frame(main, bg=BG)
        charts.pack(fill="both", expand=True)
        self.canvases = {}
        for column, (key, title, color) in enumerate((
            ("on_preview", "ON TARGET", ACCENT), ("off_preview", "OFF TARGET", GOLD),
        )):
            charts.columnconfigure(column, weight=1, uniform="charts")
            charts.rowconfigure(0, weight=1)
            panel = tk.Frame(charts, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
            panel.grid(row=0, column=column, sticky="nsew", padx=(0, 7 if column == 0 else 0))
            self.label(panel, title, size=10, color=color, bg=PANEL, bold=True).pack(anchor="w", padx=12, pady=(9, 0))
            canvas = tk.Canvas(panel, bg=PANEL, highlightthickness=0, height=200)
            canvas.pack(fill="both", expand=True, padx=4, pady=(0, 3))
            canvas.bind("<Configure>", lambda _, name=key: self.draw(name))
            self.canvases[key] = canvas

        candidates = tk.Frame(main, bg=BG)
        candidates.pack(fill="x", pady=(11, 0))
        self.label(candidates, "Flagged channels", bold=True, size=13).pack(side="left")
        self.unit_detail = self.label(candidates, color=MUTED)
        self.unit_detail.pack(side="right")
        table = tk.Frame(main, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        table.pack(fill="x", pady=(6, 0))
        columns = ("frequency", "score", "reference", "match", "review")
        self.table = ttk.Treeview(table, style="Atlas.Treeview", columns=columns, show="headings", height=4)
        for column, heading, width in zip(columns, ("Frequency (MHz)", "Anomaly score", "Reference score", "Reference flag", "Review"),
                                          (140, 105, 115, 115, 235)):
            self.table.heading(column, text=heading, anchor="w")
            self.table.column(column, width=width, minwidth=75, anchor="w")
        scroll = ttk.Scrollbar(table, style="Atlas.Vertical.TScrollbar", orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(side="left", fill="x", expand=True)
        self.table.bind("<Double-1>", self.review_detail)
        self.table.bind("<Return>", self.review_detail)
        scroll.pack(side="right", fill="y")
        self.log = self.label(main, "Ready", color=MUTED, size=9, anchor="w")
        self.log.pack(fill="x", pady=(7, 0))

    def set_fullscreen(self, value):
        self.fullscreen = value
        self.root.attributes("-fullscreen", value)

    def toggle_fullscreen(self):
        self.set_fullscreen(not self.fullscreen)

    def start(self):
        command = ["run", str(self.queue)] if self.custom else ["demo", "--directory", str(self.directory)]
        if self.model:
            command.extend(("--model", str(self.model)))
        self.start_command([*command, "--jobs", str(min(4, os.cpu_count() or 1))])

    def start_review(self):
        command = ["review", str(self.queue)]
        result = next(iter(self.completed.values()), None)
        if result is None:
            return
        sources = result["sources"]
        if tuple(sources[key]["sha256"] for key in ("on", "off")) == pipeline.PILOT_SHA256:
            command.append("--pilot-controls")
        self.start_command(command)

    def start_command(self, command):
        if self.process is not None:
            return
        try:
            self.process = subprocess.Popen(
                [sys.executable, "-u", "-m", "atlas", *command],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True,
            )
        except OSError as error:
            self.log.configure(text=str(error))
            return
        self.paused = False
        self.failed = False
        threading.Thread(target=self.forward_messages, args=(self.process,), daemon=True).start()
        self.buttons()

    def forward_messages(self, process):
        with process.stdout as stream:
            for line in stream:
                self.messages.put(line.rstrip())

    def signal_worker(self, action):
        try:
            os.killpg(self.process.pid, action)
        except ProcessLookupError:
            pass

    def toggle_pause(self):
        if self.process is None or self.process.poll() is not None:
            return
        self.paused = not self.paused
        self.signal_worker(signal.SIGSTOP if self.paused else signal.SIGCONT)
        self.buttons()

    def stop(self):
        if self.process is not None and self.process.poll() is None:
            if self.paused:
                self.signal_worker(signal.SIGCONT)
            self.signal_worker(signal.SIGTERM)
            self.paused = False

    def close(self):
        self.stop()
        self.root.destroy()

    def buttons(self):
        working = self.process is not None
        self.start_button.configure(state="disabled" if working else "normal")
        self.review_button.configure(state="normal" if self.completed and not working else "disabled")
        self.pause_button.configure(state="normal" if working else "disabled",
                                    text="Resume" if self.paused else "Pause")
        self.stop_button.configure(state="normal" if working else "disabled")
        if working:
            label = "Paused" if self.paused else "Processing"
        else:
            label = "Error" if self.failed else "Local worker"
        self.state.configure(text=f"●  {label}", fg=GOLD if self.paused or self.failed else ACCENT)

    def refresh(self):
        while not self.messages.empty():
            line = self.messages.get_nowait()
            if line:
                self.log.configure(text=line[:180])
        if self.process is not None and self.process.poll() is not None:
            code = self.process.returncode
            self.process = None
            self.paused = False
            if code == -signal.SIGTERM:
                self.log.configure(text="Stopped. Completed packages are saved.")
            elif code:
                self.failed = True
        self.buttons()
        manifest = self.queue / "manifest.json"
        if manifest.is_file():
            try:
                results_dir = self.queue / "results"
                review = self.queue / "review.json"
                snapshot = (manifest.stat().st_mtime_ns,
                            results_dir.stat().st_mtime_ns if results_dir.exists() else None,
                            review.stat().st_mtime_ns if review.is_file() else None)
                if snapshot != self.snapshot:
                    completed, pending = pipeline.queue_status(self.queue)
                    self.review_report = pipeline.read_json(review) if snapshot[2] else {}
                    self.review_rows = {(row["unit"], row["input_sha256"], row["channel"]): row
                                        for row in self.review_report.get("candidates", [])}
                    self.update_queue(completed, pending)
                    self.buttons()
                    self.snapshot = snapshot
            except (OSError, ValueError, KeyError) as error:
                self.log.configure(text=str(error))
        self.root.after(500, self.refresh)

    def update_queue(self, completed, pending):
        report = pipeline.summary(completed, pending)
        total = report["complete"] + report["queued"]
        self.completed = {item["id"]: item for item in completed}
        items = sorted(completed + pending, key=lambda item: item["start_channel"])
        self.ids = [item["id"] for item in items]
        self.units.delete(0, "end")
        for index, name in enumerate(self.ids, 1):
            status = "Done" if name in self.completed else "Queued"
            self.units.insert("end", f" {index:02}   {status:>6}   {name[:6]}")
        if self.selected not in self.ids:
            self.selected = completed[0]["id"] if completed else self.ids[0] if self.ids else None
        if self.selected:
            index = self.ids.index(self.selected)
            self.units.selection_set(index)
            self.units.see(index)
        values = (f'{report["complete"]} / {total}', str(report["scored"]), str(report["flagged"]),
                  f'{abs(items[0]["step_mhz"]) * 1000:.3f} kHz' if items else "—")
        for widget, value in zip(self.metrics, values):
            widget.configure(text=value)
        self.progress.configure(value=100 * report["complete"] / max(1, total))
        self.progress_text.configure(text=f'{report["queued"]} packages queued')
        self.show_result()

    def pick(self, _event):
        choice = self.units.curselection()
        if choice:
            self.selected = self.ids[choice[0]]
            self.show_result()

    def show_result(self):
        for row in self.table.get_children():
            self.table.delete(row)
        result = self.completed.get(self.selected)
        self.unit_detail.configure(text=f'Package {self.selected[:10]}' if self.selected else "")
        if result:
            precision = 4 if result["model"] != pipeline.MODEL else 2
            for candidate in result["candidates"]:
                row = self.review_rows.get((result["id"], result["input_sha256"], candidate["channel"]))
                review = LABELS[row["label"]] if row else "—"
                self.table.insert("", "end", iid=str(candidate["channel"]), values=(
                    f'{candidate["frequency_mhz"]:.6f}', f'{candidate["score"]:.{precision}f}',
                    f'{candidate["reference_score"]:.{precision}f}', "Yes" if candidate["also_in_reference"] else "—", review,
                ))
        for key in self.canvases:
            self.draw(key)

    def review_detail(self, _event):
        import webbrowser

        selection = self.table.selection()
        unit = self.completed.get(self.selected)
        if not selection or unit is None:
            return
        row = self.review_rows.get((unit["id"], unit["input_sha256"], int(selection[0])))
        if row is None:
            self.log.configure(text="Run Review candidates to see the observations and sources.")
            return
        window = tk.Toplevel(self.root)
        window.title(f'{row["frequency_mhz"]:.6f} MHz · Candidate review')
        window.transient(self.root)
        panel = tk.Frame(window, bg=PANEL, padx=19, pady=17)
        panel.pack(fill="both", expand=True)
        self.label(panel, LABELS[row["label"]], size=15, bg=PANEL, bold=True).pack(anchor="w")
        self.label(panel, row["explanation"], color=MUTED, bg=PANEL, wraplength=570,
                   justify="left").pack(anchor="w", pady=(4, 12))
        for key, evidence in row["measurements"].items():
            observation = self.review_report["observations"][key]
            detail = "insufficient valid samples" if evidence is None else (
                f'{evidence["median_robust_contrast"]:.2f} median contrast  ·  '
                f'{evidence["fraction_above_6"]:.0%} of samples above threshold'
            )
            name = observation["file"].split(".rawspec.", 1)[0].split("_")[-1]
            role = "Target" if key == "target" else "Off target"
            self.label(panel, f"{role} {name}   {detail}", bg=PANEL).pack(anchor="w", pady=2)
        for key in row["source_ids"]:
            source = self.review_report["sources"].get(key)
            if source:
                self.button(panel, source["title"], lambda url=source["url"]: webbrowser.open(url)).pack(
                    anchor="w", pady=(8, 0)
                )

    def draw(self, key):
        canvas = self.canvases[key]
        canvas.delete("all")
        width, height = canvas.winfo_width(), canvas.winfo_height()
        result = self.completed.get(self.selected)
        if result is None:
            canvas.create_text(width / 2, height / 2, text="Awaiting a completed package",
                               fill=MUTED, font=("DejaVu Sans", 10))
            return
        if width < 140 or height < 115:
            return
        preview = result[key]
        values = np.asarray(preview["values"], dtype=np.uint8)
        colors = np.array([tuple(bytes.fromhex(color[1:])) for color in PALETTE])
        palette = np.column_stack([
            np.interp(np.arange(256), np.linspace(0, 255, len(colors)), colors[:, index])
            for index in range(3)
        ]).astype(np.uint8)
        left, top = 43, 13
        w, h = width - 63, height - 58
        rows = np.arange(h) * values.shape[0] // h
        cols = np.arange(w) * values.shape[1] // w
        pixels = palette[values[rows[:, None], cols]]
        photo = tk.PhotoImage(data=f"P6\n{w} {h}\n255\n".encode() + pixels.tobytes(), format="PPM")
        self.images[key] = photo
        canvas.create_image(left, top, anchor="nw", image=photo)
        canvas.create_rectangle(left, top, left + w, top + h, outline=BORDER)
        tick_font = ("DejaVu Sans Mono", 8)
        for fraction in (0, 0.5, 1):
            x = left + w * fraction
            freq = result["first_mhz"] + (
                preview["offset"] + fraction * (preview["stop"] - preview["offset"] - 1)
            ) * result["step_mhz"]
            anchor = "nw" if fraction == 0 else "ne" if fraction == 1 else "n"
            canvas.create_text(x, top + h + 5, text=f"{freq:.3f}", anchor=anchor, fill=MUTED, font=tick_font)
            time_s = fraction * (preview["sample_count"] - 1) * result["sample_s"]
            canvas.create_text(left - 5, top + h * fraction, text=f"{time_s:.0f} s",
                               anchor="e", fill=MUTED, font=tick_font)
        canvas.create_text(left, height - 8, text="Frequency (MHz)", anchor="w", fill=MUTED, font=tick_font)
        for index, color in enumerate(PALETTE):
            x = width - 85 + index * 9
            canvas.create_rectangle(x, height - 13, x + 9, height - 5, outline="", fill=color)


def launch(directory, custom_queue, model=None):
    try:
        root = tk.Tk()
    except tk.TclError as error:
        raise RuntimeError(f"Unable to open the Linux display: {error}") from error
    Dashboard(root, directory, custom_queue, model)
    root.mainloop()
