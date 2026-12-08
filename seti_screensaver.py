#!/usr/bin/env python3
"""Open SETI Atlas AI-2027 visualizer. Run with pygame and NumPy installed."""

import argparse
import json
import math
import os
import signal
import subprocess
import warnings
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pygame

SIZE = (1344, 756)
BG, GRID, CYAN = "#070B14", "#122238", "#00E5FF"
TEXT, DIM, GOLD, RED, GREEN = "#D8E6F3", "#658BA6", "#F5C542", "#FF3B30", "#48E597"
COLORS = np.array([(19, 40, 105), (32, 113, 172), (40, 178, 185), (92, 207, 142),
                   (227, 216, 84), (251, 143, 59), (255, 79, 56)])
SPAN = 11.0
TOTAL = 5264


@dataclass
class Signal:
    time: float
    frequency: float
    kind: str


class Compute:
    """Optional Linux worker process. The visualizer stays responsive independently."""

    def __init__(self, args):
        self.args = args
        self.process = None
        self.status = "OFF" if args.compute == "off" else "WAITING"
        self.last = None
        self.done = self.total = 0

    def command(self):
        a = self.args
        launcher = Path(__file__).resolve().with_name("seti-atlas")
        if not launcher.is_file():
            raise ValueError("The adjacent seti-atlas launcher is needed for optional analysis.")
        if a.compute_profile:
            task = "score" if a.task == "ml-score" else a.task
            return [str(launcher), "workflow", str(a.queue.resolve()), "--task", task,
                    "--profile", str(a.compute_profile.resolve())]
        command = [str(launcher), a.task, str(a.queue.resolve())]
        if a.task == "run":
            command += ["--jobs", str(a.jobs), "--duty", str(a.duty)]
        elif a.task == "ml-score":
            command += ["--output", str((a.queue / "hud-ml.json").resolve()), "--threads", str(a.threads),
                        "--device", a.device, "--batch-size", str(a.batch_size), "--duty", str(a.duty)]
            for flag in ("rfi", "anomaly"):
                model = getattr(a, flag)
                if model:
                    command += ["--" + flag, str(model.resolve())]
        else:
            command += ["--model", a.llm_model, "--provider", a.provider, "--llm-threads", str(a.threads),
                        "--llm-device", "cpu" if a.device == "cpu" else "auto"]
            if a.endpoint:
                command += ["--endpoint", a.endpoint]
            if a.prompt:
                command += ["--prompt", str(a.prompt.resolve())]
        return command

    def start(self):
        import fcntl

        if self.args.compute == "off" or (self.process and self.process.poll() is None):
            return
        try:
            a = self.args
            env = dict(os.environ, OPENBLAS_NUM_THREADS=str(a.threads), OMP_NUM_THREADS=str(a.threads))
            with (a.queue / ".hud-worker.lock").open("a") as lock:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    self.status = "ANOTHER HUD WORKER IS ACTIVE"
                    return
                command = self.command()
                if os.name == "posix":
                    command = ["nice", "-n", "10", *command]
                with (a.queue / "hud-worker.log").open("ab") as log:
                    self.process = subprocess.Popen(command, env=env, stdin=subprocess.DEVNULL,
                                                    stdout=log, stderr=subprocess.STDOUT,
                                                    start_new_session=True, pass_fds=(lock.fileno(),))
            self.status = "RUNNING"
            self.last = None
        except (OSError, ValueError) as error:
            self.status = "ERROR · " + str(error)

    def stop(self):
        if self.process is not None and self.process.poll() is None:
            try:
                os.killpg(self.process.pid, signal.SIGTERM)
                self.status = "STOPPING"
            except ProcessLookupError:
                pass

    def update(self, now):
        if self.process is not None and (code := self.process.poll()) is not None:
            self.status = "COMPLETE" if code == 0 else "STOPPED" if code == -signal.SIGTERM else "ERROR · SEE HUD-WORKER.LOG"
            self.process = None
        if not self.args.queue or (self.last is not None and now - self.last < 1):
            return
        self.last = now
        queue = self.args.queue
        try:
            manifest = json.loads((queue / "manifest.json").read_text())
            self.total = len(manifest["units"])
            self.done = sum((queue / "results" / f'{unit["id"]}.json').is_file() for unit in manifest["units"])
        except (OSError, ValueError, KeyError):
            self.done = self.total = 0



