#!/usr/bin/env python3
"""Run in ALT with Gtk4LayerShell and PyGObject. No display or real installs required."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
import menu
import applications
import okolitsa_i18n as ui


class Integration(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.addCleanup(ui.reload_language)
        self.enterContext(patch.object(ui, "FILE", self.root/"config/language"))
        self.enterContext(patch.object(applications, "NATIVE", self.root/"bin/takt"))
        self.enterContext(patch.object(menu, "live_windows", side_effect=AssertionError("window index in menu")))
        self.enterContext(patch.object(menu, "read_json", return_value={}))
        self.enterContext(patch.object(applications.shutil, "which", return_value="/usr/bin/flatpak"))
        self.enterContext(patch.object(applications, "shortcut", return_value=None))
        self.desktop = self.enterContext(patch.object(applications.GioUnix.DesktopAppInfo, "new"))
        self.emit = self.enterContext(patch.object(menu, "launch"))

    def test_language(self):
        env = {"LC_MESSAGES":"ru_KZ.UTF-8", "LANG":"en_US.UTF-8"}
        self.assertEqual(ui.resolve("system", env), "ru")
        self.assertEqual(ui.resolve("system", dict(env, LC_ALL="en-GB")), "en")
        self.assertEqual(ui.resolve("system", dict(env, LANGUAGE="uk:en:ru")), "en")
        self.assertEqual(ui.resolve("system", {"LANG":"de_DE"}), "en")
        self.assertEqual(ui.resolve("ru", {}), "ru")
        self.assertEqual(ui.resolve("en", env), "en")
        self.assertEqual(ui.choice(), "system")
        for value in ("ru", "en", "system"):
            ui.save(value)
            self.assertEqual(ui.choice(), value)
        with self.assertRaises(ValueError):
            ui.save("other")
        ui.FILE.write_text("unknown")
        self.assertEqual(ui.choice(), "system")

    def test_navigation_does_not_steal_cursor(self):
        entry = Mock()
        entry.get_text.return_value = "такт"
        entry.get_selection_bounds.return_value = ()
        entry.get_position.return_value = 4
        masks = menu.Gdk.ModifierType
        self.assertTrue(menu.can_enter(entry, masks(0)))
        for modifier in (masks.CONTROL_MASK, masks.SHIFT_MASK, masks.ALT_MASK):
            self.assertFalse(menu.can_enter(entry, modifier))
        entry.get_position.return_value = 2
        self.assertFalse(menu.can_enter(entry, masks(0)))
        entry.get_position.return_value = 4
        entry.get_selection_bounds.return_value = (0, 4)
        self.assertFalse(menu.can_enter(entry, masks(0)))

    def test_settings_without_flatpak_launcher(self):
        self.desktop.side_effect = TypeError("constructor returned NULL")
        with patch.object(menu, "CONTROLS", self.root/"controls.py"):
            menu.CONTROLS.touch()
            pages = menu.build_lists()
            self.assertNotIn("takt", pages)
            profile = next(r for r in pages["style"] if r.kind == "profile")
            menu.dispatch(profile)
            self.emit.assert_called_once_with(menu.sys.executable, "-I", "-B", menu.CONTROLS)
            self.assertTrue(any(r.kind == "settings" and r.value == "extensions"
                                for r in pages["settings"]))

    def test_optional_pocket_action(self):
        info = Mock()
        self.desktop.return_value = info
        for lang in ("ru", "en"):
            ui.save(lang)
            for enabled in (False, True):
                info.list_actions.return_value = ["Pocket"] if enabled else []
                pages = menu.build_lists()
                for query in ("карман", "pocket", "такт карман"):
                    hits = menu.matches(pages, "home", query)
                    self.assertEqual([row.value for row in hits], [("pocket",)] if enabled else [])
                    if enabled:
                        menu.dispatch(hits[0])
                        self.emit.assert_called_with("/usr/bin/flatpak", "run", applications.FLATPAK_ID, "pocket")

    def test_search_and_focus_are_handoffs(self):
        with patch.object(applications, "takt_command", return_value=("/test/takt",)), \
             patch.object(applications, "takt_entry", return_value=Mock(list_actions=lambda: ["Search", "Focus"])):
            pages = menu.build_lists()
            menu.dispatch(pages["home"][0])
            self.emit.assert_called_once_with("/test/takt", "search")
            hits = menu.matches(pages, "home", "фокус")
            self.assertEqual(len(hits), 1)
            menu.dispatch(hits[0])
            self.emit.assert_called_with("/test/takt", "commands", "focus")
            self.assertFalse(any(r.kind in ("timer", "focus") for rows in pages.values() for r in rows))
        with patch.object(applications, "takt_command", return_value=()):
            pages = menu.build_lists()
            self.assertEqual((pages["home"][0].kind, pages["home"][0].value), ("popup", "Launcher"))

    def test_integrations(self):
        applications.NATIVE.parent.mkdir()
        for language in ("ru", "en"):
            ui.save(language)
            for native, flatpak in [(False,False), (True,False), (True,True), (False,True)]:
                with self.subTest(language=language,native=native,flatpak=flatpak):
                    applications.NATIVE.touch()
                    applications.NATIVE.chmod(0o700 if native else 0o600)
                    self.desktop.return_value = Mock(list_actions=Mock(return_value=[])) if flatpak else None
                    pages = menu.build_lists()
                    for q in ("звук","sound"):
                        self.assertEqual(menu.matches(pages,"home",q)[0].value, "audio")
                    for q in ("takt","такт"):
                        self.assertEqual(len(menu.matches(pages,"home",q)), int(native or flatpak))
                    if not native and not flatpak:
                        self.assertNotIn("takt", pages)
                        continue
                    expected = (str(applications.NATIVE),) if native else (
                        "/usr/bin/flatpak","run",applications.FLATPAK_ID)
                    home = menu.matches(pages, "home", "takt")[0]
                    self.assertEqual(home.title, "Такт" if language=="ru" else "Takt")
                    self.assertEqual(home.hint, "Super P" if native else "Flatpak")
                    menu.dispatch(home)
                    self.emit.assert_called_with(*expected)
                    actions = {row.value[0] for row in pages["takt"]}
                    self.assertEqual("clipboard" in actions, native)
                    self.assertEqual("calendar" in actions, native)
                    self.assertIn("notes", actions)
                    for query in ("takt notes", "такт черновик", "такт notes", "takt заметки", "ефле тщеуы"):
                        found = menu.matches(pages, "home", query)
                        self.assertEqual([row.value for row in found], [("notes",)], query)
                    for row in pages["takt"]:
                        self.assertIn(row.icon, menu.PATHS)
                        menu.dispatch(row)
                        self.emit.assert_called_with(*expected, *row.value)


if __name__ == "__main__":
    unittest.main()
