#!/usr/bin/env python3
"""Install or remove the optional Seni CSS under the greeter account only."""
from pathlib import Path
import argparse
import os
import pwd
import sys
import tempfile

start = b"\n/* BEGIN okolitsa-seni */\n"
end = b"/* END okolitsa-seni */\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("install", "remove", "check"))
    args = parser.parse_args()
    account = pwd.getpwnam("_greeter")
    if os.getuid() != account.pw_uid or os.geteuid() != account.pw_uid:
        sys.exit("Run as _greeter. See README.md")
    os.umask(0o077)
    config = Path(account.pw_dir) / ".config/gtk-4.0"
    config.mkdir(parents=True, exist_ok=True)
    css = config / "gtk.css"
    backup = config / "gtk.css.before-okolitsa"
    if any(p.is_symlink() for p in (config.parent, config, css, backup)):
        sys.exit("Unexpected symlink")
    raw = css.read_bytes() if css.is_file() else b""
    original = raw
    if start in raw or end in raw:
        if raw.count(start) != 1 or raw.count(end) != 1 or raw.index(start) > raw.index(end):
            sys.exit("Incomplete managed block")
        original = raw.split(start)[0] + raw.split(end)[1]
    if args.action == "install":
        payload = sys.stdin.buffer.read(32769)
        if not payload.strip() or len(payload) > 32768 or start in payload or end in payload:
            sys.exit("Pass seni-login.css on stdin")
        if b"@import" in payload.lower() or b"url(" in payload.lower():
            sys.exit("A self-contained greeter stylesheet is required")
        new = original + start + payload.rstrip() + b"\n" + end
    else:
        new = original if args.action == "remove" else raw
    import gi
    gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk
    provider = Gtk.CssProvider()
    issues = []
    provider.connect("parsing-error", lambda p, section, e: issues.append(str(e)))
    provider.load_from_string(new.decode("utf-8"))
    if issues:
        sys.exit("\n".join(issues[:4]))
    if new != raw:
        if args.action == "install" and not backup.exists():
            with backup.open("xb") as f:
                f.write(original)
        with tempfile.NamedTemporaryFile(dir=config, delete=False) as tmp:
            tmp.write(new)
        os.replace(tmp.name, css)
    print("Seni GTK layout", "enabled" if start in new else "stock", "CSS parsed")


if __name__ == "__main__":
    main()
