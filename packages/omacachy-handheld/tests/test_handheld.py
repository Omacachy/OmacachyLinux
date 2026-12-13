#!/usr/bin/env python3
"""Unit and boundary tests for omacachy-handheld Game Mode scripts and configs."""

import importlib.machinery
import importlib.util
import json
import os
import pathlib
import shutil
import socket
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
        self.assertEqual(mod.intercept_mode_for_workspace(10), 0)
        self.assertEqual(mod.intercept_mode_for_workspace(1), 3)
        self.assertEqual(mod.intercept_mode_for_workspace(9), 3)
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
        nm_on = mod.parse_night_mode_state("GAMESCOPE_COLOR_NIGHT_MODE(CARDINAL) = 1065353216, 1032730852, 1064514355")
        self.assertIsNotNone(nm_on)
        assert nm_on is not None
        self.assertTrue(nm_on[0])
        self.assertAlmostEqual(nm_on[1], 1.0, places=3)
        kelvin = mod.night_mode_kelvin(nm_on[1], nm_on[2])
        self.assertGreaterEqual(kelvin, 2700)
        self.assertLessEqual(kelvin, 4500)

        nm_off = mod.parse_night_mode_state("GAMESCOPE_COLOR_NIGHT_MODE(CARDINAL) = 0, 1032730852, 1064514355")
        self.assertIsNotNone(nm_off)
        assert nm_off is not None
        self.assertFalse(nm_off[0])
        self.assertIsNone(mod.parse_night_mode_state("GAMESCOPE_COLOR_NIGHT_MODE:  not found."))
        self.assertEqual(mod.night_mode_kelvin(1.0, 0.0), 2700)
        self.assertEqual(mod.night_mode_kelvin(0.0, 0.0), 6000)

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
                [str(BIN_DIR / "omacachy-handheld-gamemode")],
                capture_output=True,
                text=True,
                env=env,
                check=True,
            )
            log = calls.read_text(encoding="utf-8")
            self.assertIn("eval hl.dispatch(hl.dsp.focus({ workspace = '10' }))", log)

    def _write_exec(self, path: pathlib.Path, content: str) -> None:
        path.write_text(content, encoding="utf-8")
        path.chmod(path.stat().st_mode | stat.S_IEXEC)

    def _setup_gamemode_mocks(
        self, tmp: str, *, nmcli_script: str, gamescope_log: pathlib.Path, notify_log: pathlib.Path
    ) -> dict[str, str]:
        root = pathlib.Path(tmp)
        mock_bin = root / "bin"
        mock_bin.mkdir()
        runtime_dir = root / "run"
        runtime_dir.mkdir()
        state_dir = root / "state"
        data_dir = root / "data"
        home_dir = root / "home"
        home_dir.mkdir()

        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.bind(str(runtime_dir / "wayland-7"))

        self._write_exec(
            mock_bin / "hyprctl",
            '#!/bin/sh\nif [ "$1" = "monitors" ]; then echo \'[{"width":1920,"height":1080,"refreshRate":120,"focused":true}]\'; else echo "[]"; fi\n',
        )
        self._write_exec(mock_bin / "nmcli", nmcli_script)
        self._write_exec(mock_bin / "notify-send", f'#!/bin/sh\necho "$*" >> "{notify_log}"\n')
        self._write_exec(
            mock_bin / "gamescope",
            f'#!/bin/sh\necho "WAYLAND_DISPLAY=$WAYLAND_DISPLAY ARGS=$*" >> "{gamescope_log}"\n',
        )
        self._write_exec(
            mock_bin / "steam",
            f"""#!/bin/sh
mkdir -p "{data_dir}/Steam/logs" "{data_dir}/Steam/ubuntu12_32" "{data_dir}/Steam/package"
cat > "{data_dir}/Steam/logs/updateui_child.txt" <<'EOF'
[2026-12-13 21:26:39] Set status message: Downloading update (50,699 of 504,927 KB)...
[2026-12-13 21:26:39] Set percent complete: 42
EOF
sleep 1.3
echo ELF > "{data_dir}/Steam/ubuntu12_32/steamui.so"
touch "{data_dir}/Steam/package/steam_client_steamdeck_stable_ubuntu12.installed"
""",
        )
        self._write_exec(mock_bin / "pgrep", "#!/bin/sh\nexit 1\n")

        env = os.environ.copy()
        env["PATH"] = f"{mock_bin}:{env['PATH']}"
        env["HOME"] = str(home_dir)
        env["XDG_RUNTIME_DIR"] = str(runtime_dir)
        env["XDG_STATE_HOME"] = str(state_dir)
        env["XDG_DATA_HOME"] = str(data_dir)
        env["HYPRLAND_INSTANCE_SIGNATURE"] = "test-sig"
        env.pop("WAYLAND_DISPLAY", None)
        sock.close()
        return env

    def test_gamemode_waits_for_network_before_bootstrap_and_resolves_wayland(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            gamescope_log = pathlib.Path(tmp) / "gamescope.log"
            notify_log = pathlib.Path(tmp) / "notify.log"
            zenity_log = pathlib.Path(tmp) / "zenity.log"
            count_file = pathlib.Path(tmp) / "nmcli.count"
            nmcli_script = f"""#!/bin/sh
n=0
[ -f "{count_file}" ] && n=$(cat "{count_file}")
n=$((n + 1))
echo "$n" > "{count_file}"
if [ "$n" -lt 2 ]; then
  echo "disconnected:none"
else
  echo "connected:full"
fi
"""
            env = self._setup_gamemode_mocks(
                tmp, nmcli_script=nmcli_script, gamescope_log=gamescope_log, notify_log=notify_log
            )
            self._write_exec(
                pathlib.Path(tmp) / "bin" / "zenity",
                f'#!/bin/sh\ncat >> "{zenity_log}"\n',
            )
            env["OMACACHY_GAMEMODE_POLL_INTERVAL"] = "1"
            env["OMACACHY_GAMEMODE_NET_TIMEOUT"] = "5"

            res = subprocess.run([str(BIN_DIR / "omacachy-handheld-gamemode")], capture_output=True, text=True, env=env)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("Steam Game Mode waiting for Wi-Fi", notify_log.read_text(encoding="utf-8"))
            self.assertIn("WAYLAND_DISPLAY=wayland-7", gamescope_log.read_text(encoding="utf-8"))
            ztext = zenity_log.read_text(encoding="utf-8")
            self.assertIn("Downloading update (50,699 of 504,927 KB)...", ztext)
            self.assertIn("42", ztext)
            self.assertIn("100", ztext)
            log_text = (pathlib.Path(tmp) / "state" / "omacachy-handheld" / "gamemode.log").read_text(encoding="utf-8")
            self.assertIn("waiting for connectivity", log_text)
            self.assertIn("bootstrap complete", log_text)
            self.assertIn("Launching Game Mode", log_text)

    def test_gamemode_times_out_when_offline_prebootstrap(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            gamescope_log = pathlib.Path(tmp) / "gamescope.log"
            notify_log = pathlib.Path(tmp) / "notify.log"
            env = self._setup_gamemode_mocks(
                tmp,
                nmcli_script="#!/bin/sh\necho disconnected:none\n",
                gamescope_log=gamescope_log,
                notify_log=notify_log,
            )
            env["OMACACHY_GAMEMODE_POLL_INTERVAL"] = "1"
            env["OMACACHY_GAMEMODE_NET_TIMEOUT"] = "1"

            res = subprocess.run([str(BIN_DIR / "omacachy-handheld-gamemode")], capture_output=True, text=True, env=env)
            self.assertEqual(res.returncode, 1)
            self.assertFalse(gamescope_log.exists())
            log_text = (pathlib.Path(tmp) / "state" / "omacachy-handheld" / "gamemode.log").read_text(encoding="utf-8")
            self.assertIn("Timed out waiting for network after 1s", log_text)

    def test_gamemode_launches_offline_once_steam_bootstrapped(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            gamescope_log = pathlib.Path(tmp) / "gamescope.log"
            notify_log = pathlib.Path(tmp) / "notify.log"
            env = self._setup_gamemode_mocks(
                tmp,
                nmcli_script="#!/bin/sh\necho disconnected:none\n",
                gamescope_log=gamescope_log,
                notify_log=notify_log,
            )
            steamui = pathlib.Path(env["XDG_DATA_HOME"]) / "Steam" / "ubuntu12_32" / "steamui.so"
            steamui.parent.mkdir(parents=True)
            steamui.write_bytes(b"ELF")

            res = subprocess.run([str(BIN_DIR / "omacachy-handheld-gamemode")], capture_output=True, text=True, env=env)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertFalse(notify_log.exists())
            self.assertIn("bootstrapped=yes", (pathlib.Path(tmp) / "state" / "omacachy-handheld" / "gamemode.log").read_text(encoding="utf-8"))
            self.assertIn("steam -gamepadui -steamos3", gamescope_log.read_text(encoding="utf-8"))
            self.assertTrue((pathlib.Path(env["XDG_DATA_HOME"]) / "Steam" / ".cef-enable-remote-debugging").exists())

    def test_steamos_priv_write_and_backlight_rule(self) -> None:
        priv = BIN_DIR / "steamos-priv-write"
        for args in (
            [],
            ["/etc/passwd", "10"],
            ["/sys/class/backlight/../power/brightness", "10"],
            ["/sys/class/backlight/amdgpu_bl1/brightness", "notanint"],
        ):
            res = subprocess.run([str(priv), *args], capture_output=True, text=True)
            self.assertNotEqual(res.returncode, 0)

        rule = (ROOT / "udev" / "90-omacachy-backlight.rules").read_text(encoding="utf-8")
        self.assertIn('SUBSYSTEM=="backlight"', rule)
        self.assertIn("chgrp video", rule)
        self.assertIn("chmod g+w", rule)

    def test_apply_handheld_provisions_decky_and_preserves_settings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            mock_bin = root / "bin"
            mock_bin.mkdir()
            sysroot = root / "sysroot"
            user_home = root / "home" / "decktest"
            settings_file = user_home / "homebrew" / "settings" / "SimpleDeckyTDP" / "settings.json"
            settings_file.parent.mkdir(parents=True)
            settings_file.write_text('{"tdp": 15}', encoding="utf-8")

            staged_plugin = sysroot / "usr" / "share" / "decky-loader" / "plugins" / "SimpleDeckyTDP"
            staged_plugin.mkdir(parents=True)
            (staged_plugin / "plugin.json").write_text('{"name":"SimpleDeckyTDP"}', encoding="utf-8")

            ws_plugin_src = ROOT / "omarchy" / "plugins" / "omacachy.workspaces"
            ws_plugin_dest = sysroot / "usr" / "share" / "omacachy-handheld" / "omarchy" / "plugins" / "omacachy.workspaces"
            shutil.copytree(ws_plugin_src, ws_plugin_dest)
            default_shell_json = sysroot / "usr" / "share" / "omarchy" / "config" / "omarchy" / "shell.json"
            default_shell_json.parent.mkdir(parents=True)
            default_shell_json.write_text(
                '{"version":1,"idle":{"lock":300},"bar":{"layout":{"left":[{"id":"omarchy.menu"},{"id":"omarchy.workspaces"}]}}}\n',
                encoding="utf-8",
            )

            systemctl_log = root / "systemctl.log"
            self._write_exec(
                mock_bin / "getent",
                f'#!/bin/sh\nif [ "$1" = "passwd" ] && [ "$2" = "decktest" ]; then echo "decktest:x:1000:1000::{user_home}:/bin/bash"; exit 0; fi\nexit 2\n',
            )
            self._write_exec(
                mock_bin / "id",
                '#!/bin/sh\nif [ "$1" = "-gn" ] && [ "$2" = "decktest" ]; then echo "decktest"; exit 0; fi\nexec /usr/bin/id "$@"\n',
            )
            self._write_exec(
                mock_bin / "systemctl",
                f'#!/bin/sh\necho "$*" >> "{systemctl_log}"\nif [ "$1" = "list-unit-files" ]; then echo "unit.service enabled"; fi\nexit 0\n',
            )
            # fakeroot intercepts chown syscall cleanly, and stubbing /bin/chown avoids unknown fake username lookups.
            self._write_exec(mock_bin / "chown", "#!/bin/sh\nexit 0\n")
            self._write_exec(
                mock_bin / "install",
                """#!/bin/bash
# Drop -o/-g user/group args for non-passwd test user while preserving real install behavior.
args=""
skip=0
for a in "$@"; do
  if [ "$skip" = "1" ]; then skip=0; continue; fi
  case "$a" in
    -o|-g) skip=1 ;;
    *) args="$args $(printf '%q' "$a")" ;;
  esac
done
eval "exec /usr/bin/install $args"
""",
            )

            env = os.environ.copy()
            env["PATH"] = f"{mock_bin}:{env['PATH']}"
            env["OMACACHY_HANDHELD_SYSROOT"] = str(sysroot)

            res = subprocess.run(
                ["fakeroot", str(BIN_DIR / "omacachy-apply-handheld"), "--user", "decktest"],
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(res.returncode, 0, res.stderr)

            decky_conf = (sysroot / "etc" / "omacachy-handheld" / "decky.conf").read_text(encoding="utf-8")
            self.assertIn("UNPRIVILEGED_USER=decktest\n", decky_conf)
            self.assertIn(f"UNPRIVILEGED_PATH={user_home}/homebrew\n", decky_conf)
            self.assertIn(f"PRIVILEGED_PATH={user_home}/homebrew\n", decky_conf)
            self.assertIn("LOG_LEVEL=INFO\n", decky_conf)

            for sub in ("plugins", "services", "settings", "logs", "data"):
                self.assertTrue((user_home / "homebrew" / sub).is_dir())
            self.assertTrue((user_home / "homebrew" / "plugins" / "SimpleDeckyTDP" / "plugin.json").is_file())
            self.assertEqual(settings_file.read_text(encoding="utf-8"), '{"tdp": 15}')
            self.assertTrue((user_home / ".local" / "share" / "Steam" / ".cef-enable-remote-debugging").exists())

            sys_log = systemctl_log.read_text(encoding="utf-8")
            for unit in (
                "inputplumber.service",
                "inputplumber-suspend.service",
                "steamos-manager.service",
                "decky-loader.service",
            ):
                self.assertIn(f"enable {unit}", sys_log)
            self.assertIn("disable hhd@decktest.service", sys_log)

            installed_ws_qml = user_home / ".config" / "omarchy" / "plugins" / "omacachy.workspaces" / "Workspaces.qml"
            self.assertTrue(installed_ws_qml.is_file())
            self.assertIn("base + 10", installed_ws_qml.read_text(encoding="utf-8"))
            shell_cfg_path = user_home / ".config" / "omarchy" / "shell.json"
            shell_cfg = json.loads(shell_cfg_path.read_text(encoding="utf-8"))
            self.assertEqual(shell_cfg["bar"]["layout"]["left"][1]["id"], "omacachy.workspaces")
            self.assertEqual(shell_cfg["idle"]["lock"], 300)

            # Re-running with customized shell.json swaps omarchy.workspaces while keeping other settings intact.
            shell_cfg["idle"]["lock"] = 999
            shell_cfg["bar"]["layout"]["left"][1]["id"] = "omarchy.workspaces"
            shell_cfg_path.write_text(json.dumps(shell_cfg), encoding="utf-8")
            res2 = subprocess.run(
                ["fakeroot", str(BIN_DIR / "omacachy-apply-handheld"), "--user", "decktest"],
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(res2.returncode, 0, res2.stderr)
            shell_cfg2 = json.loads(shell_cfg_path.read_text(encoding="utf-8"))
            self.assertEqual(shell_cfg2["bar"]["layout"]["left"][1]["id"], "omacachy.workspaces")
            self.assertEqual(shell_cfg2["idle"]["lock"], 999)

    def test_yaml_and_shell_configs_valid(self) -> None:
        pkgs_root = ROOT.parent
        repo_root = pkgs_root.parent
        bash_res = subprocess.run(
            [
                "bash",
                "-n",
                str(BIN_DIR / "omacachy-handheld-gamemode"),
                str(BIN_DIR / "omacachy-apply-handheld"),
                str(BIN_DIR / "steamos-priv-write"),
                str(ROOT / "PKGBUILD"),
                str(ROOT / "omacachy-handheld.install"),
                str(pkgs_root / "ryzenadj" / "PKGBUILD"),
                str(pkgs_root / "decky-loader" / "PKGBUILD"),
                str(pkgs_root / "simple-decky-tdp" / "PKGBUILD"),
                str(pkgs_root / "simple-decky-tdp" / "simple-decky-tdp.install"),
                str(repo_root / "tools" / "build-packages"),
                str(repo_root / "tools" / "publish-repo"),
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(bash_res.returncode, 0, bash_res.stderr)

        service = (pkgs_root / "decky-loader" / "decky-loader.service").read_text(encoding="utf-8")
        self.assertIn("ConditionPathExists=/etc/omacachy-handheld/decky.conf", service)
        self.assertIn("EnvironmentFile=/etc/omacachy-handheld/decky.conf", service)
        self.assertIn("ExecStart=/usr/lib/decky-loader/PluginLoader", service)
        for pkg in ("decky-loader", "simple-decky-tdp"):
            self.assertIn("options=('!strip')", (pkgs_root / pkg / "PKGBUILD").read_text(encoding="utf-8"))

        hypr_lua = (ROOT / "hypr" / "omacachy-handheld.lua").read_text(encoding="utf-8")
        self.assertIn('workspace = "10"', hypr_lua)
        self.assertIn('workspace = "m-1"', hypr_lua)
        self.assertIn('workspace = "m+1"', hypr_lua)
        self.assertIn("persistent = true", hypr_lua)
        self.assertIn('"1", "10"', hypr_lua)

        ws_manifest = json.loads((ROOT / "omarchy" / "plugins" / "omacachy.workspaces" / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(ws_manifest["id"], "omacachy.workspaces")
        self.assertEqual(ws_manifest["omarchy"]["clonedFrom"], "omarchy.workspaces")
        ws_qml = (ROOT / "omarchy" / "plugins" / "omacachy.workspaces" / "Workspaces.qml").read_text(encoding="utf-8")
        self.assertIn("base + 6, base + 7, base + 8, base + 9, base + 10", ws_qml)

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
