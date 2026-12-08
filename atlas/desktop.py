"""Native Tk dashboard for the same queue and worker used by the CLI."""

import os
from pathlib import Path
import queue
import signal
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, ttk

from . import RELEASE_NAME, __version__, pipeline, waterfall
from .profile import PATH_FIELDS, Profile
from .review import LABELS

BG, PANEL = waterfall.BG, "#0D1826"
BORDER, MUTED = waterfall.BORDER, waterfall.MUTED
TEXT, ACCENT, GOLD, CORAL = "#D8E6F3", "#78D0EB", waterfall.GOLD, waterfall.CORAL


class Dashboard:
    def __init__(self, root, directory, custom_queue, model=None, profile=None):
        self.root = root
        self.directory = directory.resolve()
        self.profile_path = profile.resolve() if profile else self.directory / "compute-profile.json"
        self.profile = Profile.load(self.profile_path if profile or self.profile_path.is_file() else None)
        self.model = model.resolve() if model else self.profile.model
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
        self.ml_results = {}
        self.visible_flags = {}
        self.scene_timer = None
        root.title(f"Open SETI Atlas · {RELEASE_NAME}")
        root.geometry("1440x850")
        root.minsize(1060, 680)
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
                        foreground=TEXT, rowheight=27, borderwidth=0, font=("DejaVu Sans Mono", 9))
        style.configure("Atlas.Treeview.Heading", background=PANEL, foreground=MUTED,
                        borderwidth=0, font=("DejaVu Sans", 9, "bold"), padding=(6, 6))
        style.map("Atlas.Treeview", background=[("selected", "#233D55")])
        style.configure("Atlas.Vertical.TScrollbar", background=BORDER, troughcolor=PANEL,
                        bordercolor=PANEL, arrowcolor=MUTED, lightcolor=BORDER, darkcolor=BORDER)
        style.configure("Atlas.Horizontal.TProgressbar", troughcolor=BORDER,
                        background=ACCENT, bordercolor=BORDER, lightcolor=ACCENT, darkcolor=ACCENT,
                        thickness=5)

    def label(self, parent, text="", *, size=10, color=TEXT, bg=BG, bold=False, **kwargs):
        font = ("DejaVu Sans Mono", size, "bold" if bold else "normal")
        return tk.Label(parent, text=text, font=font, fg=color, bg=bg, borderwidth=0, **kwargs)

    def button(self, parent, label, action, primary=False):
        bg, fg = (ACCENT, BG) if primary else (PANEL, TEXT)
        return tk.Button(parent, text=label, command=action, bg=bg, fg=fg,
                         activebackground="#76C9C4" if primary else BORDER,
                         activeforeground=fg, disabledforeground="#71849C",
                         font=("DejaVu Sans Mono", 9, "bold"), padx=8, pady=5, bd=0,
                         highlightbackground=BORDER, highlightcolor=ACCENT, highlightthickness=1,
                         cursor="hand2")

    def layout(self):
        outer = tk.Frame(self.root, bg=BG, padx=18, pady=14)
        outer.pack(fill="both", expand=True)

        header = tk.Frame(outer, bg=BG)
        header.pack(fill="x", pady=(0, 10))
        identity = tk.Frame(header, bg=PANEL, highlightbackground=BORDER, highlightthickness=1, padx=12, pady=8)
        identity.pack(side="left", fill="y")
        icon_path = Path(__file__).resolve().parents[1] / "brand" / "open-seti-atlas-icon.png"
        if icon_path.is_file():
            self.brand_icon = tk.PhotoImage(file=icon_path)
            self.root.iconphoto(True, self.brand_icon)
            self.brand_thumb = self.brand_icon.subsample(11, 11)
            tk.Label(identity, image=self.brand_thumb, bg=PANEL, bd=0).pack(side="left", padx=(0, 11))
        brand = tk.Frame(identity, bg=PANEL)
        brand.pack(side="left")
        self.label(brand, "Open SETI Atlas", bg=PANEL, size=17, bold=True).pack(anchor="w")
        self.label(brand, f"AI-2027 Edition   /   {RELEASE_NAME} {__version__}",
                   bg=PANEL, color=CORAL, size=8).pack(anchor="w", pady=(1, 0))

        controls = tk.Frame(header, bg=PANEL, highlightbackground=BORDER, highlightthickness=1, padx=10, pady=7)
        controls.pack(side="left", fill="both", expand=True, padx=(10, 0))
        observation = tk.Frame(controls, bg=PANEL)
        observation.pack(fill="x")
        self.observation = self.label(observation, "RADIO OBSERVATIONS", bg=PANEL, color=ACCENT, bold=True)
        self.observation.pack(side="left")
        self.model_status = self.label(observation, bg=PANEL, color=MUTED, size=8)
        self.model_status.pack(side="right")
        actions = tk.Frame(controls, bg=PANEL)
        actions.pack(fill="x", pady=(5, 0))
        self.start_button = self.button(actions, "Run analysis", self.start, True)
        self.score_button = self.button(actions, "Score ML", lambda: self.start_task("score"))
        self.review_button = self.button(actions, "Local AI review", self.start_review)
        self.pause_button = self.button(actions, "Pause", self.toggle_pause)
        self.stop_button = self.button(actions, "Stop", self.stop)
        for button in (self.start_button, self.score_button, self.review_button, self.pause_button, self.stop_button):
            button.pack(side="left", padx=(0, 5))
        self.button(actions, "Compute profile", self.settings).pack(side="right")
        self.button(actions, "Assistant", self.assistant).pack(side="right", padx=(0, 5))
        self.button(actions, "Full screen", self.toggle_fullscreen).pack(side="right", padx=(0, 5))

        metrics = tk.Frame(outer, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        metrics.pack(fill="x", pady=(0, 9))
        self.metrics = []
        for column, title in enumerate(("WORK UNITS", "SCORED UNITS", "FLAGGED CHANNELS", "CHANNEL WIDTH")):
            metrics.columnconfigure(column, weight=1, uniform="metrics")
            card = tk.Frame(metrics, bg=PANEL, padx=10, pady=5)
            card.grid(row=0, column=column, sticky="ew")
            self.label(card, title, size=8, color=MUTED, bg=PANEL).pack(side="left")
            value = self.label(card, "—", size=11, bold=True, bg=PANEL)
            value.pack(side="right")
            self.metrics.append(value)

        stage = tk.Frame(outer, bg=BG)
        stage.pack(fill="both", expand=True)
        left = tk.Frame(stage, bg=BG, width=170)
        left.pack(side="left", fill="y", padx=(0, 8))
        left.pack_propagate(False)
        right = tk.Frame(stage, bg=BG, width=170)
        right.pack(side="right", fill="y", padx=(8, 0))
        right.pack_propagate(False)

        self.canvases = {}
        for parent, key, title, by_frequency in (
            (left, "on_preview", "ON TARGET · SPECTRUM", True),
            (right, "off_preview", "OFF TARGET · SPECTRUM", True),
            (right, "off_preview", "OFF TARGET · TIME P90", False),
            (right, "on_preview", "ON TARGET · TIME P90", False),
        ):
            panel = tk.Frame(parent, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
            panel.pack(fill="both", expand=parent is right, pady=(0, 6))
            self.label(panel, title, bg=PANEL, color=GOLD if key == "off_preview" else ACCENT,
                       size=8).pack(anchor="w", padx=5, pady=(6, 3))
            chart = tk.Canvas(panel, bg=BG, highlightthickness=0, height=70)
            chart.pack(fill="both", expand=True, padx=4, pady=(0, 4))
            name = (key, by_frequency)
            chart.bind("<Configure>", lambda _, chart_key=name: self.draw(chart_key))
            self.canvases[name] = chart

        units_panel = tk.Frame(left, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        units_panel.pack(fill="both", expand=True)
        self.label(units_panel, "WORK UNIT SELECTOR", color=MUTED, bg=PANEL, size=8).pack(anchor="w", padx=6, pady=6)
        self.units = tk.Listbox(units_panel, bg=BG, fg=TEXT, selectbackground="#254557", selectforeground=TEXT,
                                borderwidth=0, highlightthickness=1, highlightbackground=BORDER,
                                highlightcolor=ACCENT, font=("DejaVu Sans Mono", 9),
                                exportselection=False, activestyle="none", height=5, width=12)
        self.units.pack(fill="both", expand=True, padx=4, pady=(0, 4))
        self.units.bind("<<ListboxSelect>>", self.pick)

        center = tk.Frame(stage, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        center.pack(fill="both", expand=True)
        chart_bar = tk.Frame(center, bg=PANEL)
        chart_bar.pack(fill="x", padx=7, pady=5)
        self.label(chart_bar, "3D WATERFALL  /  MEASURED DATA", size=9, bg=PANEL, color=ACCENT).pack(side="left")
        self.scan = tk.StringVar(value="on_preview")
        for value, label in (("off_preview", "Off target"), ("on_preview", "On target")):
            tk.Radiobutton(chart_bar, variable=self.scan, value=value, text=label, indicatoron=False,
                           command=self.draw_scene, bg=PANEL, fg=TEXT, selectcolor="#254557",
                           activebackground="#254557", activeforeground=TEXT, relief="flat",
                           font=("DejaVu Sans Mono", 9), padx=6, pady=1).pack(side="right", padx=(4, 0))
        self.scene = tk.Canvas(center, bg=BG, height=310, highlightthickness=0)
        self.scene.pack(fill="both", expand=True, padx=3, pady=(0, 3))
        self.scene.bind("<Configure>", self.schedule_scene)

        candidates = tk.Frame(outer, bg=BG)
        candidates.pack(fill="x", pady=(8, 0))
        self.label(candidates, "FLAGGED CHANNELS", color=ACCENT, bold=True, size=9).pack(side="left")
        self.unit_detail = self.label(candidates, color=MUTED, size=8)
        self.unit_detail.pack(side="right")
        table = tk.Frame(outer, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
        table.pack(fill="x", pady=(4, 0))
        columns = ("frequency", "score", "reference", "match", "ml", "review")
        self.table = ttk.Treeview(table, style="Atlas.Treeview", columns=columns, show="headings", height=3)
        headings = ("Frequency (MHz)", "Primary score", "Reference score", "Off-target match", "PyTorch flags", "Local AI review")
        for column, heading, width in zip(columns, headings, (140, 105, 115, 115, 235, 200)):
            self.table.heading(column, text=heading, anchor="w")
            self.table.column(column, width=width, minwidth=75, anchor="w")
        scroll = ttk.Scrollbar(table, style="Atlas.Vertical.TScrollbar", orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(side="left", fill="x", expand=True)
        self.table.bind("<<TreeviewSelect>>", lambda _: self.draw_scene())
        self.table.bind("<Double-1>", self.review_detail)
        self.table.bind("<Return>", self.review_detail)
        scroll.pack(side="right", fill="y")

        footer = tk.Frame(outer, bg=PANEL, highlightbackground=BORDER, highlightthickness=1, padx=9, pady=5)
        footer.pack(fill="x", pady=(8, 0))
        status = tk.Frame(footer, bg=PANEL)
        status.pack(fill="x")
        self.progress_text = self.label(status, "WORK UNIT PROGRESS", color=MUTED, bg=PANEL, size=8)
        self.progress_text.pack(side="left")
        self.state = self.label(status, "●  Local worker", color=ACCENT, bg=PANEL, size=8, bold=True)
        self.state.pack(side="right")
        self.progress = ttk.Progressbar(footer, style="Atlas.Horizontal.TProgressbar", maximum=100)
        self.progress.pack(fill="x", pady=(4, 4))
        self.log = self.label(footer, "Ready", color=MUTED, bg=PANEL, size=8, anchor="w")
        self.log.pack(side="left", fill="x", expand=True)
        self.label(footer, "F11  Full screen", color=MUTED, bg=PANEL, size=8).pack(side="right")

    def set_fullscreen(self, value):
        self.fullscreen = value
        self.root.attributes("-fullscreen", value)

    def toggle_fullscreen(self):
        self.set_fullscreen(not self.fullscreen)

    def start(self):
        if self.custom:
            self.start_task("run")
        else:
            command = ["demo", "--directory", str(self.directory), "--jobs", str(self.profile.jobs),
                       "--duty", str(self.profile.duty)]
            if self.model:
                command.extend(("--model", str(self.model)))
            self.start_command(command)

    def start_review(self):
        self.start_task("review")

    def start_task(self, task):
        try:
            self.start_command(self.profile.command(task, self.queue))
        except (OSError, ValueError, KeyError) as error:
            self.log.configure(text=str(error))

    def settings(self):
        window = tk.Toplevel(self.root)
        window.title("Compute profile")
        window.transient(self.root)
        form = tk.Frame(window, bg=PANEL, padx=16, pady=14)
        form.pack(fill="both", expand=True)
        form.columnconfigure(1, weight=1)
        fields = (
            ("model", "Primary neural model"), ("rfi", "RFI CNN checkpoint"),
            ("anomaly", "Autoencoder checkpoint"), ("device", "Compute device"),
            ("jobs", "Workers"), ("threads", "Threads per worker"), ("batch_size", "ML batch"),
            ("duty", "Compute duty %"), ("stride", "ML channel stride"),
            ("provider", "Local LLM provider"), ("llm_model", "Local LLM name"),
            ("endpoint", "Local endpoint"), ("prompt", "Candidate review prompt"), ("source_dir", "Observation folder"),
        )
        choices = {"device": ("cpu", "auto", "cuda"), "provider": ("ollama", "openai-compatible")}
        variables = {}

        def browse(key):
            path = (filedialog.askdirectory(parent=window) if key == "source_dir"
                    else filedialog.askopenfilename(parent=window))
            if path:
                variables[key].set(path)

        for row, (key, caption) in enumerate(fields):
            current = getattr(self.profile, key)
            if key == "model" and self.model is not None and not self.custom:
                current = self.model
            var = tk.StringVar(value=str(current) if current is not None else "")
            variables[key] = var
            self.label(form, caption, bg=PANEL, color=MUTED, size=9).grid(
                row=row, column=0, sticky="w", padx=(0, 10), pady=3)
            if key in choices:
                widget = ttk.Combobox(form, textvariable=var, values=choices[key], state="readonly", width=39)
            else:
                widget = ttk.Entry(form, textvariable=var, width=52)
            widget.grid(row=row, column=1, sticky="ew", pady=3)
            if key in PATH_FIELDS:
                self.button(form, "Browse", lambda field=key: browse(field)).grid(row=row, column=2, padx=(6, 0))

        message = self.label(form, "", color=CORAL, bg=PANEL, wraplength=500, justify="left")
        message.grid(row=len(fields), column=0, columnspan=3, sticky="w", pady=3)

        def save():
            if self.process is not None:
                message.configure(text="Stop the current task or wait for it to finish before changing settings.")
                return
            try:
                values = {key: var.get() for key, var in variables.items()}
                for key in ("jobs", "threads", "batch_size", "duty", "stride"):
                    values[key] = int(values[key])
                profile = Profile.parse(values, self.profile_path.parent)
                for key in PATH_FIELDS:
                    path = getattr(profile, key)
                    if path is not None and not (path.is_dir() if key == "source_dir" else path.is_file()):
                        raise ValueError(f"{key} does not exist.")
                if profile.model and not self.custom:
                    pipeline.neural.parameters(pipeline.read_json(profile.model))
                pipeline.write_json(self.profile_path, profile.to_json())
            except (OSError, ValueError, KeyError, TypeError) as error:
                message.configure(text=str(error))
                return
            self.profile = profile
            if not self.custom:
                destination = pipeline.demo_queue(self.directory, profile.model)
                if self.queue != destination:
                    self.queue = destination
                    self.snapshot = None
                    self.ml_results = {}
                    self.review_rows = {}
                    self.review_report = {}
                    self.update_queue([], [])
                self.model = profile.model
            self.show_result()
            self.buttons()
            self.log.configure(text="Compute profile saved.")
            window.destroy()

        self.button(form, "Save profile", save, True).grid(
            row=len(fields)+1, column=1, sticky="e", pady=(5, 0))

    def assistant(self):
        from .advisor import suggest

        window = tk.Toplevel(self.root)
        window.title("Atlas assistant")
        window.transient(self.root)
        panel = tk.Frame(window, bg=PANEL, padx=16, pady=14)
        panel.pack(fill="both", expand=True)
        self.label(panel, "Choose an assistant", bg=PANEL, size=11, bold=True).pack(anchor="w")
        self.label(panel, "Codex and Gemini receive only aggregate queue counts and available analysis stages.",
                   bg=PANEL, color=MUTED, wraplength=490, justify="left").pack(anchor="w", pady=(3, 10))
        actions = tk.Frame(panel, bg=PANEL)
        actions.pack(fill="x")
        message = self.label(panel, "Choose a provider to request a proposal.", bg=PANEL,
                             color=MUTED, wraplength=490, justify="left")
        message.pack(anchor="w", pady=(10, 4))
        responses = queue.SimpleQueue()
        current_proposal = None
        queue_path = self.queue
        profile = self.profile

        def apply():
            if current_proposal is not None and self.queue == queue_path and self.profile == profile:
                self.start_task(current_proposal["action"])
                window.destroy()

        apply_button = self.button(panel, "Apply proposal", apply, True)
        apply_button.configure(state="disabled")
        apply_button.pack(anchor="e", pady=(8, 0))

        def poll():
            nonlocal current_proposal
            if not window.winfo_exists():
                return
            if responses.empty():
                window.after(100, poll)
                return
            current_proposal, error = responses.get_nowait()
            if error:
                message.configure(text=error)
            else:
                message.configure(text=f"{current_proposal['action'].upper()}\n{current_proposal['reason']}")
                available = self.queue == queue_path and self.profile == profile and self.process is None
                apply_button.configure(state="normal" if available else "disabled")
            for button in buttons:
                button.configure(state="normal")

        def request(provider):
            for button in buttons:
                button.configure(state="disabled")
            message.configure(text=f"Waiting for {provider}…")
            apply_button.configure(state="disabled")

            def worker():
                try:
                    responses.put((suggest(queue_path, profile, provider), None))
                except (OSError, ValueError, KeyError, RuntimeError) as error:
                    responses.put((None, str(error)))

            threading.Thread(target=worker, daemon=True).start()
            window.after(100, poll)

        buttons = []
        for provider, name in (("local", "Local AI"), ("codex", "Codex"), ("gemini", "Gemini")):
            button = self.button(actions, name, lambda value=provider: request(value))
            button.pack(side="left", padx=(0, 6))
            buttons.append(button)

    def start_command(self, command):
        if self.process is not None:
            return
        try:
            threads = str(self.profile.threads)
            env = dict(os.environ, OPENBLAS_NUM_THREADS=threads, OMP_NUM_THREADS=threads, MKL_NUM_THREADS=threads)
            self.process = subprocess.Popen(
                [sys.executable, "-u", "-m", "atlas", *command], env=env,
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
        self.score_button.configure(state="normal" if not working and (self.profile.rfi or self.profile.anomaly)
                                    and (self.queue / "manifest.json").is_file() else "disabled")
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
                ml = self.queue / "ml-results.json"
                snapshot = (manifest.stat().st_mtime_ns,
                            results_dir.stat().st_mtime_ns if results_dir.exists() else None,
                            review.stat().st_mtime_ns if review.is_file() else None,
                            ml.stat().st_mtime_ns if ml.is_file() else None)
                if snapshot != self.snapshot:
                    completed, pending = pipeline.queue_status(self.queue)
                    self.review_report = pipeline.read_json(review) if snapshot[2] else {}
                    self.review_rows = {(row["unit"], row["input_sha256"], row["channel"]): row
                                        for row in self.review_report.get("candidates", [])}
                    ml_report = pipeline.read_json(ml) if snapshot[3] else {}
                    self.ml_results = {row["unit"]: row for row in ml_report.get("units", [])}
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
        progress = 100 * report["complete"] / max(1, total)
        self.progress_text.configure(text=f'WORK UNIT PROGRESS  {progress:.1f}%   /   {report["queued"]} QUEUED')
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
        ml = self.ml_results.get(self.selected)
        details = f"PACKAGE  {self.selected[:10]}" if self.selected else ""
        if ml:
            details += f'   /   PYTORCH  {len(ml["flags"])} FLAGS'
        self.unit_detail.configure(text=details)
        sources = result["sources"] if result else {}
        pilot = tuple(sources.get(key, {}).get("sha256") for key in ("on", "off")) == pipeline.PILOT_SHA256
        self.observation.configure(text="3I/ATLAS  /  PAIRED RADIO OBSERVATIONS" if pilot else "PAIRED RADIO OBSERVATIONS")
        detector = ("PRIMARY NEURAL MODEL" if result and result["model"] != pipeline.MODEL
                    else "PCA BASELINE" if result else "AWAITING ANALYSIS")
        settings = f"{self.profile.device.upper()} · {self.profile.threads} THREADS · {self.profile.duty}% DUTY"
        self.model_status.configure(text=f"{detector}  /  {settings}")
        self.visible_flags = {}
        if result:
            precision = 4 if result["model"] != pipeline.MODEL else 2
            ml_flags = {item["channel"]: item for item in ml["flags"]} if ml else {}

            def ml_text(channel):
                flag = ml_flags.get(channel)
                if flag is None:
                    return "—"
                return ", ".join(f"{key} {flag['scores'][key]:.3f}" for key, value in flag["flags"].items() if value)

            self.visible_flags = {item["channel"]: item for item in result["candidates"]}
            for candidate in result["candidates"]:
                channel = candidate["channel"]
                row = self.review_rows.get((result["id"], result["input_sha256"], channel))
                review = LABELS[row["label"]] if row else "—"
                self.table.insert("", "end", iid=str(channel), values=(
                    f'{candidate["frequency_mhz"]:.6f}', f'{candidate["score"]:.{precision}f}',
                    f'{candidate["reference_score"]:.{precision}f}', "Yes" if candidate["also_in_reference"] else "—",
                    ml_text(channel), review,
                ))
            for channel, flag in ml_flags.items():
                if channel not in self.visible_flags:
                    self.visible_flags[channel] = {**flag, "also_in_reference": False, "ml_only": True}
                    self.table.insert("", "end", iid=str(channel), values=(
                        f'{flag["frequency_mhz"]:.6f}', "—", "—", "—", ml_text(channel), "—",
                    ))
        for key in self.canvases:
            self.draw(key)
        self.draw_scene()

    def review_detail(self, _event):
        import webbrowser

        selection = self.table.selection()
        unit = self.completed.get(self.selected)
        if not selection or unit is None:
            return
        channel = int(selection[0])
        row = self.review_rows.get((unit["id"], unit["input_sha256"], channel))
        if row is None:
            note = ("PyTorch-only flag. Local AI review currently covers primary candidates."
                    if self.visible_flags.get(channel, {}).get("ml_only")
                    else "Run Local AI review to see comparison measurements and sources.")
            self.log.configure(text=note)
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
        preview, by_frequency = key
        waterfall.diagnostic(self.canvases[key], self.completed.get(self.selected), preview, by_frequency)

    def schedule_scene(self, _event):
        if self.scene_timer is not None:
            self.root.after_cancel(self.scene_timer)
        self.scene_timer = self.root.after(70, self.draw_scene)

    def draw_scene(self):
        if self.scene_timer is not None:
            self.root.after_cancel(self.scene_timer)
            self.scene_timer = None
        result = self.completed.get(self.selected)
        selected = self.table.selection()
        default = next(iter(self.visible_flags.values()), None)
        candidate = self.visible_flags.get(int(selected[0]), default) if selected else default
        waterfall.waterfall(self.scene, result, self.scan.get(), candidate)


def launch(directory, custom_queue, model=None, profile=None):
    try:
        root = tk.Tk()
    except tk.TclError as error:
        raise RuntimeError(f"Unable to open the Linux display: {error}") from error
    Dashboard(root, directory, custom_queue, model, profile)
    root.mainloop()
