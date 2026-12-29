"""Original 24-unit outline drawings. Desktop assets are rendered as scalable SVG."""
from pathlib import Path
import json

# Paths contain no text, fonts or external images. A partial set inherits Runy.
PATHS = {
    "pocket":"M3 5h18v8c0 4-4.5 7-9 8-4.5-1-9-4-9-8ZM7.5 10l4.5 4.5 4.5-4.5",
    "notes":"M6 3h12a2 2 0 0 1 2 2v10l-6 6H6a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2ZM14 21v-6h6M8 8h8M8 12h4",
    "chat":"M5 4h14a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2h-7l-6 4v-4H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2ZM7 9h10M7 13h6",
    "smile":"M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM9 9v1m6-1v1M8.5 14a4 4 0 0 0 7 0",
    "translate":"M2 5h12M8 3v2M12 5q-1 8-9 12M5 9q1.5 4 5.5 6M12 21l5-12 5 12m-8-4h6",
    "clipboard":"M9 5H6a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-3M9 3h6v4H9ZM8 12h8M8 16h6",
    "metronome":"M15 5.5 14 3H9.5L3 21h18l-2.5-7 M11.75 14.75l9-11 M11.75 13.25a1.5 1.5 0 1 1 0 3 1.5 1.5 0 1 1 0-3Z",
    "mark":"M2.5 18.5 12 3.5l9.5 15H16l-4-6.5-4 6.5Z",
    "apps":"M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
    "windows":"M3 5h18v14H3z M10 5v14m0-7h11",
    "palette":"M12 3a9 9 0 0 0 0 18h1a2 2 0 0 0 1.4-3.4A2.1 2.1 0 0 1 16 14h2a3 3 0 0 0 3-3c0-4.5-4-8-9-8Z M7 11h.2M10 7.6h.2M15 7.6h.2M17.5 10.5h.2",
    "camera":"M4 7h3l2-3h6l2 3h3q2 0 2 2v9q0 2-2 2H4q-2 0-2-2V9q0-2 2-2Z M16 13a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z",
    "settings":"M9.8 2.7h4.4l.7 2.6 1.6.9 2.6-.7 2.2 3.8-1.9 2v1.6l1.9 2-2.2 3.8-2.6-.7-1.6.9-.7 2.5H9.8l-.7-2.5-1.6-.9-2.6.7-2.2-3.8 1.9-2v-1.6l-1.9-2 2.2-3.8 2.6.7 1.6-.9Z M15.4 12a3.4 3.4 0 1 1-6.8 0 3.4 3.4 0 0 1 6.8 0Z",
    "keys":"M4 5h16q2 0 2 2v10q0 2-2 2H4q-2 0-2-2V7q0-2 2-2Z M6 9h.1m3.9 0h.1m3.9 0h.1m3.9 0h.1 M6 12h.1m3.9 0h.1m3.9 0h.1m3.9 0h.1 M8.5 15.5h7",
    "package":"m12 2 9 5v10l-9 5-9-5V7Z M3 7l9 5 9-5m-9 5v10M7.5 4.5l9 5",
    "power":"M12 2.5v9m-5.3-6a8.6 8.6 0 1 0 10.6 0",
    "search":"M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0ZM15 15l6 6",
    "display":"M4 4h16q1.5 0 1.5 1.5v10Q21.5 17 20 17H4q-1.5 0-1.5-1.5v-10Q2.5 4 4 4ZM12 17v3m-5 1h10",
    "image":"M5 3h14q2 0 2 2v14q0 2-2 2H5q-2 0-2-2V5q0-2 2-2Z M3 16l5-5 5 5 3-3 5 5 M16 8a1.25 1.25 0 1 1-2.5 0 1.25 1.25 0 0 1 2.5 0Z",
    "terminal":"M4 5h16q1 0 1 1v12q0 1-1 1H4q-1 0-1-1V6q0-1 1-1ZM7 9l3 3-3 3m6 0h4",
    "folder":"M2.5 6q0-2 2-2H10l2 3h7.5q2 0 2 2v9q0 2-2 2h-15q-2 0-2-2Z M3 10h18",
    "back":"M20 12H4m7-7-7 7 7 7",
    "right":"m9 6 6 6-6 6",
    "left":"m15 6-6 6 6 6",
    "check":"m4 12 5 5L20 6",
    "grid":"M3 5h18v14H3ZM3 9h18M8 9v10",
    "theme":"M12 3a9 9 0 1 0 0 18 9 9 0 1 0 0-18M12 3v18M15 7v10m3-8v6",
    "calendar":"M5 5h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V7q0-2 2-2ZM3 10h18M8 3v4m8-4v4M8 14h.2m3.8 0h.2M8 17h.2",
    "lock":"M6 10h12q2 0 2 2v7q0 2-2 2H6q-2 0-2-2v-7q0-2 2-2ZM7 10V7a5 5 0 0 1 10 0v3m-5 4v3",
    "info":"M21.5 12a9.5 9.5 0 1 1-19 0 9.5 9.5 0 1 1 19 0ZM12 7.3v.2M11 11h1v6",
    "switch":"M4 7h16m-4-4 4 4-4 4M20 17H4m4-4-4 4 4 4",
    "sliders":"M3 6h4m4 0h10M3 12h10m4 0h4M3 18h5m4 0h9M11 6a2 2 0 1 1-4 0 2 2 0 1 1 4 0ZM17 12a2 2 0 1 1-4 0 2 2 0 1 1 4 0ZM12 18a2 2 0 1 1-4 0 2 2 0 1 1 4 0Z",
    "update":"M4 10a8.3 8.3 0 0 1 14.5-3L21 10m0-6v6h-6m5 4a8.3 8.3 0 0 1-14.5 3L3 14m0 6v-6h6",
    "plus":"M5 12h14M12 5v14",
    "close":"M5 5l14 14M19 5 5 19",
    "copy":"M9 8h10q2 0 2 2v9q0 2-2 2H9q-2 0-2-2v-9q0-2 2-2ZM4 16H3V3h13v2",
    "bell":"M6 10a6 6 0 0 1 12 0v3l2 4H4l2-4zm4 10a3 3 0 0 0 4 0M12 4V2",
    "bluetooth":"m5.5 6 12 10-6 5V3l6 5-12 10",
    "speaker":"M3 9h4l5-4v14l-5-4H3Z",
    "mic":"M9 5a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0ZM5 10v1a7 7 0 0 0 14 0v-1M12 18v4",
    "sun":"M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0ZM12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.4 1.4m11.2 11.2L19 19M5 19l1.4-1.4M17.6 6.4 19 5",
    "moon":"M20.8 14A9.3 9.3 0 0 1 10 3.2 9 9 0 1 0 20.8 14Z",
    "wired":"M3 4h18v12h-5v4H8v-4H3ZM7 4v5m3-5v5m4-5v5m3-5v5",
    "coffee":"M3 8h14v6a6 6 0 0 1-6 6H9a6 6 0 0 1-6-6ZM17 9h2a3 3 0 0 1 0 6h-2M7 3v2m5-2v2",
    "volume":"M3 9h4l5-4v14l-5-4H3ZM16 8a6 6 0 0 1 0 8M19 5a10 10 0 0 1 0 14",
    "users":"M16 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM4 21a8 6 0 0 1 16 0",
    "wifi":"M2 8a15 15 0 0 1 20 0M5.5 12a10 10 0 0 1 13 0m-10 4a5.6 5.6 0 0 1 7 0M12 20h.1",
    "keyboard":"M4 5h16q2 0 2 2v10q0 2-2 2H4q-2 0-2-2V7q0-2 2-2Z M6 9h.1m3.9 0h.1m3.9 0h.1m3.9 0h.1 M8 14h8",
    "disk":"M6 3h12l3 11v5q0 2-2 2H5q-2 0-2-2v-5ZM3 14h18M7 17.5h.1m3 0h.1",
    "drive":"M5 2h14q1 0 1 1v18q0 1-1 1H5q-1 0-1-1V3q0-1 1-1ZM16 9a4 4 0 1 1-8 0 4 4 0 1 1 8 0ZM12 9h.1M8 18l5-5",
    "eye":"M2 12s3-7 10-7 10 7 10 7-3 7-10 7S2 12 2 12ZM15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0Z",
    "door":"M4 21h16M6 21V4l12-2v19M14 12v1",
    "session":"M5 8 2 5l3-3M2 5h13a6 6 0 0 1 6 6M19 16l3 3-3 3m3-3H9a6 6 0 0 1-6-6M10 9l5 3-5 3Z",
    "rocket":"M8 15c0-5 4-12 13-12 0 9-7 13-12 13ZM7 14l-4-2 4-4h3m0 9 2 4 4-4v-3M4 17l-2 5 5-2M17 9a2 2 0 1 1-4 0 2 2 0 1 1 4 0Z",
    "monitor":"M4 4h16q1 0 1 1v13q0 1-1 1H4q-1 0-1-1V5q0-1 1-1ZM6 14l3-4 3 2 4-5 2 2M9 22h6",
    "cube":"m12 2 9 5v10l-9 5-9-5V7Z M3 7l9 5 9-5m-9 5v10M7 10l5 3 5-3",
    "book":"M12 6Q8 3 2 4v15q6-1 10 2 4-3 10-2V4q-6-1-10 2v15M6 8l2.5.5M6 12l2.5.5m7-4L18 8",
    "archive":"M3 5h18v5H3zM4 10v9h16v-9M9.5 13h5M7 5V3h10v2",
    "clean":"m13 11 7-9M11.5 9.5l5 4-3 7c-4 .5-8-1-11-4 4-1 6.5-3 9-7ZM10 17l-2 2m5-1-1 2",
    "play":"M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM10 8l6 4-6 4Z",
    "well":"M2 9l10-6 10 6H2ZM6 9v6m12-6v6M4 15h16v6H4zM12 9v3",
    "tour":"M2 6l7-3 6 3 7-3v15l-7 3-6-3-7 3ZM9 3v15m6-12v15",
    "signal":"M6 18H3V4h18v14h-3m-6-4 4 7H8Zm-3 0a4 4 0 1 1 6 0",
    "connections":"M3 3h7v6H3zM14 15h7v6h-7zM7 9v9h7M10 6h7v9",
    "mountain":"M3 5h18v14H3zM3 17l6-7 3 4 3-3 6 7M16 8h.15",
    "print":"M6 9V3h12v6M6 17H3V9h18v8h-3M6 14h12v7H6zM17 11h.2",
    "help":"M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0ZM9 9a3.2 3.2 0 1 1 5 2.7q-2 1-2 2.8M12 17.5h.05",
    "arrow":"M4 12h16m-7-7 7 7-7 7",
}
slash = "M3 3l18 18"
PATHS.update({
    "muted": PATHS["speaker"] + " M16 9l6 6m0-6-6 6",
    "low": PATHS["speaker"] + " M16 9a5 5 0 0 1 0 6",
    "med": PATHS["speaker"] + " M16 8a6 6 0 0 1 0 8m3-10a9 9 0 0 1 0 12",
    "mic-off": "M9 5a3 3 0 0 1 6 0v5M9 10v1a3 3 0 0 0 4 3M5 10v1a7 7 0 0 0 11 6M19 10v1q0 1-.3 2M12 18v4"+slash,
    "bt-off": "M11 6V3l6 5-2 2M5 6l12 10-6 5v-8l-6 5"+slash,
    "wifi-off": "M3 8q1-1 2-1M9 5q7-2 13 3M6 12l3-1m0 5q3-2 6 0M12 20h.1"+slash,
    "bell-off": "M6 10v3l-2 4h13M10 4a6 6 0 0 1 8 6v3m-8 7a3 3 0 0 0 4 0"+slash,
    "coffee-off":"M3 8h5m4 0h5v4M3 8v7a6 5 0 0 0 6 5h2q3 0 4-2M17 9h2a3 3 0 0 1 1 6"+slash,
    "wifi-mid":"M5.5 12a10 10 0 0 1 13 0m-10 4a5.6 5.6 0 0 1 7 0M12 20h.1",
    "wifi-low":"M8.5 16a5.6 5.6 0 0 1 7 0M12 20h.1",
    "wifi-none":"M12 19h.1M7 14l5-9 5 9",
})
PATHS.update({
    "airplane":"M21 16 14 11V5q0-3-2-3t-2 3v6l-7 5v2l7-2v3l-2 2v1l4-1 4 1v-1l-2-2v-3l7 2Z",
    "shield":"M12 2L3.5 6v5q0 7 8.5 11 8.5-4 8.5-11V6Z M8.5 11.5l2.5 2.5 4.5-5",
    "gauge":"M4 19a10 10 0 1 1 16 0H4Zm8-4 5-6M5 12h1m6-6v1",
    "night":"M19 11A7 7 0 0 1 10 3a7 7 0 0 0-4 11M8 21a3 3 0 0 1 0-6 5 5 0 0 1 9-1 3.5 3.5 0 1 1 1 7H8Z",
    "headphones":"M3 14v-2a9 9 0 1 1 18 0v2M3 13h4v8H5q-2 0-2-2ZM21 13h-4v8h2q2 0 2-2Z",
    "mic-low":"M9 5a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0ZM5 10v1a7 7 0 0 0 14 0v-1M12 18v4",
})
SYMBOLS = {
  "network-wireless":"wifi","video-display":"display","arch-uptodate":"shield","niti-all-apps":"apps",
  "airplane-mode":"airplane","weather-few-clouds-night":"night","niti-dnd-off":"bell","niti-dnd-on":"bell-off",
  "niti-screenshot":"camera","niti-about":"info","image-x-generic":"image","audio-headphones":"headphones",
  "power-profile-balanced":"gauge","input-keyboard":"keys","microphone-sensitivity-low":"mic-low",
  "system-shutdown":"power", "system-reboot":"update", "system-lock-screen":"lock",
  "network-wired":"wired","network-wireless-signal-excellent":"wifi","network-wireless-signal-good":"wifi",
  "network-wireless-signal-ok":"wifi-mid","network-wireless-signal-weak":"wifi-low","network-wireless-signal-none":"wifi-none",
  "network-wireless-disabled":"wifi-off", "bluetooth":"bluetooth","bluetooth-active":"bluetooth","bluetooth-disabled":"bt-off",
  "microphone-sensitivity-high":"mic","microphone-sensitivity-muted":"mic-off","audio-input-microphone":"mic",
  "audio-volume-muted":"muted","audio-volume-low":"low","audio-volume-medium":"med","audio-volume-high":"volume",
  "display-brightness":"sun","display-brightness-high":"sun","weather-clear-night":"moon",
  "preferences-system":"settings","preferences-desktop-display":"display","notifications-disabled":"bell-off",
  "preferences-system-notifications":"bell","view-grid":"apps","view-app-grid":"apps","system-search":"search",
  "keyboard-shortcuts":"keys","my-caffeine-on":"coffee","my-caffeine-off":"coffee-off","go-next":"right","go-previous":"left",
  "go-down":"down","go-up":"up","view-refresh":"update","list-add":"plus","object-select":"check",
}
PATHS.update({"down":"m6 9 6 6 6-6","up":"m6 15 6-6 6 6"})
APPS = {
    "org.okolitsa.Takt":("metronome","teal"),
    "io.github.dreamw0rk.Takt":("metronome","teal"),
    "org.plafon.NitiSettings":("settings","blue"),"org.plafonlinux.AtomicBooster":("rocket","orange"),
    "org.plafon.Diski":("disk","sky"),"org.gnome.DiskUtility":("drive","violet"),"org.gnome.Nautilus":("folder","blue"),
    "org.plafon.PipeMix":("sliders","teal"),"org.plafon.Shwabra":("clean","orange"),
    "org.plafon.welcomeUTRO":("sun","orange"),"org.plafon.vid":("image","rose"),
    "org.plafon.Kolodec":("well","blue"),"org.plafon.Oko":("eye","teal"),"org.plafon.Porog":("door","orange"),
    "org.plafon.Seans":("session","sky"),"org.plafon.Sunduk":("archive","violet"),"org.plafon.Tour":("tour","teal"),
    "preferences-system-network":("connections","teal"), "blueman":("bluetooth","blue"),"f3d":("cube","violet"),
    "space.altlinux.dmitry.Kuda":("search","sky"),"rygel":("signal","teal"),"waypaper":("mountain","sky"),
    "btop":("monitor","rose"),"kitty":("terminal","ink"),"mpv":("play","violet"),"help-browser":("help","blue")
}
PALETTE = {
 "blue":("#245bab","#e0ebff","#202f50","#9dc0ff"),"teal":("#096b5c","#d5f3e9","#123934","#75e2c6"),
 "sky":("#116383","#daeffb","#183447","#88d2f8"),"orange":("#a54c19","#ffead2","#432b20","#ffbd81"),
 "rose":("#aa374b","#ffe0e7","#452330","#ff9fb4"),"violet":("#6e4db2","#ebe4ff","#312649","#c6adff"),
 "ink":("#213547","#e9f2fa","#202d3b","#b5dbf7"),
}


