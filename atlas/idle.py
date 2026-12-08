"""Schedule local work while a supported Linux screen saver is active."""

import os
import signal
import subprocess
import sys
import time

SCREENSAVERS = (
    ("org.freedesktop.ScreenSaver", "/ScreenSaver"),
    ("org.freedesktop.ScreenSaver", "/org/freedesktop/ScreenSaver"),
    ("org.gnome.ScreenSaver", "/org/gnome/ScreenSaver"),
    ("org.cinnamon.ScreenSaver", "/org/cinnamon/ScreenSaver"),
)


def read_active(destination, path):
    try:
        answer = subprocess.run(
            ["gdbus", "call", "--session", "--dest", destination, "--object-path", path,
             "--method", f"{destination}.GetActive"],
            text=True, capture_output=True, timeout=3,
        )
    except subprocess.TimeoutExpired as error:
        raise RuntimeError("The screen saver service did not respond.") from error
    if answer.returncode or answer.stdout.strip() not in ("(true,)", "(false,)"):
        raise RuntimeError("Screen saver state is unavailable.")
    return answer.stdout.strip() == "(true,)"


def locate():
    for destination, path in SCREENSAVERS:
        try:
            active = read_active(destination, path)
        except RuntimeError:
            continue
        return destination, path, active
    raise RuntimeError("No compatible screen saver service is available on this desktop session.")


def run(command, threads, interval):
    destination, path, _ = locate()
    worker = None
    paused = False
    started_this_session = False
    env = dict(os.environ, OPENBLAS_NUM_THREADS=str(threads), OMP_NUM_THREADS=str(threads),
               MKL_NUM_THREADS=str(threads))

    def control(action):
        try:
            os.killpg(worker.pid, action)
        except ProcessLookupError:
            pass

    def terminate(_signal, _frame):
        raise KeyboardInterrupt

    previous_handler = signal.signal(signal.SIGTERM, terminate)
    print(f"Watching {destination} for activity.", flush=True)
    try:
        while True:
            try:
                active = read_active(destination, path)
            except RuntimeError:
                active = False
            if worker and worker.poll() is not None:
                print(f"Idle worker exited with status {worker.returncode}.", flush=True)
                worker, paused = None, False
            if active:
                if worker and paused:
                    control(signal.SIGCONT)
                    paused, started_this_session = False, True
                    print("Idle worker resumed.", flush=True)
                elif worker is None and not started_this_session:
                    worker = subprocess.Popen([sys.executable, "-u", "-m", "atlas", *command],
                                              env=env, start_new_session=True)
                    started_this_session = True
                    print("Idle worker started.", flush=True)
            else:
                started_this_session = False
                if worker and not paused:
                    control(signal.SIGSTOP)
                    paused = True
                    print("Idle worker paused.", flush=True)
            time.sleep(interval)
    finally:
        signal.signal(signal.SIGTERM, previous_handler)
        if worker and worker.poll() is None:
            control(signal.SIGTERM)
            if paused:
                control(signal.SIGCONT)
            try:
                worker.wait(timeout=5)
            except subprocess.TimeoutExpired:
                control(signal.SIGKILL)
                worker.wait()
