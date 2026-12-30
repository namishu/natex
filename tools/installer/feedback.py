"""Terminal feedback for the single-file installer. Plain output in logs."""
from contextlib import contextmanager
from itertools import cycle
import os
from pathlib import Path
import shutil
import sys
from threading import Event, Thread

INTERACTIVE = (sys.stdout.isatty() and not os.getenv("CI")
               and os.getenv("TERM") != "dumb" and os.getenv("NO_COLOR") is None)
UNICODE = (sys.stdout.encoding or "").lower().replace("-", "") == "utf8"
OK, WARN, FAIL = ("✓", "!", "✗") if UNICODE else ("OK", "!", "X")
DOT = " · " if UNICODE else " / "


def paint(text, code):
    return f"\033[{code}m{text}\033[0m" if INTERACTIVE else text


def title(version=None):
    return paint("natex", 1) + (" " + paint(version, 36) if version else "")


def location(path):
    home = Path.home()
    if sys.stdout.isatty() and path.is_relative_to(home):
        path = Path("~") / path.relative_to(home)
    return paint(str(path), 90)


def success(message):
    print("\n  " + paint(f"{OK} {message}", "1;32"), flush=True)


def warning(message):
    print("  " + paint(f"{WARN} {message}", 33))


def failure(message):
    print("\n  " + paint(f"{FAIL} {message}", "1;31"), file=sys.stderr)


class Progress:
    def __init__(self):
        self.detail = ""
        self.result = ""

    def transfer(self, size, total, elapsed):
        rate = size / max(elapsed, .001) / 1e6
        text = f"{size/1e6:.1f} MB"
        if total:
            ratio = min(size / total, 1)
            width = 12
            done = int(width * ratio)
            bar = ("━" * done + "─" * (width - done) if UNICODE
                   else "#" * done + "-" * (width - done))
            text = f"{int(100*ratio):3}% {bar} {size/1e6:.1f}/{total/1e6:.1f} MB"
        self.detail = f"  {text}  {rate:.1f} MB/s"

    def animate(self, label, stop):
        frames = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏" if UNICODE else "|/-\\"
        for frame in cycle(frames):
            width = max(1, shutil.get_terminal_size().columns - 6)
            text = (label + self.detail)[:width]
            print("\r\033[K  " + paint(frame, 36) + " " + text, end="", flush=True)
            if stop.wait(.09):
                break


@contextmanager
def step(label):
    progress = Progress()
    if INTERACTIVE:
        stop = Event()
        thread = Thread(target=progress.animate, args=(label, stop), daemon=True)
        thread.start()
    else:
        print(f"  {label}...", flush=True)
    try:
        try:
            yield progress
        finally:
            if INTERACTIVE:
                stop.set()
                thread.join()
                print("\r\033[K", end="", flush=True)
    except BaseException:
        print(f"  {paint(FAIL, 31)} {label}", flush=True)
        raise
    else:
        if INTERACTIVE:
            print(f"  {paint(OK, 32)} {progress.result or label}", flush=True)
        elif progress.result:
            print(f"  {progress.result}", flush=True)
