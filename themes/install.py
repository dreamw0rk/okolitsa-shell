#!/usr/bin/env python3
"""Install a pinned set of Omarchy themes into this ALT user's Yantar catalog."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib

from PIL import Image

HOME = Path.home()
CFG = HOME / ".config"
ROOT = HOME / ".local/share/okolitsa-themes"
BASE = HOME / ".local/state/okolitsa-themes"
HERE = Path(__file__).resolve().parent
NATIVE = CFG / "yantar/themes"
ORIGINAL = "00-okolitsa"
NAMES = {"retro-82": "Retro 82", "rose-pine": "Rosé Pine", "catppuccin-latte": "Catppuccin Latte"}
BACKUP = [
    "niti/colors.scss", "niti-vala/colors.scss", "niti/wallpaper.json", "niti/wallpaper",
    "niri/wallpaper", "niri/config.kdl", "niri/binds.kdl", "niri/niti-overview.kdl",
    "niti-vala/panel.json", "niti/accent.json", "gtk-4.0/gtk.css", "gtk-3.0/gtk.css",
    "gtk-4.0/settings.ini", "gtk-3.0/settings.ini", "kitty/kitty.conf", "kitty/current-theme.conf",
    "fastfetch/config.jsonc", "okolitsa/starship.toml", "yantar/config.json", "niti/portal-accent",
]


def run(*args):
    return subprocess.check_output(args, text=True, timeout=30).strip()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def snapshot():
    if BASE.exists():
        raise FileExistsError(f"Existing backup protected: {BASE}")
    pic = Path((CFG / "niti/wallpaper").read_text().strip())
    scss = (CFG / "niti/colors.scss").read_text()
    current = dict(re.findall(r"^\$([a-z_]+):\s*(#[a-fA-F0-9]{6});", scss, re.M))
    if not pic.is_file() or not {"bar","on_bar","primary","surface","on_surface"} <= current.keys():
        raise ValueError("Cannot preserve the current wallpaper and palette")
    settings = {k: run("gsettings","get","org.gnome.desktop.interface",k).strip("'")
                for k in ("color-scheme","accent-color","icon-theme","gtk-theme")}
    effective = json.loads(run("yantar", "config", "show"))
    if effective["style"] != "atomic":
        raise RuntimeError("Select the Atomic Niri base style before installation")
    BASE.mkdir(parents=True)
    for rel in BACKUP:
        src, dst = CFG / rel, BASE / "config" / rel
        if src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src,dst)
    copy = BASE / ("wallpaper" + pic.suffix)
    shutil.copy2(pic,copy)
    config = (CFG / "niri/config.kdl").read_text()
    focus = re.search(r"(?ms)^\s*focus-ring\s*\{([^}]*)\}", config).group(1)
    ring = dict(re.findall(r'([a-z]+)-color\s+"(#[0-9a-fA-F]{6,8})"',focus))
    if not {"active","inactive"} <= ring.keys():
        raise ValueError("No Niri focus palette found")
    obj = dict(name="Околица",palette=current,settings=settings,config=effective,
               original=str(pic), backup=str(copy),sha256=digest(copy),ring=ring,
               wallpaper=json.loads((CFG / "niti/wallpaper.json").read_text()))
    save(BASE/"original.json",obj)
    print("Saved Околица:", len(current), "roles,", len(list((BASE/"config").rglob("*.*"))), "config entries,", digest(copy))


def mix(a,b,t):
    return "#" + "".join(f"{round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t):02x}" for i in (1,3,5))


def luminance(color):
    rgb = [int(color[i:i+2],16)/255 for i in (1,3,5)]
    return sum(w*(c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4)
               for w,c in zip((.2126,.7152,.0722),rgb))


def ink(color):
    return "#111111" if luminance(color)>.20 else "#ffffff"


def palette(p):
    bg, fg, a = p["background"], p["foreground"], p["accent"]
    roles = dict(source_color=a, bar=bg,on_bar=fg,background=bg,on_background=fg,
                 surface=bg,on_surface=fg,inverse_surface=fg,inverse_on_surface=bg,
                 inverse_primary=bg, surface_tint=a, shadow="#000000",scrim="#000000")
    for key,t in dict(surface_dim=.025,surface_container_lowest=.01,surface_container_low=.045,
                      surface_container=.075,surface_container_high=.105,surface_container_highest=.14,
                      surface_bright=.105,surface_variant=.105,on_surface_variant=.84,
                      outline=.55,outline_variant=.24).items():
        roles[key]=mix(bg,fg,t)
    for key,color in [('primary',a),('secondary',p['color6']),('tertiary',p['color5']),('error',p['color1'])]:
        container = mix(bg,color,.21)
        roles.update({key:color,"on_"+key:ink(color),key+"_container":container,
                      "on_"+key+"_container":fg})
        if key != 'error':
            roles.update({key+"_fixed":color, key+"_fixed_dim":mix(bg,color,.78),
                          "on_"+key+"_fixed":ink(color), "on_"+key+"_fixed_variant":ink(color)})
    return roles


def theme_text(name, roles):
    if not all(re.fullmatch('[a-z_]+',k) and re.fullmatch('#[0-9a-fA-F]{6}',v)
               for k,v in roles.items()):
        raise ValueError(name)
    colors="".join(f'{k} = "{v}"\n' for k,v in sorted(roles.items()))
    # Niri Settings takes the three preview swatches from the dark variant
    # even for a light theme. The Omarchy palette is fixed in both modes.
    return f'name = "{name}"\nsource = "{roles["source_color"]}"\n\n[light]\n{colors}\n[dark]\n{colors}'


def prepare(source, dest, pictures, yantar, original):
    themes = {ORIGINAL: original}
    for d in sorted((source / "themes").iterdir()):
        slug=d.name
        key="omarchy-"+slug
        p=tomllib.loads((d/"colors.toml").read_text())
        if not all(re.fullmatch('#[0-9a-fA-F]{6}',v) for v in p.values()):
            raise ValueError(slug)
        roles=palette(p)
        wall=sorted((d/"backgrounds").iterdir())
        if not wall:
            raise ValueError(slug)
        for item in wall:
            with Image.open(item) as im:
                im.verify()
        name=NAMES.get(slug, slug.replace("-"," ").title())
        # Most themes use the common accent, a few override the window border.
        border=p.get("active_border_color",p["accent"])
        if (d/"hyprland.conf").is_file():
            match=re.search(r'\$activeBorderColor\s*=\s*rgb\(([0-9a-fA-F]{6})\)',(d/"hyprland.conf").read_text())
            if match: border="#"+match.group(1)
        mode="light" if (d/"light.mode").exists() else "dark"
        themes[key] = dict(name=name, mode=mode, palette=roles, colors=p,
                           ring=dict(active=border,inactive=mix(p['background'],p['foreground'],.36)),
                           wallpapers=[str(pictures/name/a.name) for a in wall])
        shutil.move(d/"backgrounds",dest/name)
    if len(themes)!=20 or sum(len(t.get("wallpapers",[])) for t in themes.values())!=76:
        raise ValueError("Unexpected theme or wallpaper count")
    for key,t in themes.items():
        (yantar/(key+".toml")).write_text(theme_text(t["name"],t["palette"]))
    return themes


def install(archive):
    original=json.loads((BASE/'original.json').read_text())
    if digest(Path(original["backup"]))!=original["sha256"]:
        raise ValueError("Wallpaper backup changed")
    pics=Path(run("xdg-user-dir","PICTURES"))/"Omarchy"
    exe=HOME/".local/bin/okolitsa-theme"
    unit=CFG/"systemd/user/okolitsa-themes.service"
    manifest=json.loads((HERE/"manifest.json").read_text())
    for path in [ROOT,pics,exe,unit]:
        if path.exists() or path.is_symlink(): raise FileExistsError(path)
    with tempfile.TemporaryDirectory(dir=BASE) as work:
        temp=Path(work)
        data=temp/"data"
        walls=temp/"walls"
        native=temp/"home/.config/yantar/themes"
        native.mkdir(parents=True)
        data.mkdir()
        walls.mkdir()
        with tarfile.open(archive) as tar:
            if set(tar.getnames())!=manifest["files"].keys(): raise ValueError("Archive inventory mismatch")
            for m in tar:
                if not m.isfile() or m.size>32*1024**2: raise ValueError(m.name)
                tar.extract(m,data,filter="data")
                if digest(data/m.name)!=manifest["files"][m.name]:
                    raise ValueError("Digest mismatch: "+m.name)
        themes=prepare(data,walls,pics,native,original)
        env={**os.environ,"HOME":str(temp/"home")}
        for key,t in themes.items():
            out=json.loads(subprocess.check_output(["yantar","theme",key],env=env))["colors"]
            for role,value in t["palette"].items():
                if any(out[role][m].lower()!=value.lower() for m in ('light','dark')):
                    raise ValueError(f"{key}: {role}")
            if (NATIVE/(key+".toml")).exists(): raise FileExistsError(key)
        save(data/"catalog.json",themes)
        save(data/"manifest.json",manifest)
        shutil.copy2(HERE/"okolitsa-theme",data/"okolitsa-theme")
        (data/"okolitsa-theme").chmod(0o700)
        for path in [ROOT.parent,pics.parent,NATIVE,exe.parent,unit.parent]:
            path.mkdir(parents=True,exist_ok=True)
        shutil.move(data,ROOT)
        shutil.move(walls,pics)
        for f in native.glob('*.toml'): shutil.copy2(f,NATIVE/f.name)
        exe.symlink_to(ROOT/"okolitsa-theme")
        shutil.copy2(HERE/"okolitsa-themes.service",unit)
    print("Installed 19 Omarchy palettes, 76 verified wallpapers and Околица")


if __name__=="__main__":
    if os.getuid()==0: sys.exit("Run under the desktop account")
    os.umask(0o077)
    if sys.argv[1:]==["snapshot"]:
        snapshot()
    elif len(sys.argv)==3 and sys.argv[1]=="install":
        install(Path(sys.argv[2]))
    else:
        sys.exit("Usage: install.py snapshot | install FILE.tar")