def make_fonts(sizes):
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="use font:.*", category=RuntimeWarning)
        try:
            has_sdl_ttf = pygame.font.get_init()
        except NotImplementedError:
            has_sdl_ttf = False
    if has_sdl_ttf:
        return {size: pygame.font.SysFont("dejavusansmono,consolas,couriernew,monospace", size)
                for size in sizes}
    # Some source-built pygame installations have FreeType but no SDL_ttf.
    from pygame import _freetype

    _freetype.init()
    path = None
    try:
        path = subprocess.check_output(["fc-match", "-f", "%{file}", "monospace"],
                                       text=True, timeout=2).strip() or None
    except (OSError, subprocess.SubprocessError):
        pass

    class FreeTypeFont:
        def __init__(self, size):
            self.font = _freetype.Font(path, size)

        def render(self, value, _antialias, color):
            return self.font.render(value, pygame.Color(color))[0]

        def size(self, value):
            return self.font.get_rect(value).size

    return {size: FreeTypeFont(size) for size in sizes}

def brand_mark(canvas, x, y, size):
    """Draw the Pulse mark without requiring an external image."""
    samples = (
        (4, 5), (5, 3), (5, 4), (6, 1), (6, 2), (6, 3), (6, 4), (6, 5),
        (7, 4), (7, 5), (7, 6), (8, 5), (8, 6), (9, 6), (9, 7), (10, 5),
    )
    trace = (
        (0, 5), (1, 5), (2, 5), (3, 5), (4, 4), (5, 2), (6, 0), (7, 3),
        (8, 7), (9, 8), (10, 6), (11, 5), (12, 5),
    )
    scale = size / 230
    tile_size = max(1, round(12 * scale))
    radius = round(2.2 * scale)
    for tiles, color in ((samples, "#FFE9DE"), (trace, "#FF9A83")):
        for column, row in tiles:
            left = round(x + (13 + 16 * column) * scale)
            top = round(y + (29 + 16 * row) * scale)
            pygame.draw.rect(canvas, color, (left, top, tile_size, tile_size), border_radius=radius)


