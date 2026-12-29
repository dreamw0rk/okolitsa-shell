"""A session-scoped focus timer. Only restore DND when this timer enabled it."""
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from okolitsa_i18n import tr

UNIT = "okolitsa-focus.service"


def state_file():
    return Path(os.environ["XDG_RUNTIME_DIR"]) / "okolitsa-focus.json"


def supported():
    return bool(os.getenv("XDG_RUNTIME_DIR") and shutil.which("niti") and
                shutil.which("systemd-run") and shutil.which("systemctl"))


def remaining():
    if not os.getenv("XDG_RUNTIME_DIR"):
        return 0
    try:
        data = json.loads(state_file().read_text())
        # Only look up our own unit. A stale marker must not block a new timer.
        if isinstance(data, dict) and isinstance(data.get("until"), int) and subprocess.run(
            ["systemctl", "--user", "is-active", "--quiet", UNIT],
            timeout=2, stderr=subprocess.DEVNULL).returncode == 0:
            return max(1, (data["until"] - int(time.time()) + 59)//60)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return 0


def active():
    return remaining() > 0


def dnd(action):
    result = subprocess.check_output(["niti", "--dnd", action], text=True,
                                     timeout=4, stderr=subprocess.DEVNULL).strip()
    if result not in ("on", "off"):
        raise ValueError("Niti DND status unavailable")
    return result


def announce(message):
    try:
        subprocess.run(["notify-send", "-a", tr("Околица"), message], timeout=3,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        pass


def worker(minutes, stop):
    """The worker runs in its own user unit, independently of the two menus."""
    state = state_file()
    previous = dnd("status")
    changed = False
    try:
        if previous == "off":
            changed = True
            if dnd("on") != "on":
                raise ValueError("Niti did not enable DND")
        until = int(time.time()) + minutes * 60
        with tempfile.NamedTemporaryFile(mode="w", dir=state.parent, delete=False) as tmp:
            json.dump({"until":until, "minutes":minutes, "pid":os.getpid()}, tmp)
        os.replace(tmp.name, state)
        while not stop.wait(max(0, min(8, until-time.time()))):
            if time.time() >= until:
                break
            # Respect a manual change in quick settings.
            if dnd("status") != "on":
                changed = False
                break
    finally:
        state.unlink(missing_ok=True)
        if changed and dnd("status") == "on":
            dnd("off")
    announce(tr("Фокус завершён"))


def change(value):
    if value == "stop":
        subprocess.run(["systemctl", "--user", "stop", UNIT], check=True, timeout=10)
        return
    if not value.isascii() or not value.isdecimal() or not 1 <= int(value) <= 180:
        raise ValueError("Focus duration must be 1–180 minutes")
    if active():
        raise ValueError(tr("Фокус уже включён"))
    state_file().unlink(missing_ok=True)
    subprocess.run(["systemd-run", "--user", "--quiet", "--collect", "--unit="+UNIT,
                    "--service-type=exec", "--property=PartOf=graphical-session.target",
                    sys.executable, "-I", "-B", str(Path(__file__).resolve()), value],
                   check=True, timeout=8)
    for _ in range(60):
        if state_file().is_file():
            return
        time.sleep(.1)
    raise ValueError(tr("Не удалось включить фокус"))


if __name__ == "__main__":
    if len(sys.argv)!=2 or not sys.argv[1].isdecimal() or not 1 <= int(sys.argv[1]) <= 180:
        sys.exit(2)
    stopped = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stopped.set())
    signal.signal(signal.SIGINT, lambda *_: stopped.set())
    worker(int(sys.argv[1]), stopped)