def svg(shape, tone="currentColor", tile=None):
    outer = ""
    if tile:
        outer = f'<rect x="1.25" y="1.25" width="21.5" height="21.5" rx="4.3" fill="{tile}" stroke="{tone}" stroke-opacity=".4" stroke-width=".45"/>'
    trans = 'transform="translate(3.12 3.12) scale(.74)"' if tile else ''
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{96 if tile else 24}" height="{96 if tile else 24}" viewBox="0 0 24 24">'
            f'{outer}<path {trans} d="{PATHS[shape]}" fill="none" stroke="{tone}" stroke-width="{1.85 if tile else 1.95}" '
            'stroke-linejoin="round" stroke-linecap="round"/></svg>\n')


def create_themes(dest):
    paths=json.loads(Path(__file__).with_name("symbolic.json").read_text())
    for mode in ("Light","Dark"):
        name = "Okolitsa-" + mode
        target = dest/name
        (target/"scalable/apps").mkdir(parents=True,exist_ok=True)
        (target/"symbolic/actions").mkdir(parents=True,exist_ok=True)
        for icon, (shape, color) in APPS.items():
            fg,bg,dark,light=PALETTE[color]
            if mode=="Dark":
                fg,bg=light,dark
            (target/"scalable/apps"/(icon+".svg")).write_text(svg(shape,fg,bg))
        for icon, shape in SYMBOLS.items():
            (target/"symbolic/actions"/(icon+"-symbolic.svg")).write_text(
                f'<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 2400 2400"><path fill="#2e3436" fill-rule="evenodd" d="{paths[shape]}"/></svg>\n')
        (target/"index.theme").write_text(f"""[Icon Theme]
Name={name}
Comment=Околица · контурные значки
Inherits=Runy-{mode},Adwaita,hicolor
Directories=scalable/apps,symbolic/actions

[scalable/apps]
Size=64
MinSize=12
MaxSize=512
Type=Scalable
Context=Applications

[symbolic/actions]
Size=16
MinSize=10
MaxSize=256
Type=Scalable
Context=Actions
""")
