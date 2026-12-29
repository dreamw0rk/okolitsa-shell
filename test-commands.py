#!/usr/bin/env python3
"""Exercise the catalogue and timer without touching the real Niri session."""
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import call, patch

import desktop_commands as desk
import focus_timer as timer
import okolitsa_i18n as ui


class Commands(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(tmp)
        self.enterContext(patch.dict(os.environ, XDG_RUNTIME_DIR=tmp))
        for name in ("THEME_KEY", "THEME", "CATALOG"):
            self.enterContext(patch.object(desk, name, self.root/name))
        self.enterContext(patch.object(timer, "supported", return_value=True))
        self.enterContext(patch.object(timer, "announce"))
        self.enterContext(patch.object(ui, "language", "ru"))

    def test_desktop_commands_are_bounded(self):
        actions = desk.catalogue()
        self.assertEqual(len([key for key in actions if key.startswith("settings/")]), len(desk.SETTINGS))
        self.assertEqual(actions["updates/show"].kind, "updates")
        self.assertFalse(any(row.kind in ("lock", "launch", "focus", "takt", "tool") for row in actions.values()))
        for invalid in ["timer/-1", "timer/0", "timer/181", "timer/1;ls", "shell/run",
                        "settings/foo", "theme/../../x", "niri/quit", "popup/QuickCenterPower", "wall/next"]:
            self.assertIsNone(desk.resolve(invalid), invalid)
        self.assertEqual(desk.resolve("timer/45").value, "45")
        self.assertEqual(desk.resolve("timer/180").value, "180")

    def test_themes_are_rechecked_on_activation(self):
        desk.THEME.touch(mode=0o700)
        desk.THEME_KEY.write_text('{"theme":"omarchy-nord"}')
        theme = {"name":"Nord", "wallpapers":["a","b"],
                 "palette":{"surface":"#123abc","primary":"#aa5500","secondary":"invalid"}}
        desk.CATALOG.write_text(json.dumps({"omarchy-nord":theme, "omarchy-../x":theme,
                                            "omarchy-corrupt":None}))
        actions = desk.catalogue()
        self.assertEqual([k for k in actions if k.startswith("theme/")], ["theme/omarchy-nord"])
        row = desk.describe("theme/omarchy-nord", actions["theme/omarchy-nord"])
        self.assertEqual(row["colors"], ("#123abc","#aa5500"))
        self.assertTrue(row["active"])
        self.assertIn("wall/next", actions)
        self.assertEqual(desk.describe("settings/audio",actions["settings/audio"])["en"], "Sound")
        desk.CATALOG.write_text("[]")
        self.assertIsNone(desk.resolve("theme/omarchy-nord"))
        self.assertIsNone(desk.resolve("wall/next"))

    def test_no_timer_when_service_is_missing(self):
        with patch.object(timer, "supported", return_value=False):
            self.assertFalse(any(s.startswith("timer/") for s in desk.catalogue()))
            self.assertIsNone(desk.resolve("timer/25"))

    def test_manual_end_restores_original_dnd(self):
        stop = threading.Event()
        stop.set()
        with patch.object(timer, "dnd", side_effect=["off","on","on","off"]) as change:
            timer.worker(25, stop)
            self.assertEqual(change.call_args_list,[call("status"),call("on"),call("status"),call("off")])
        with patch.object(timer, "dnd", return_value="on") as change:
            timer.worker(25, stop)
            change.assert_called_once_with("status")
        self.assertFalse(timer.state_file().exists())

    def test_user_override_wins(self):
        with patch.object(timer, "dnd", side_effect=["off","on","off"]) as change, \
                patch.object(threading.Event, "wait", return_value=False):
            timer.worker(15, threading.Event())
            self.assertEqual(change.call_args_list, [call("status"),call("on"),call("status")])
        self.assertFalse(timer.state_file().exists())


if __name__ == "__main__":
    unittest.main()
