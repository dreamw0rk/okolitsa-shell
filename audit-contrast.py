#!/usr/bin/env python3
"""Measure normal text on the actual generated Niti roles plus the Seni form."""
from pathlib import Path
import json
import re
import shutil
import subprocess
import tempfile
import sys

here = Path(__file__).resolve().parent
catalog = json.loads((Path.home()/".local/share/okolitsa-themes/catalog.json").read_text())
sass = shutil.which("dart-sass") or "sass"


def rgb(value):
    if not re.fullmatch(r"#[0-9a-fA-F]{6}",value):
        raise ValueError(value)
    return tuple(bytes.fromhex(value[1:]))


def luminance(color):
    def linear(v):
        v = v / 255
        return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
    return sum(w * linear(v) for w,v in zip((.2126, .7152, .0722),color))


def ratio(a,b):
    lo,hi = sorted((luminance(a), luminance(b)))
    return (hi + .05) / (lo + .05)


def mix(a,b,p):
    return tuple(round(x*p + y*(1-p)) for x,y in zip(a,b))


def measure(p, tmp):
    roles = {"on_surface", "surface", "on_primary", "primary"}
    for k in roles:
        rgb(p[k])
    if not all(re.fullmatch("[a-z_]+", k) and rgb(v) for k,v in p.items()):
        raise ValueError("Invalid palette")
    (tmp/"colors.scss").write_text("".join(f"${k}: {v};\n" for k,v in p.items()))
    result = subprocess.run([sass, "--no-source-map", tmp/"styles/test.scss"],
                            text=True,capture_output=True,check=True)
    resolved = dict(re.findall(r"([a-z]+):\s*([0-9 ]+);",result.stdout))
    dim,ink = [tuple(map(int,resolved[name].split())) for name in ("quiet","ink")]
    bg,fg,accent,on = [rgb(p[x]) for x in ("surface","on_surface","primary","on_primary")]
    mark = mix(accent,bg,.14)
    raised = mix(fg,bg,.07)
    pairs = {"text":(fg,bg), "accent button":(on,accent), "selected text":(fg,mark)}
    for kind,color in [("secondary",dim),("caption",ink)]:
        for surface,back in [("base",bg),("raised",raised),("selected",mark)]:
            pairs[kind+" / "+surface] = (color,back)
    return {k:ratio(*v) for k,v in pairs.items()}


def main():
    failures = []
    with tempfile.TemporaryDirectory() as work:
        tmp = Path(work)
        (tmp/"styles").mkdir()
        shutil.copyfile(here/"okolitsa-shell.scss",tmp/"styles/okolitsa-shell.scss")
        (tmp/"styles/test.scss").write_text("""
@use "sass:color";
@use "sass:math";
@use "okolitsa-shell" as shell;
@function component($value,$key) {
  @return math.round(color.channel($value,$key,$space:rgb));
}
.roles {
  @each $role, $tone in (ink: shell.$ink, quiet: shell.$quiet) {
    #{$role}: component($tone,"red") component($tone,"green") component($tone,"blue");
  }
}
""")
        for name,profile in catalog.items():
            values=measure(profile["palette"],tmp)
            print(name,"min",round(min(values.values()),2),min(values,key=values.get))
            failures.extend((name,k,round(v,3)) for k,v in values.items() if v<4.5)
    sheet=(here/"seni-login.css").read_text()
    tokens={k:rgb(v) for k,v in re.findall(r"@define-color okolitsa_login_(\w+) (#[0-9a-fA-F]{6});",sheet)}
    for fg,bg in [("text","bg"),("dim","bg"),("dim","field"),("field","accent"),("error","bg"),("text","selected")]:
        value=ratio(tokens[fg],tokens[bg])
        print("Seni",fg,bg,round(value,2))
        if value < 4.5:
            failures.append(("Seni",fg,bg,round(value,3)))
    print("Checked",len(catalog),"palettes x 9 foreground/background pairs and 6 login pairs")
    if failures:
        sys.exit(str(failures))


if __name__=="__main__":
    main()