class HUD:
    def __init__(self, args):
        self.args = args
        self.fullscreen = args.screensaver
        self.window_size = (args.width, args.height)
        self.screen = self.display()
        self.canvas = pygame.Surface(SIZE).convert()
        self.base = self.canvas.copy()
        self.base.fill(BG)
        self.fonts = make_fonts((9, 10, 11, 13, 19, 34))
        self.text_cache = {}
        self.rng = np.random.default_rng(2027)
        self.f = np.linspace(-1, 1, args.mesh)[None, :]
        self.z = np.linspace(0, 1, max(17, args.mesh // 2))[:, None]
        self.star_data = self.rng.random((95, 4))
        sky_x, sky_y = np.meshgrid(np.linspace(-1, 1, 129), np.linspace(-1, 1, 129), indexing="ij")
        cloud = 0.55*np.exp(-((sky_x-0.18)/0.38)**2-((sky_y+0.12)/0.62)**2)
        cloud += 0.42*np.exp(-((sky_x+0.27)/0.5)**2-((sky_y-0.2)/0.34)**2)
        cloud *= 0.8 + 0.2*np.sin(23*sky_x + 19*sky_y)
        self.nebula = pygame.surfarray.make_surface(np.stack(
            [np.clip(base + cloud*gain, 0, 255) for base, gain in ((10, 25), (20, 42), (35, 83))], axis=2
        ).astype(np.uint8))
        self.heat = self.rng.random((16, 22)) * 0.12
        self.heat_palette = np.stack([np.interp(np.linspace(0, 1, 256), np.linspace(0, 1, 6),
                                                (np.array([[11, 24, 45], [26, 52, 124], [30, 117, 153],
                                                           [62, 187, 122], [223, 201, 60], [242, 113, 45]]))[:, i])
                                      for i in range(3)], axis=1).astype(np.uint8)
        colors = np.array([[42, 111, 187], [57, 193, 223], [97, 234, 159]])
        gradient = np.stack([np.interp(np.linspace(0, 1, 1270), (0, 0.5, 1), colors[:, i])
                             for i in range(3)], axis=1).astype(np.uint8)
        self.progress_gradient = pygame.surfarray.make_surface(np.repeat(gradient[:, None], 10, axis=1))
        self.spectral_ridges = [(center, strength, phase) for center, strength, phase in
                                zip((-0.88, -0.72, -0.52, -0.31, -0.11, 0.10, 0.55, 0.84),
                                    (0.91, 1.13, 1.01, 1.11, 0.76, 0.58, 0.50, 0.33),
                                    self.rng.uniform(0, math.tau, 8))]
        self.signals = [Signal(-4.2, -0.19, "rfi"), Signal(-2.2, 0.61, "anomaly")]
        self.elapsed = 0.0
        self.unit_start = 0.0
        self.anomalies = 1
        self.clock = pygame.time.Clock()
        self.compute = Compute(args)
        self.draw_base()
        if args.compute == "background" or (args.compute == "screensaver" and self.fullscreen):
            self.compute.start()

    def display(self):
        if self.fullscreen:
            return pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        return pygame.display.set_mode(self.window_size, pygame.RESIZABLE)

    def text(self, value, x, y, size=13, color=TEXT, align="left"):
        key = (value, size, color)
        if key not in self.text_cache:
            if len(self.text_cache) > 256:
                self.text_cache.clear()
            self.text_cache[key] = self.fonts[size].render(value, True, color)
        image = self.text_cache[key]
        if align == "right":
            x -= image.get_width()
        self.canvas.blit(image, (x, y))

    def frame(self, rect, caption=None, color="#34536a"):
        box = pygame.Rect(rect)
        pygame.draw.rect(self.canvas, "#0b1725", box, border_radius=5)
        pygame.draw.rect(self.canvas, color, box, 1, border_radius=5)
        if caption:
            self.text(caption, box.x + 8, box.y + 6, 10, color)

    def draw_base(self):
        x, y = np.meshgrid(np.linspace(-1, 1, SIZE[0]), np.linspace(-1, 1, SIZE[1]), indexing="ij")
        light = np.exp(-2.6*x*x - 3.0*y*y)
        noise = self.rng.normal(0, 0.65, x.shape)
        gradient = np.stack([np.clip(base + gain*light + noise, 0, 255)
                             for base, gain in ((6, 4), (10, 7), (17, 12))], axis=2)
        self.base.blit(pygame.surfarray.make_surface(gradient.astype(np.uint8)), (0, 0))
        for column in range(0, SIZE[0], 38):
            pygame.draw.line(self.base, GRID, (column, 0), (column, SIZE[1]))
        for row in range(0, SIZE[1], 38):
            pygame.draw.line(self.base, GRID, (0, row), (SIZE[0], row))

    def header(self, t):
        self.frame((35, 35, 300, 196))
        brand_mark(self.canvas, 45, 50, 64)
        self.text("Open SETI Atlas", 120, 55, 19, "#FFE9DE")
        self.text("AI-2027 Edition", 120, 86, 13, "#FF9A83")
        pygame.draw.line(self.canvas, "#325064", (47, 120), (323, 120))
        telemetry = (
            ("TELESCOPE:", "FAST 500m (Guizhou)"),
            ("TARGET:", "Kepler-186 Region"),
            ("RA:", '19h 50m 47.3s | DEC: +08° 52\' 06"'),
            ("FREQ:", "1420.40575 MHz (Hydrogen Line)"),
            ("BASEBAND:", "2.5 MHz | POLARIZATION: DUAL"),
        )
        for i, (name, value) in enumerate(telemetry):
            y = 131 + i*18
            self.text(name, 47, y, 11, "#89b2c5")
            self.text(value, 53 + self.fonts[11].size(name)[0], y, 11)
        self.frame((973, 35, 336, 131))
        engine = (
            ("AI ENGINE:", "CNN-RFI v4.2 + AUTOENCODER v3"),
            ("INFERENCE HARDWARE:", f"GPU / NPU-0 [{84+round(2*math.sin(t/2))}% LOAD]"),
            ("PROCESSING RATE:", f"{42.8+0.6*math.sin(t):.1f} TFLOPS"),
            ("BATCH SIZE:", f"512 | LATENCY: {2.4+0.2*math.sin(t/2):.1f} ms"),
            ("FEDERATED LEARNING:", "LOCAL GRADIENTS SYNCED"),
            ("FALSE ALARM REJECTION (RFI):", "99.98%"),
        )
        for i, (name, value) in enumerate(engine):
            y = 46 + i*18
            self.text(name, 985, y, 11, "#89b2c5")
            self.text(value, 992 + self.fonts[11].size(name)[0], y, 11)
        self.text("OPEN SETI ATLAS  ·  TELEMETRY SIMULATION", 364, 47, 10, "#7596aa")

    def amplitudes(self, t):
        times = t - SPAN * (1 - self.z)
        fine_noise = np.square(np.sin(103*self.f + times*9)) * 0.035
        surface = 0.04 + fine_noise + 0.08*np.square(np.sin(20*self.f - times*3))
        for center, strength, phase in self.spectral_ridges:
            ridge = center + 0.035 * np.sin(times*1.6 + phase)
            shape = np.exp(-((self.f-ridge)/0.063)**2)
            pulse = np.square(np.sin(times*2.7 + phase))**3
            surface += shape * (strength*0.52 + strength*1.05*pulse)
        for event in self.signals:
            age = times - event.time
            if event.kind == "rfi":
                surface += 1.86*np.exp(-(age/2.0)**2 - ((self.f-event.frequency-0.18*age)/0.054)**2)
            else:
                surface += 2.85*np.exp(-(age/0.55)**2 - ((self.f-event.frequency)/0.065)**2)
        return surface

    @staticmethod
    def project(f, z, value=0):
        """Map the frequency/time plane to a skewed, oblique projection."""
        u = (f + 1) / 2
        x = (552 - 335*z) + u*(586 + 55*z) - value*2
        y = (265 + 206*z) + u*(85 + 89*z) - value*(35 + 18*z)
        return x, y

    def cage(self):
        ink = "#2b495d"
        for level in np.linspace(0, 2.9, 6):
            points = [self.project(-1, 1, level), self.project(-1, 0, level), self.project(1, 0, level)]
            pygame.draw.aalines(self.canvas, ink, False, points)
        for f, z in [*((f, 0) for f in np.linspace(-1, 1, 13)),
                     *((-1, z) for z in np.linspace(0, 1, 10))]:
            pygame.draw.aaline(self.canvas, ink, self.project(f, z), self.project(f, z, 2.9))
        for f in np.linspace(-1, 1, 16):
            x, y = self.project(f, 1)
            pygame.draw.aaline(self.canvas, "#56788b", (x-6, y+5), (x+5, y-4))
        for depth in np.linspace(0, 1, 12):
            x, y = self.project(1, depth)
            pygame.draw.aaline(self.canvas, "#56788b", (x-6, y-2), (x+6, y+3))

    def mesh(self, t):
        self.cage()
        amplitude = self.amplitudes(t)
        x, y = self.project(self.f, self.z, amplitude)
        vertices = np.stack((x, y), axis=-1).astype(int).tolist()
        tone = np.clip(amplitude / 2.45 * (len(COLORS) - 1), 0, len(COLORS) - 1)
        rgb = np.stack([np.interp(tone, np.arange(len(COLORS)), COLORS[:, i]) for i in range(3)], axis=-1)
        averaged = (rgb[1:, :-1] + rgb[:-1, 1:]) * 0.5
        fills = (averaged*0.37).astype(np.uint8).tolist()
        wires = np.clip(averaged*0.68 + (11, 25, 30), 0, 255).astype(np.uint8).tolist()
        for row, (back, front) in enumerate(zip(vertices, vertices[1:])):
            for col in range(len(front) - 1):
                poly = (back[col], back[col+1], front[col+1], front[col])
                pygame.draw.polygon(self.canvas, fills[row][col], poly)
                pygame.draw.line(self.canvas, wires[row][col], front[col], front[col+1])
                pygame.draw.line(self.canvas, wires[row][col], back[col], front[col])
        self.text("TIME", 225, 490, 10, DIM)
        self.text("FREQUENCY  ·  1420.40575 MHz", 721, 648, 10, DIM)

    def reticle(self, center, size, color, rings=False):
        px, py = center
        pulse = 0.84 + 0.16 * math.sin(4 * self.elapsed)
        tint = pygame.Surface((size, size), pygame.SRCALPHA)
        tint.fill((*pygame.Color(color)[:3], int(27*pulse)))
        self.canvas.blit(tint, (px-size//2, py-size//2))
        rect = pygame.Rect(px-size//2, py-size//2, size, size)
        pygame.draw.rect(self.canvas, color, rect, 1)
        for dx in (-1, 1):
            for dy in (-1, 1):
                corner = (px + dx*(size//2+4), py + dy*(size//2+4))
                pygame.draw.lines(self.canvas, color, False, [
                    (corner[0]-dx*22, corner[1]), corner, (corner[0], corner[1]-dy*22),
                ], 2)
        if rings:
            for radius in (13, 26, 34):
                pygame.draw.circle(self.canvas, color, center, radius, 1)
            for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                pygame.draw.line(self.canvas, color, (px+dx*38, py+dy*38), (px+dx*48, py+dy*48))

    def callouts(self, t):
        for kind, color in (("rfi", RED), ("anomaly", GOLD)):
            event = next((e for e in reversed(self.signals) if e.kind == kind and 0 <= t-e.time < SPAN), None)
            if event is None:
                continue
            depth = 1 - (t-event.time)/SPAN
            baseline = 2.36 if kind == "anomaly" else 2.55
            center = tuple(map(int, self.project(event.frequency, depth, baseline)))
            if kind == "rfi":
                # Follow the same drift law as the rendered signal.
                samples = np.linspace(-2.15, 2.15, 24)
                track = [self.project(event.frequency + 0.18*a, depth + a/SPAN,
                                      2.12*np.exp(-(a/2.0)**2))
                         for a in samples if 0 <= depth + a/SPAN <= 1]
                for a, b in zip(track[::2], track[1::2]):
                    pygame.draw.aaline(self.canvas, color, a, b)
                message = "[RFI: STARLINK SATELLITE - 99.4% CONFIDENCE - IGNORED]"
                label = (570, 198)
                self.reticle(center, 108, color)
            else:
                message = "[ANOMALY CANDIDATE - SCORE: 0.962 - LOGGED & BUFFERED]"
                label = (760, 313)
                self.reticle(center, 126, color, rings=True)
            w = self.fonts[11].size(message)[0] + 14
            lead = (label[0] + 96, label[1] + 27)
            px, py = center
            tip = (px, py - (57 if kind == "rfi" else 66))
            pygame.draw.aalines(self.canvas, color, False, [tip, (lead[0]-22, lead[1]+13), lead])
            self.frame((*label, w, 24), color=color)
            self.text(message, label[0]+7, label[1]+5, 11, color)

    def panel_area(self, x, y, height, guides=True):
        self.frame((x, y, 133, height))
        x, y, w, h = x+2, y+2, 129, height-4
        if guides:
            for i in range(1, 5):
                yy = y + i*h//5
                pygame.draw.line(self.canvas, GRID, (x, yy), (x+w, yy))
            for i in range(1, 6):
                xx = x + i*w//6
                pygame.draw.line(self.canvas, GRID, (xx, y), (xx, y+h))
        return x, y, w, h

    def diagnostics(self, t):
        x, y, w, h = self.panel_area(35, 345, 76)
        s = np.linspace(0, 1, 180)
        pulse = np.exp(-((s-0.53 - 0.025*np.sin(t))/0.015)**2)
        wave = np.sin(s*220+t*10)*0.07 + np.cos(s*371-t*7)*0.07 + pulse*0.50
        points = np.c_[x+s*w, y+h*0.65-wave*h].tolist()
        pygame.draw.aalines(self.canvas, "#68c5d8", False, points)

        x, y, w, h = self.panel_area(35, 431, 76)
        self.histogram(x, y, w, h, t, "#69a9ca", 0.26)
        x, y, w, h = self.panel_area(35, 517, 133, guides=False)
        self.canvas.blit(self.nebula, (x, y))
        for sx, sy, light, size in self.star_data:
            intensity = int(55 + light*175)
            pygame.draw.circle(self.canvas, (intensity//2, intensity*3//4, intensity),
                               (x+int(sx*w), y+int(sy*h)), 1+int(size>0.97))
        for i in (1, 2):
            pygame.draw.line(self.canvas, "#254a60", (x+i*w//3, y), (x+i*w//3, y+h))
            pygame.draw.line(self.canvas, "#254a60", (x, y+i*h//3), (x+w, y+i*h//3))
        self.cross(x+w//2, y+h//2, GOLD)

        x, y, w, h = self.panel_area(1176, 345, 76)
        fft = 0.14 + 0.04*np.sin(s*235-t*9) + 0.03*np.cos(s*377)
        for center, strength in ((0.34, 0.47), (0.66, 0.35), (0.85, 0.46)):
            fft += strength*np.exp(-((s-center)/0.011)**2)
        pygame.draw.aalines(self.canvas, "#68c5d8", False, np.c_[x+s*w, y+h-fft*h].tolist())

        x, y, w, h = self.panel_area(1176, 431, 76)
        self.histogram(x, y, w, h, t, "#78cdb0", 0.30)
        x, y, w, h = self.panel_area(1176, 517, 133, guides=False)
        heat_y, heat_x = np.indices(self.heat.shape)
        pulse = np.exp(-((heat_y-6.1)**2+(heat_x-(14+0.6*np.sin(t)))**2)/4.3)
        second = 0.68*np.exp(-((heat_y-10)**2+(heat_x-9)**2)/5.5)
        third = 0.70*np.exp(-((heat_y-2.0)**2+(heat_x-17)**2)/6.7)
        indices = np.rint(np.clip(self.heat+pulse+second+third, 0, 1.0)*255).astype(np.int32)
        pixels = pygame.surfarray.make_surface(self.heat_palette[indices].transpose(1, 0, 2))
        self.canvas.blit(pygame.transform.smoothscale(pixels, (w,h)), (x,y))
        self.cross(x+87, y+52, GOLD, 6)
        self.cross(x+43, y+102, GOLD, 6)
        self.cross(x+112, y+110, CYAN, 5)

    def histogram(self, x, y, w, h, t, color, center):
        positions = np.linspace(0, 1, 56)
        core = np.exp(-((positions-center)/0.09)**2)
        tail = 0.31*np.exp(-np.maximum(0, positions-center)*4)
        heights = h * np.clip((core+tail) * (0.73+0.1*np.cos(positions*135+t*3)), 0, 1)
        for i, height in enumerate(heights):
            bar = int(height)
            pygame.draw.line(self.canvas, color, (x+i*w//56, y+h-1), (x+i*w//56, y+h-1-bar))

    def cross(self, x, y, color, radius=8):
        pygame.draw.aaline(self.canvas, color, (x-radius,y), (x+radius,y))
        pygame.draw.aaline(self.canvas, color, (x,y-radius), (x,y+radius))
        pygame.draw.circle(self.canvas, color, (x,y), max(2, radius//2), 1)

    def footer(self, t):
        count = 4128 + int((t-self.unit_start)*40)
        if count > TOTAL:
            self.unit_start = t
            self.anomalies = 1
            count = 4128
        pygame.draw.rect(self.canvas, "#0c1826", (0, 670, 1344, 86))
        pygame.draw.line(self.canvas, "#36566c", (0,670), (1344,670))
        self.text(f"WORKUNIT PROGRESS: {100*count/TOTAL:.1f}% [{count:,} of {TOTAL:,} TENSORS]", 35, 677, 11)
        bar = pygame.Rect(35, 699, 1274, 14)
        pygame.draw.rect(self.canvas, "#152b3f", bar, border_radius=3)
        pygame.draw.rect(self.canvas, "#658eaa", bar, 1, border_radius=3)
        filled = int((bar.w-4)*count/TOTAL)
        self.canvas.blit(self.progress_gradient, (bar.x+2, bar.y+2), (0, 0, filled, 10))
        pygame.draw.circle(self.canvas, GREEN, (40, 738), 4)
        self.text("FEDERATED LEARNING SYNC:", 51, 731, 11, "#89b2c5")
        self.text("ACTIVE [WAITING UPLINK]", 218, 731, 11, GREEN)
        pygame.draw.circle(self.canvas, RED, (414, 738), 4)
        self.text(f"ANOMALIES DETECTED THIS UNIT: {self.anomalies}", 425, 731, 11)
        self.text("USER: Cosmos_Volunteer_99 | RANK: #1,248 GLOBAL", 1308, 731, 11, align="right")
        state = self.compute
        queue_status = f" · QUEUE {state.done}/{state.total} COMPLETE" if state.total else ""
        self.text(f"ACTUAL ATLAS WORKER: {state.status}{queue_status}"[:80], 740, 678, 10, GOLD)
        self.text("SPACE ANOMALY  ·  R SWEEP  ·  F11 FULLSCREEN  ·  C WORKER  ·  ESC EXIT",
                  1309, 716, 9, DIM, align="right")

    def add_signal(self, kind, manual=False):
        age = 1.4 if kind=="anomaly" else 3.3
        f = float(self.rng.uniform(0.35,0.73) if kind=="anomaly" else self.rng.uniform(-0.49,-0.20))
        self.signals.append(Signal(self.elapsed-age, f, kind))
        if manual and kind=="anomaly":
            self.anomalies+=1

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self.screen = self.display()
        if self.args.compute == "screensaver":
            if self.fullscreen:
                self.compute.start()
            else:
                self.compute.stop()

    def run(self):
        visible = True
        while visible:
            elapsed = self.clock.tick(self.args.fps)/1000.0
            self.elapsed += min(elapsed, 0.25)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    visible=False
                elif event.type==pygame.KEYDOWN:
                    if event.key==pygame.K_ESCAPE:
                        visible=False
                    elif event.key==pygame.K_SPACE:
                        self.add_signal("anomaly",True)
                    elif event.key==pygame.K_r:
                        self.add_signal("rfi",True)
                    elif event.key==pygame.K_F11:
                        self.toggle_fullscreen()
                    elif event.key==pygame.K_c:
                        if self.compute.process:
                            self.compute.stop()
                        elif self.args.compute=="background" or self.fullscreen:
                            self.compute.start()
                elif event.type == pygame.VIDEORESIZE and not self.fullscreen:
                    self.window_size = event.size
            for kind in ("rfi","anomaly"):
                if not any(event.kind==kind and self.elapsed-event.time<SPAN-0.5 for event in self.signals):
                    self.add_signal(kind)
            self.signals = [event for event in self.signals if self.elapsed-event.time<SPAN+2]
            self.compute.update(self.elapsed)
            self.canvas.blit(self.base,(0,0))
            self.mesh(self.elapsed)
            self.header(self.elapsed)
            self.diagnostics(self.elapsed)
            self.callouts(self.elapsed)
            self.footer(self.elapsed)
            w,h=self.screen.get_size()
            scale=min(w/SIZE[0],h/SIZE[1])
            target=(max(1,int(SIZE[0]*scale)),max(1,int(SIZE[1]*scale)))
            self.screen.fill(BG)
            scaled=self.canvas if target==SIZE else pygame.transform.scale(self.canvas,target)
            self.screen.blit(scaled,((w-target[0])//2,(h-target[1])//2))
            pygame.display.flip()
            if self.args.duration and self.elapsed>=self.args.duration:
                visible=False
        if self.args.compute=="screensaver":
            self.compute.stop()


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--settings", type=Path, help="Optional visualizer JSON with CLI option names")
    parser.add_argument("--compute-profile", type=Path, help="Use the same compute profile as the native app")
    parser.add_argument("--screensaver", action="store_true", help="Start in full screen")
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--mesh", type=int, default=72)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--duration", type=float, default=0, help="Exit after N seconds, useful for a smoke test")
    parser.add_argument("--compute", choices=("off","background","screensaver"), default="off")
    parser.add_argument("--task", choices=("run","ml-score","review"), default="run")
    parser.add_argument("--queue", type=Path)
    parser.add_argument("--rfi", type=Path)
    parser.add_argument("--anomaly", type=Path)
    parser.add_argument("--llm-model", default="qwen3.5:0.8b")
    parser.add_argument("--provider", choices=("ollama","openai-compatible"), default="ollama")
    parser.add_argument("--endpoint")
    parser.add_argument("--prompt", type=Path)
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--duty", type=int, default=50)
    parser.add_argument("--device", choices=("cpu","cuda","auto"), default="cpu")
    peek = argparse.ArgumentParser(add_help=False)
    peek.add_argument("--settings", type=Path)
    preliminary, _ = peek.parse_known_args()
    defaults = []
    if preliminary.settings:
        try:
            profile = json.loads(preliminary.settings.read_text())
            options = {action.dest: action for action in parser._actions if action.dest not in ("help","settings")}
            for key, value in profile.items():
                action = options[key]
                if isinstance(value, bool):
                    if not isinstance(action, argparse._StoreTrueAction):
                        raise ValueError(f"{key} does not accept a boolean")
                    if value:
                        defaults.append(action.option_strings[0])
                elif value is not None:
                    if not isinstance(value, (str, int, float)):
                        raise ValueError(f"Invalid value for {key}")
                    defaults.extend((action.option_strings[0],str(value)))
        except (OSError,ValueError,KeyError,AttributeError) as error:
            parser.error(f"Cannot load profile: {error}")
    import sys
    args=parser.parse_args([*defaults,*sys.argv[1:]])
    if not (8<=args.fps<=60 and 24<=args.mesh<=120 and args.width>=640 and args.height>=360
            and args.duration>=0 and min(args.jobs,args.threads,args.batch_size)>0 and 1<=args.duty<=100):
        parser.error("Invalid FPS, mesh, screen size or compute budget.")
    if args.compute!="off":
        if not args.queue or not (args.queue/"manifest.json").is_file():
            parser.error("An existing Atlas --queue is required when computation is enabled.")
        if args.compute_profile and not args.compute_profile.is_file():
            parser.error("The compute profile file does not exist.")
        if args.task=="ml-score" and not (args.compute_profile or args.rfi or args.anomaly):
            parser.error("ml-score requires --rfi, --anomaly, or both.")
    return args


def main():
    args=parse_args()
    pygame.init()
    pygame.display.set_caption("Open SETI Atlas · AI-2027 Edition")
    icon = pygame.Surface((96, 96), pygame.SRCALPHA)
    pygame.draw.rect(icon, "#401A2C", (2, 2, 92, 92), border_radius=20)
    brand_mark(icon, 8, 8, 80)
    pygame.display.set_icon(icon)
    try:
        HUD(args).run()
    finally:
        pygame.quit()


if __name__=="__main__":
    main()
