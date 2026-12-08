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

SIZE = (1600, 900)
BG, GRID, CYAN = "#070B14", "#122238", "#00E5FF"
TEXT, DIM, GOLD, RED, GREEN = "#D8E6F3", "#658BA6", "#F5C542", "#FF3B30", "#48E597"
COLORS = np.array([(12, 31, 74), (13, 118, 190), (0, 226, 243), (30, 218, 112),
                   (236, 234, 63), (255, 110, 30), (255, 51, 42)])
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

class HUD:
    def __init__(self, args):
        self.args = args
        self.fullscreen = args.screensaver
        self.window_size = (args.width, args.height)
        self.screen = self.display()
        self.canvas = pygame.Surface(SIZE).convert()
        self.base = self.canvas.copy()
        self.base.fill(BG)
        self.fonts = make_fonts((10, 11, 12, 13, 14, 16, 20, 42))
        self.text_cache = {}
        self.rng = np.random.default_rng(2027)
        self.f = np.linspace(-1, 1, args.mesh)[None, :]
        self.z = np.linspace(0, 1, max(17, args.mesh // 2))[:, None]
        self.star_data = self.rng.random((95, 4))
        sky_x, sky_y = np.meshgrid(np.linspace(-1, 1, 209), np.linspace(-1, 1, 82), indexing="ij")
        cloud = 0.55*np.exp(-((sky_x-0.18)/0.38)**2-((sky_y+0.12)/0.62)**2)
        cloud += 0.42*np.exp(-((sky_x+0.27)/0.5)**2-((sky_y-0.2)/0.34)**2)
        cloud *= 0.8 + 0.2*np.sin(23*sky_x + 19*sky_y)
        self.nebula = pygame.surfarray.make_surface(np.stack(
            [np.clip(base + cloud*gain, 0, 255) for base, gain in ((10, 25), (20, 42), (35, 83))], axis=2
        ).astype(np.uint8))
        self.heat = self.rng.random((12, 21)) * 0.13
        self.signals = [Signal(-4.2, -0.41, "rfi"), Signal(-1.6, 0.34, "anomaly")]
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

    def frame(self, rect, caption=None, color=CYAN):
        x, y, w, h = rect
        d = 9
        corners = [(x+d,y), (x+w-d,y), (x+w,y+d), (x+w,y+h-d),
                   (x+w-d,y+h), (x+d,y+h), (x,y+h-d), (x,y+d)]
        pygame.draw.polygon(self.canvas, "#0A1423", corners)
        pygame.draw.lines(self.canvas, color, True, corners, 1)
        if caption:
            self.text(caption, x+12, y+7, 11, color)
            pygame.draw.line(self.canvas, GRID, (x+10, y+24), (x+w-10, y+24))

    def draw_base(self):
        for x in range(-800, 2500, 90):
            pygame.draw.line(self.base, GRID, (800, 180), (x, 900))
        for ratio in np.linspace(0, 1, 20) ** 2:
            y = int(180 + 720 * ratio)
            pygame.draw.line(self.base, GRID, (0, y), (1600, y))
        points = self.rng.integers((10, 20), (1590, 780), size=(220, 2))
        for x,y in points:
            pygame.draw.circle(self.base, "#152D43", (int(x),int(y)), 1)

    def header(self, t):
        pygame.draw.arc(self.canvas, GOLD, (40, 35, 57, 55), 3.55, 5.85, 3)
        pygame.draw.line(self.canvas, CYAN, (65, 81), (88, 42), 2)
        pygame.draw.circle(self.canvas, GOLD, (92, 37), 3)
        pygame.draw.lines(self.canvas, CYAN, False, [(66,81), (66,94), (99,94)], 2)
        self.text("SETI@home", 109, 23, 42)
        self.text("AI-2027 Edition", 112, 77, 20, GOLD)
        self.text("OPEN SETI ATLAS  ·  SIMULATION", 502, 53, 12, CYAN)
        self.frame((37, 112, 538, 130))
        telemetry = (
            "TELESCOPE: FAST 500m (Guizhou)", "TARGET: Kepler-186 Region",
            "RA: 19h 50m 47.3s | DEC: +08° 52' 06\"",
            "FREQ: 1420.40575 MHz (Hydrogen Line)", "BASEBAND: 2.5 MHz | POLARIZATION: DUAL",
        )
        for i, line in enumerate(telemetry):
            self.text(line, 54, 124+i*20, 14)
        self.frame((990, 37, 572, 155))
        engine = (
            "AI ENGINE: CNN-RFI v4.2 + AUTOENCODER v3",
            f"INFERENCE HARDWARE: GPU / NPU-0 [{84+round(2*math.sin(t/2))}% LOAD]",
            f"PROCESSING RATE: {42.8+0.6*math.sin(t):.1f} TFLOPS",
            f"BATCH SIZE: 512 | LATENCY: {2.4+0.2*math.sin(t/2):.1f} ms",
            "FEDERATED LEARNING: LOCAL GRADIENTS SYNCED",
            "FALSE ALARM REJECTION (RFI): 99.98%",
        )
        for i, line in enumerate(engine):
            self.text(line, 1008, 49+i*21, 14, CYAN if i == 0 else TEXT)

    def amplitudes(self, t):
        times = t - SPAN * (1 - self.z)
        a = 0.14 + 0.23 * np.square(np.sin(28*self.f + times*4) * np.cos(14*self.f-times*3))
        a += 0.28 * np.exp(-((self.f-0.64)/0.07)**2) * np.square(np.cos(times*2))
        a += 0.18 * np.square(np.sin(self.f*106 + times*18))
        for event in self.signals:
            age = times - event.time
            if event.kind == "rfi":
                a += 2.2 * np.exp(-(age/2.0)**2 - ((self.f-event.frequency-0.12*age)/0.039)**2)
            else:
                a += 2.95 * np.exp(-(age/0.55)**2 - ((self.f-event.frequency)/0.058)**2)
        return a

    @staticmethod
    def project(f, z, value=0):
        return 800 + f*(271 + 232*z) + 32*(1-z), 276 + 463*(z**1.25) - value*(32+24*z)

    def mesh(self, t):
        amplitude = self.amplitudes(t)
        x, y = self.project(self.f, self.z, amplitude)
        vertices = np.stack(np.broadcast_arrays(x, y), axis=-1).astype(int).tolist()
        tone = np.clip(amplitude / 2.7 * (len(COLORS)-1),0,len(COLORS)-1)
        rgb = np.stack([np.interp(tone, np.arange(len(COLORS)), COLORS[:,i]) for i in range(3)],axis=-1).astype(int).tolist()
        for row in range(len(vertices)-1):
            back, front = vertices[row], vertices[row+1]
            for col in range(len(front)-1):
                poly = (back[col], back[col+1], front[col+1], front[col])
                color = rgb[row+1][col]
                pygame.draw.polygon(self.canvas, tuple(int(c*0.23) for c in color), poly)
                pygame.draw.line(self.canvas, color, front[col], front[col+1])
                pygame.draw.line(self.canvas, color, back[col], front[col])
        pygame.draw.lines(self.canvas, CYAN, False, [(560, 263), (842, 263), (1080, 263)])
        self.text("TIME  /  OLDER", 563, 244, 11, DIM)
        self.text("1420.40575 MHz  ·  FREQUENCY", 660, 760, 12, CYAN)
        for f in np.linspace(-1, 1, 9):
            px, py = self.project(f, 1)
            pygame.draw.line(self.canvas, DIM, (px,py), (px,py+7))

    def callouts(self, t):
        for kind, color in (("rfi", RED), ("anomaly", GOLD)):
            event = next((e for e in reversed(self.signals) if e.kind == kind and 0 <= t-e.time < SPAN), None)
            if event is None:
                continue
            depth = 1-(t-event.time)/SPAN
            at = self.project(event.frequency, depth, 2.4 if kind=="anomaly" else 1.8)
            px, py = map(int, at)
            box = pygame.Rect(px-34, py-31, 68, 64)
            pygame.draw.rect(self.canvas, color, box, 2)
            if kind == "anomaly":
                pygame.draw.line(self.canvas, color, (px-19,py), (px+19,py))
                pygame.draw.line(self.canvas, color, (px,py-19), (px,py+19))
                message = "[ANOMALY CANDIDATE - SCORE: 0.962 - LOGGED & BUFFERED]"
                label = (825, 693)
            else:
                message = "[RFI: STARLINK SATELLITE - 99.4% CONFIDENCE - IGNORED]"
                label = (325, 471)
            w = self.fonts[11].size(message)[0]+18
            lead = (label[0]+w//3, label[1]+13)
            pygame.draw.lines(self.canvas,color,False,[(px,py),(lead[0],py),lead])
            self.frame((*label,w,27), color=color)
            self.text(message,label[0]+9,label[1]+7,11,color)

    def panel_area(self, x, y, name):
        self.frame((x,y,231,127),name,color="#317893")
        return x+11,y+34,209,82

    def diagnostics(self, t):
        x,y,w,h = self.panel_area(37, 288, "01  SIGNAL WAVEFORM")
        s = np.linspace(0, 1, 140)
        data = np.sin(s*86+t*5) * (0.32+0.4*np.square(np.sin(s*21+t*2))) * h/2.4
        pygame.draw.line(self.canvas,GRID,(x,y+h//2),(x+w,y+h//2))
        pygame.draw.lines(self.canvas,CYAN,False,np.c_[x+s*w,y+h/2+data].astype(int).tolist())
        x,y,w,h = self.panel_area(37, 433, "02  BAND OCCUPANCY")
        for i in range(7):
            length = int(w*(0.25+0.65*np.square(np.sin(i*1.6+t*0.24))))
            pygame.draw.line(self.canvas, GRID, (x,y+i*11+3),(x+w,y+i*11+3),5)
            pygame.draw.line(self.canvas, CYAN if i!=4 else GOLD, (x,y+i*11+3),(x+length,y+i*11+3),5)
        x,y,w,h = self.panel_area(37, 578, "03  KEPLER-186 SKY FIELD")
        self.canvas.blit(self.nebula, (x, y))
        for sx,sy,light,size in self.star_data:
            intensity = int(55 + light*175)
            pygame.draw.circle(self.canvas, (intensity//2,intensity*3//4,intensity),
                               (x+int(sx*w),y+int(sy*h)), 1+int(size>0.95))
        for radius in (13,23,32):
            pygame.draw.circle(self.canvas,"#17374B",(x+w//2,y+h//2),radius,1)
        self.cross(x+w//2,y+h//2,GOLD)
        x,y,w,h = self.panel_area(1332, 288, "04  FFT POWER SPECTRUM")
        power = self.amplitudes(t)[-1]
        points = np.c_[x+np.linspace(0,w,len(power)),y+h-np.minimum(power,3)*h/3].astype(int)
        pygame.draw.lines(self.canvas,CYAN,False,points.tolist(),2)
        x,y,w,h = self.panel_area(1332, 433, "05  FREQUENCY HISTOGRAM")
        for i,value in enumerate(np.array_split(power,24)):
            bar = int(np.minimum(1,np.mean(value)/2.5)*h)
            pygame.draw.rect(self.canvas,GOLD if bar>35 else CYAN,(x+i*8,y+h-bar,5,bar))
        x,y,w,h = self.panel_area(1332, 578, "06  AI LATENT SPACE")
        rr,cc=np.indices(self.heat.shape)
        pulse = np.exp(-((rr-7)**2+(cc-(13+math.sin(t)))**2)/10)
        second = 0.6*np.exp(-((rr-3)**2+(cc-5)**2)/5)
        values=np.clip(self.heat+pulse+second,0,1)
        for i,j in np.ndindex(values.shape):
            val=float(values[i,j])
            color=tuple(COLORS[min(len(COLORS)-1,int(val*6))])
            pygame.draw.rect(self.canvas,color,(x+j*9,y+i*6,8,5))
        self.cross(x+int(9*(13+math.sin(t)))+4,y+43,GOLD)
        self.cross(x+49,y+21,CYAN)

    def cross(self,x,y,color):
        pygame.draw.line(self.canvas,color,(x-8,y),(x+8,y))
        pygame.draw.line(self.canvas,color,(x,y-8),(x,y+8))
        pygame.draw.circle(self.canvas,color,(x,y),4,1)

    def footer(self,t):
        count=4128+int((t-self.unit_start)*40)
        if count>TOTAL:
            self.unit_start=t
            self.anomalies=1
            count=4128
        self.frame((36,788,1528,52))
        self.text(f"WORKUNIT PROGRESS: {100*count/TOTAL:.1f}% [{count:,} of {TOTAL:,} TENSORS]",53,795,14,CYAN)
        pygame.draw.rect(self.canvas,GRID,(54,818,1490,9))
        pygame.draw.rect(self.canvas,CYAN,(54,818,int(1490*count/TOTAL),9))
        pygame.draw.circle(self.canvas,GREEN,(49,863),4)
        self.text("FEDERATED LEARNING SYNC: ACTIVE [WAITING UPLINK]",61,856,11)
        pygame.draw.circle(self.canvas,RED,(438,863),4)
        self.text(f"ANOMALIES DETECTED THIS UNIT: {self.anomalies}",450,856,11)
        self.text("USER: Cosmos_Volunteer_99 | RANK: #1,248 GLOBAL",1551,856,11,align="right")
        state = self.compute
        queue_status = f" · QUEUE {state.done}/{state.total} COMPLETE" if state.total else ""
        self.text(f"ACTUAL ATLAS WORKER: {state.status}{queue_status}"[:105], 38, 879, 10, GOLD)
        self.text("SPACE  ANOMALY    R  SWEEP    F11  FULLSCREEN    C  WORKER    ESC  EXIT",1561,879,10,DIM,align="right")

    def add_signal(self, kind, manual=False):
        age = 1.4 if kind=="anomaly" else 3.3
        f = float(self.rng.uniform(-0.20,0.64) if kind=="anomaly" else self.rng.uniform(-0.64,-0.23))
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
    parser.add_argument("--settings", type=Path, help="Optional JSON profile with CLI option names")
    parser.add_argument("--screensaver", action="store_true", help="Start in full screen")
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--mesh", type=int, default=48)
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
        if args.task=="ml-score" and not (args.rfi or args.anomaly):
            parser.error("ml-score requires --rfi, --anomaly, or both.")
    return args


def main():
    args=parse_args()
    pygame.init()
    pygame.display.set_caption("Open SETI Atlas · AI-2027 Edition")
    try:
        HUD(args).run()
    finally:
        pygame.quit()


if __name__=="__main__":
    main()
