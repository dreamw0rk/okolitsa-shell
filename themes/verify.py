#!/usr/bin/env python3
"""Check the real desktop end-to-end via the same yantar config set as Settings."""
import hashlib, json, re, subprocess, sys, time
from pathlib import Path

h=Path.home()
c=h/'.config'
data=h/'.local/share/okolitsa-themes'
state=h/'.local/state/okolitsa-themes'
catalog=json.loads((data/'catalog.json').read_text())
manifest=json.loads((data/'manifest.json').read_text())['files']
def call(*args):
    return subprocess.check_output(args, text=True, timeout=15).strip()

def colors(s):
    return {k:v.lower() for k,v in re.findall(r'^\$(\w+): (#[a-fA-F0-9]{6});',s,re.M)}

def profile_bytes(relative):
    raw=(c/relative).read_bytes()
    # Exclude only the exact reversible menu changes from the baseline.
    shell=h/".local/state/okolitsa-shell"
    if (h/".local/bin/okolitsa-menu").is_symlink():
        if str(relative)=="niri/binds.kdl":
            line=f'    Mod+Alt+Space repeat=false hotkey-overlay-title="Командное меню Околицы" {{ spawn "{h}/.local/bin/okolitsa-menu"; }} // okolitsa-shell-menu\n'
            if raw.count(line.encode())==1: return raw.replace(line.encode(),b"",1)
        if str(relative)=="niti-vala/panel.json" and (shell/"before-menu-panel.json").is_file():
            saved=(shell/"before-menu-panel.json").read_bytes()
            panel=json.loads(raw)
            zone=panel.get("zones",{}).get("left",[])
            if zone[:1]==["okolitsa-menu"]:
                zone.pop(0)
                if panel==json.loads(saved):return saved
    if str(relative)=="gtk-4.0/gtk.css" and (c/"gtk-4.0/okolitsa-shell.css").is_file():
        return raw.removeprefix(b'@import "okolitsa-shell.css"; /* okolitsa-shell */\n')
    return raw

def check(key,t):
    p=t['palette']
    original=key=='00-okolitsa'
    wallpaper=t['original'] if original else t['wallpapers'][0]
    scheme=t['settings']['color-scheme'] if original else ('prefer-dark' if t['mode']=='dark' else 'default')
    assert json.loads((state/'active.json').read_text())['selected']==key, "watcher"
    assert call("gsettings","get","org.gnome.desktop.interface","color-scheme").strip("'")==scheme, "mode"
    assert wallpaper in call("awww","query"), "awww"
    assert json.loads((c/'niti/wallpaper.json').read_text())['current']==wallpaper,"Niti wallpaper"
    assert (c/'niri/wallpaper').read_text().strip()==wallpaper, "Niri wallpaper"
    for path in ('niti/colors.scss','niti-vala/colors.scss'):
        actual=colors((c/path).read_text())
        for k in ['bar','surface','primary','on_surface','on_bar']:
            assert actual[k]==p[k].lower(), (path,k,actual[k],p[k])
    assert 'active-color "'+t['ring']['active']+'"' in (c/'niri/config.kdl').read_text(),"Niri ring"
    assert ('include okolitsa-colors.conf' in (c/'kitty/kitty.conf').read_text()) != original,"Kitty"
    assert ('/* okolitsa-omarchy */' in (c/'gtk-4.0/gtk.css').read_text()) != original,"GTK"
    if not original:
        vals=dict(line.split() for line in (c/'kitty/okolitsa-colors.conf').read_text().splitlines() if line.strip())
        for k,v in t['colors'].items():
            if k!='accent':
                assert vals[k].lower()==v.lower(),('Kitty',k)
        for k in ('active_border_color','active_tab_background'):
            assert vals[k].lower()==t['colors'].get(k,t['colors']['accent']).lower(),('Kitty',k)
        assert json.loads((c/'niti/wallpaper.json').read_text())['folder']==str(Path(wallpaper).parent)
    else:
        assert colors((c/'niti/colors.scss').read_text())==colors((state/'config/niti/colors.scss').read_text()),'original palette'
        for f in ['kitty/kitty.conf','niri/config.kdl','niri/binds.kdl','niti-vala/panel.json','fastfetch/config.jsonc','kitty/current-theme.conf','gtk-4.0/gtk.css']:
            assert (state/'config'/f).read_bytes()==profile_bytes(f),('restore',f)

def apply(key):
    call("yantar","config","set","theme",key)
    until=time.monotonic()+15
    while True:
        time.sleep(.35)
        try:
            check(key,catalog[key])
            print("OK",key,flush=True)
            return
        except (KeyError, AssertionError, json.JSONDecodeError, FileNotFoundError):
            if time.monotonic()>until: raise

if not __debug__ or sys.argv[1:] not in ([], ["--original"]):
    sys.exit("Usage: python3 verify.py [--original]")
installed={line.split('\t')[0] for line in call("yantar","theme","list").splitlines()}
assert catalog.keys()<=installed
count=0
for key, t in catalog.items():
    for name in t.get('wallpapers',[]):
        path=Path(name)
        want=manifest['themes/'+key.removeprefix('omarchy-')+'/backgrounds/'+path.name]
        assert hashlib.sha256(path.read_bytes()).hexdigest()==want
        count+=1
assert count==76 and len(catalog)==20
print('Yantar',len(installed),'entries, verified',count,'wallpaper hashes',flush=True)
if sys.argv[1:]==["--original"]:
    assert call("yantar","config","get","theme")=="00-okolitsa"
    check("00-okolitsa",catalog["00-okolitsa"])
    originals=[f for f in (state/"config").rglob("*") if f.is_file()]
    for f in originals:
        relative=f.relative_to(state/"config")
        assert f.read_bytes()==profile_bytes(relative), relative
    print("Original palette and",len(originals),"configuration files match the snapshot")
    sys.exit(0)
try:
    for key in sorted(catalog):
        if key!='00-okolitsa': apply(key)
finally:
    apply('00-okolitsa')
