#!/usr/bin/env python3
"""Exercise the theme provider without touching the real Niri session."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import desktop_commands as desk
import okolitsa_i18n as ui


class Commands(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(tmp)
        self.enterContext(patch.dict(os.environ, XDG_RUNTIME_DIR=tmp))
        for name in ("THEME_KEY", "THEME", "CATALOG"):
            self.enterContext(patch.object(desk, name, self.root/name))
        self.enterContext(patch.object(ui, "language", "ru"))

    def test_no_desktop_or_timer_exports(self):
        self.assertEqual(desk.catalogue(), {})
        for invalid in ["timer/25", "timer/stop", "settings/audio", "niri/screenshot",
                        "shell/run", "theme/../../x", "popup/QuickCenterPower", "wall/next"]:
            self.assertIsNone(desk.resolve(invalid))
            self.assertEqual(desk.main(["run",invalid]),2)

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
        self.assertEqual(set(actions), {"wall/next","wall/prev","theme/omarchy-nord"})
        with patch.object(desk.subprocess, "run") as run:
            self.assertEqual(desk.main(["run", "theme/omarchy-nord"]), 0)
            run.assert_called_once_with([desk.THEME, "set", "omarchy-nord"], check=True, timeout=12)
        desk.CATALOG.write_text("[]")
        self.assertIsNone(desk.resolve("theme/omarchy-nord"))
        self.assertIsNone(desk.resolve("wall/next"))

if __name__ == "__main__":
    unittest.main()
