#!/usr/bin/env python3
"""Verify a trusted release with NitiPluginReg in a disposable profile.

Run with a graphical session or gtk4-broadwayd. The public key in this
checkout is the trust anchor. Never read or change the user's trust store.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

if not __debug__ or os.getuid() == 0:
    sys.exit("Run without sudo and without -O")
cli = argparse.ArgumentParser()
cli.add_argument("release", type=Path)
cli.add_argument("--profile", action="store_true", help="Check profile install, upgrade and removal on copies")
args = cli.parse_args()
here = Path(__file__).resolve().parent
release = args.release.resolve()
original = Path.home()

def verify():
    import gi
    for ns, version in (("NitiPluginReg","1.0"), ("Adw","1"), ("Peas","2"),
                        ("NitiWidget","1.0"), ("Gtk","4.0")):
        gi.require_version(ns, version)
    from gi.repository import NitiPluginReg as P, Peas, NitiWidget, Gtk, Adw, GLib
    Adw.init()
    home = Path.home()
    assert home != original
    state = P.PluginRegInstallState.new(str(home/".local/share/niti-vala/extensions"))
    trust = P.PluginRegTrustStore.new(str(home/"test-trust.json"))
    verifier = P.PluginRegMinisignVerifier.new()
    installer = P.PluginRegPluginInstaller.new(state, trust, verifier)
    public = (here/"okolitsa-shell.pub").read_text().splitlines()[1]
    data = (release/"plugin.json").read_text()
    signed = P.PluginRegManifest.from_json(data)
    assert signed.id == "okolitsa-shell" and signed.type == "widget" and signed.public_key == public
    assert verifier.verify(str(release/"plugin.json"), str(release/"plugin.json.minisig"), public)
    assert P.PluginRegPluginInstaller.fingerprint_for_public_key(public) == signed.fingerprint
    manifest = json.loads(data)
    arch = os.uname().machine + "-linux-gnu"
    artifact = next(item for item in manifest["artifacts"] if item["platform"] == arch)
    path = release/artifact["path"]
    sig = str(release/artifact["signature"])
    assert verifier.verify(str(path),sig,public)
    native = P.PluginRegArtifact.new(arch,artifact["path"],artifact["sha256"],
                                     artifact["signature"],artifact["size"])
    (home/"wrong").write_bytes(path.read_bytes() + b"!")
    try:
        valid = verifier.verify(str(home/"wrong"),sig,public)
    except GLib.Error:
        valid = False
    assert not valid
    def install():
        installer.install(signed,native,str(path),sig,public,str(home/"staging"))
    try:
        install()
    except GLib.Error as error:
        assert not state.current_is_safe(signed.id), error
    else:
        raise AssertionError("Untrusted publisher accepted")
    print("OK signatures, changed archive and unknown publisher rejected")
    trust.accept_explicit(signed.publisher_id,signed.fingerprint)
    install()
    state.mark_consented(signed.id)
    state.set_enabled(signed.id,True)
    assert state.should_load(signed.id) and state.current_version(signed.id) == signed.version
    current = Path(state.current_path(signed.id))
    module = current/("lib"+signed.id+".so")
    assert "SHA256="+hashlib.sha256(module.read_bytes()).hexdigest() in (current/(signed.id+".manifest")).read_text()
    engine = Peas.Engine.new()
    location = state.current_load_path(signed.id)
    engine.add_search_path(location,location)
    engine.rescan_plugins()
    info = engine.get_plugin_info(signed.id)
    assert info and engine.load_plugin(info)
    widget = engine.create_extension(info, NitiWidget.Widget, [], [])
    assert isinstance(widget.get_root(), Gtk.Button)
    if signed.version != "6.2.0":
        button = widget.get_root()
        controllers = list(button.observe_controllers())
        assert button.has_css_class("okolitsa-key")
        assert any(isinstance(c, Gtk.GestureClick) and c.get_button() == 3 for c in controllers)
        assert any(isinstance(c, Gtk.EventControllerKey) for c in controllers)
    print("OK signed install and real libpeas widget", arch, signed.version)
    spec = importlib.util.spec_from_file_location("panel",current/"panel.py")
    panel = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(panel)
    app = panel.Panel()
    assert app.register(None)
    app.activate()
    win = app.get_active_window()
    assert win and win.get_visible()
    assert not panel.RECORD.exists() and not panel.HELPER.exists()
    if (current/"profile/stock_settings.py").is_file():
        assert panel.plan("install")[-1] == "install"
        assert not (current/"profile/niri-settings").exists()
        assert list(current.glob("**/*.so")) == [module]
    else:
        assert panel.plan("install")[-1] == "--styles-only"
    app.confirm("install")
    dialog = win.get_visible_dialog()
    assert dialog and dialog.get_close_response()=="cancel"
    dialog.close()
    print("OK control window and explicit confirmation")
    if args.profile:
        cfg = home/".config/niti-vala"
        cfg.mkdir(parents=True,exist_ok=True)
        shutil.copytree(original/".config/niti-vala/styles",cfg/"styles")
        shutil.copyfile(original/".config/niti-vala/colors.scss",cfg/"colors.scss")
        backup = original/".local/state/okolitsa-shell/original-main.scss"
        if backup.exists():
            shutil.copyfile(backup,cfg/"styles/main.scss")
        (cfg/"styles/okolitsa-shell.scss").unlink(missing_ok=True)
        (cfg/"panel.json").write_text('{"zones":{"left":["niti-workspaces","niti-tasks"]}}')
        niri=home/".config/niri"
        niri.mkdir()
        (niri/"binds.kdl").write_text("binds {\n}\n")
        (niri/"config.kdl").write_text('include "binds.kdl"\n')
        saved={f:f.read_bytes() for f in [cfg/"styles/main.scss",cfg/"panel.json",niri/"binds.kdl"]}
        def do(action, selected=()):
            subprocess.run(panel.plan(action,selected), cwd=current/"profile",check=True,timeout=65)
        do("install")
        app.refresh()
        if (current/"profile/stock_settings.py").is_file():
            assert state.should_load(signed.id)
            assert not state.current_version("okolitsa-menu")
            assert not (home/".local/share/okolitsa-shell/libokolitsa-shell.so").exists()
            assert not (home/".local/share/okolitsa-shell/libokolitsa-menu.so").exists()
        assert len(app.rows) == 14 and all(r.get_active() for r in app.rows.values())
        if json.loads(panel.RECORD.read_text()).get("version", 0) >= 7:
            assert subprocess.check_output([panel.HELPER,"grid","status"],text=True).strip() == "stock"
            assert not (home/".local/share/okolitsa-shell/niti").exists()
            assert not (cfg/"appgrid.json").exists()
            for unit in ("niti","niti-appgrid"):
                assert not (home/f".config/systemd/user/{unit}.service.d/90-okolitsa-grid.conf").exists()
        do("apply",["panel","shade","icons"])
        do("upgrade")
        app.refresh()
        assert {k for k,v in app.rows.items() if v.get_active()}=={"panel","shade","icons"}
        do("uninstall")
        assert state.should_load(signed.id)
        assert all(f.read_bytes()==v for f,v in saved.items())
        assert not panel.RECORD.exists() and not panel.HELPER.exists()
        print("OK 14 components, user selection, update and rollback")
    win.close()
    engine.unload_plugin(info)
    state.set_enabled(signed.id,False)
    state.release_current_fd(signed.id)
    state.remove(signed.id)
    assert not state.current_is_safe(signed.id)
    print("OK removed extension")

with tempfile.TemporaryDirectory() as tmp:
    os.environ.update(HOME=tmp, XDG_CONFIG_HOME=tmp+"/.config", XDG_DATA_HOME=tmp+"/.local/share",
                      XDG_CACHE_HOME=tmp+"/.cache", XDG_STATE_HOME=tmp+"/.local/state",
                      PYTHONDONTWRITEBYTECODE="1", GSETTINGS_BACKEND="memory", GTK_A11Y="none")
    sys.dont_write_bytecode = True
    verify()
