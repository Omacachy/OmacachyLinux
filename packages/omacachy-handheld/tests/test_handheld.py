#!/usr/bin/env python3
"""Unit and boundary tests for omacachy-handheld Game Mode scripts and configs."""

import importlib.machinery
import importlib.util
import os
import pathlib
import stat
import subprocess
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
BIN_DIR = ROOT / "bin"


def load_ws_guard():
    path = str(BIN_DIR / "omacachy-handheld-ws-guard")
    loader = importlib.machinery.SourceFileLoader("ws_guard", path)
    spec = importlib.util.spec_from_loader("ws_guard", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


class HandheldPackageTests(unittest.TestCase):
    def test_ws_guard_pure_helpers(self) -> None:
        mod = load_ws_guard()
        self.assertEqual(mod.intercept_mode_for_workspace(1, 1), 0)
        self.assertEqual(mod.intercept_mode_for_workspace(2, 1), 3)
        self.assertEqual(mod.intercept_mode_for_workspace(5, 1), 3)
        self.assertEqual(mod.intercept_mode_for_workspace(3, 3), 0)
        self.assertEqual(mod.parse_workspace_event("workspacev2>>2,2"), 2)
        self.assertEqual(mod.parse_workspace_event("workspacev2>>10,ten"), 10)
        self.assertIsNone(mod.parse_workspace_event("activewindow>>gamescope,Steam"))
        self.assertIsNone(mod.parse_workspace_event("workspacev2>>bad,x"))

        self.assertTrue(
            mod.should_resync_dbus_line(
                "/org/shadowblip/InputPlumber: org.freedesktop.DBus.ObjectManager.InterfacesAdded ('/org/shadowblip/InputPlumber/CompositeDevice0', {})"
            )
        )
        self.assertFalse(
            mod.should_resync_dbus_line(
                "/org/shadowblip/InputPlumber/CompositeDevice0: org.freedesktop.DBus.Properties.PropertiesChanged ('InterceptMode': <uint32 3>)"
            )
        )

    def test_cli_help_and_validation(self) -> None:
        for script in ("omacachy-handheld-gamemode", "omacachy-handheld-ws-guard"):
            res = subprocess.run([str(BIN_DIR / script), "--help"], capture_output=True, text=True, check=True)
            self.assertIn("usage:", res.stdout.lower())
            self.assertIn("examples:", res.stdout.lower())

        bad_gm = subprocess.run(
            [str(BIN_DIR / "omacachy-handheld-gamemode"), "--workspace", "0"],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(bad_gm.returncode, 0)
        self.assertIn("positive integer", bad_gm.stderr)

        bad_ws = subprocess.run(
            [str(BIN_DIR / "omacachy-handheld-ws-guard"), "--workspace", "0"],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(bad_ws.returncode, 0)

    def test_gamemode_dry_run_detects_monitor(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mock_bin = pathlib.Path(tmp) / "bin"
            mock_bin.mkdir()
            hyprctl = mock_bin / "hyprctl"
            hyprctl.write_text(
                '#!/bin/sh\nif [ "$1" = "monitors" ]; then echo \'[{"width":1920,"height":1080,"refreshRate":119.999,"focused":true}]\'; else echo "[]"; fi\n',
                encoding="utf-8",
            )
            hyprctl.chmod(hyprctl.stat().st_mode | stat.S_IEXEC)

            env = os.environ.copy()
            env["PATH"] = f"{mock_bin}:{env['PATH']}"
            env["HYPRLAND_INSTANCE_SIGNATURE"] = "test-sig"
            res = subprocess.run(
                [str(BIN_DIR / "omacachy-handheld-gamemode"), "--dry-run"],
                capture_output=True,
                text=True,
                env=env,
                check=True,
            )
            self.assertIn("STEAM_MULTIPLE_XWAYLANDS=1 gamescope", res.stdout)
            self.assertIn("-W 1920 -H 1080 -w 1920 -h 1080 -r 120", res.stdout)
            self.assertIn("--xwayland-count 2", res.stdout)
            self.assertIn("--steam", res.stdout) if "--steam" in res.stdout else self.assertIn(" -e ", res.stdout)

    def test_gamemode_focuses_existing_gamescope(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mock_bin = pathlib.Path(tmp) / "bin"
            mock_bin.mkdir()
            calls = pathlib.Path(tmp) / "hyprctl.log"
            hyprctl = mock_bin / "hyprctl"
            hyprctl.write_text(
                f'#!/bin/sh\necho "$*" >> "{calls}"\nif [ "$1" = "clients" ]; then echo \'[{{"class":"gamescope"}}]\'; fi\n',
                encoding="utf-8",
            )
            hyprctl.chmod(hyprctl.stat().st_mode | stat.S_IEXEC)

            env = os.environ.copy()
            env["PATH"] = f"{mock_bin}:{env['PATH']}"
            env["HYPRLAND_INSTANCE_SIGNATURE"] = "test-sig"
            subprocess.run(
                [str(BIN_DIR / "omacachy-handheld-gamemode"), "--workspace", "1"],
                capture_output=True,
                text=True,
                env=env,
                check=True,
            )
            log = calls.read_text(encoding="utf-8")
            self.assertIn("eval hl.dispatch(hl.dsp.focus({ workspace = '1' }))", log)

    def test_yaml_and_shell_configs_valid(self) -> None:
        bash_res = subprocess.run(
            ["bash", "-n", str(BIN_DIR / "omacachy-handheld-gamemode"), str(BIN_DIR / "omacachy-apply-handheld")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(bash_res.returncode, 0, bash_res.stderr)

        try:
            import yaml
        except ImportError:
            yaml = None
        if yaml is not None:
            for p in (
                ROOT / "inputplumber" / "capability_maps.d" / "50-omacachy-gpd3.yaml",
                ROOT / "inputplumber" / "default.yaml",
            ):
                data = yaml.safe_load(p.read_text(encoding="utf-8"))
                self.assertIn("version", data)
                self.assertIn("kind", data)


if __name__ == "__main__":
    unittest.main()
