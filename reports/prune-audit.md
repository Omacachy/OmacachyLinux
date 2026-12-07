# Prune audit

Omarchy: `/home/daedalus/development/projects/testbeds/omacachy/omarchy` (version 4.0.0.alpha)

## Coverage

All 172 upstream packages are classified.

## Tiers

| Tier | Count |
|------|-------|
| core | 86 |
| drop | 34 |
| cachy | 28 |
| opt-ime | 8 |
| on-demand | 8 |
| swap | 3 |
| stub | 2 |
| mise | 2 |
| opt-dev | 1 |

## Callers of pruned packages

Runtime callers are what breaks (or must become a stub). Migrations matter because a future `omarchy update` can reinstall a package.

| Package | Tier | Runtime files | Migrations | Where |
|---------|------|---------------|------------|-------|
| aether | stub | 1 | 0 | `default/themed/neovim.lua.tpl` |
| asdcontrol | drop | 1 | 0 | `bin/omarchy-brightness-display-apple` |
| cliamp | drop | 3 | 0 | `config/omarchy/shell.json` `default/hypr/bindings/applications.lua` `shell/plugins/panels/audio/Panel.qml` |
| cmake | opt-dev | 2 | 1 | `default/agents/skills/omarchy-make-app/SKILL.md` `default/agents/skills/omarchy-make-app/templates.md` |
| crun | on-demand | 1 | 0 | `bin/omarchy-models` |
| cups | drop | 9 | 3 | `bin/omarchy-upgrade-to-quattro` `default/omarchy/launcher.hides` `etc/cups/cups-browsed.conf` `etc/cups/cups-files.conf` +5 |
| cups-filters | drop | 0 | 0 |  |
| cups-pk-helper | drop | 0 | 1 |  |
| disktree-bin | stub | 0 | 1 |  |
| docker | on-demand | 18 | 2 | `bin/omarchy-install-docker-dbs` `bin/omarchy-launch-docker-tui` `bin/omarchy-provision-owner` `bin/omarchy-remove-security-sudoless-docker` +14 |
| docker-buildx | on-demand | 0 | 0 |  |
| docker-compose | on-demand | 1 | 0 | `bin/omarchy-windows-vm` |
| dotnet-runtime | drop | 0 | 0 |  |
| fantasi | drop | 1 | 1 | `shell/plugins/local-models/Panel.qml` |
| fcitx5 | opt-ime | 19 | 4 | `bin/omarchy-remove-dictation-superwhisper` `bin/omarchy-restart-xcompose` `bin/omarchy-theme-set` `bin/omarchy-theme-set-fcitx5` +15 |
| fcitx5-chewing | opt-ime | 1 | 1 | `default/input-methods/presets.json` |
| fcitx5-chinese-addons | opt-ime | 1 | 1 | `default/input-methods/presets.json` |
| fcitx5-gtk | opt-ime | 0 | 0 |  |
| fcitx5-hangul | opt-ime | 1 | 1 | `default/input-methods/presets.json` |
| fcitx5-mozc | opt-ime | 1 | 1 | `default/input-methods/presets.json` |
| fcitx5-qt | opt-ime | 0 | 0 |  |
| fcitx5-table-extra | opt-ime | 1 | 0 | `default/input-methods/presets.json` |
| flowtunes | drop | 0 | 1 |  |
| folio | swap | 15 | 2 | `bin/omarchy-cmd-terminal-cwd` `bin/omarchy-dock` `bin/omarchy-install-gaming-retroarch` `bin/omarchy-launch-files` +11 |
| ghostscript | drop | 0 | 1 |  |
| herdr | mise | 24 | 4 | `applications/Herdr.desktop` `bin/omarchy-agent-integrate-herdr` `bin/omarchy-install-ai-herdr` `bin/omarchy-launch-terminal-herdr` +20 |
| hype | drop | 2 | 1 | `config/omarchy/shell.json` `default/agents/skills/omarchy-make-app/SKILL.md` |
| kmscon | drop | 3 | 1 | `bin/omarchy-provision-owner` `install/provisioning/kmscon.sh` `install/provisioning/progress-icon.sh` |
| libyaml | drop | 1 | 0 | `bin/omarchy-install-dev-env` |
| libreoffice-fresh | drop | 1 | 0 | `default/omarchy/launcher.hides` |
| localsend | drop | 5 | 0 | `bin/omarchy-menu-share` `default/hypr/apps/localsend.lua` `default/nautilus-python/extensions/localsend.py` `default/omarchy/omarchy-menu.jsonc` +1 |
| mariadb-libs | drop | 0 | 0 |  |
| monologue | drop | 1 | 1 | `config/omarchy/shell.json` |
| gnome-disk-utility | drop | 1 | 0 | `default/hypr/helpers.lua` |
| obsidian | drop | 5 | 0 | `bin/omarchy-theme-set-obsidian` `bin/omarchy-upgrade-to-quattro` `default/agents/skills/omarchy/hyprland.md` `default/hypr/bindings/applications.lua` +1 |
| omacalc | drop | 3 | 1 | `config/omarchy/shell.json` `default/hypr/apps/system.lua` `default/hypr/bindings/applications.lua` |
| omacut | drop | 3 | 0 | `bin/omarchy-capture-screenrecording` `bin/omarchy-chromium-ytdlp-host` `shell/services/AppLibrary.qml` |
| omawrite | drop | 3 | 0 | `config/omarchy/shell.json` `default/hypr/bindings/applications.lua` `default/hypr/windows.lua` |
| omarchy-local-ai | on-demand | 3 | 4 | `bin/omarchy-apply-gpu-memory` `bin/omarchy-models` `shell/plugins/local-models/Models.qml` |
| omarchy-power-profiles-daemon | swap | 8 | 4 | `bin/omarchy-reinstall-pkgs` `bin/omarchy-upgrade-to-quattro` `default/systemd/system/omarchy-powerprofiles-floor.service` `install/config/enable-services.sh` +4 |
| omarchy-themes-intros | drop | 1 | 1 | `bin/omarchy-theme-set` |
| omarchy-themes-loops | drop | 1 | 2 | `bin/omarchy-theme-set` |
| papers | drop | 5 | 4 | `default/agents/skills/omarchy-make-theme/SKILL.md` `default/applications/mimeapps.list` `default/hypr/apps/system.lua` `shell/plugins/background/Background.qml` +1 |
| pi-coding-agent | mise | 7 | 2 | `bin/omarchy-default-agent` `default/agents/pi/extensions/backdrop.ts` `default/agents/pi/extensions/footer.ts` `default/agents/pi/extensions/subagent/agents.ts` +3 |
| pinta | drop | 0 | 0 |  |
| podman | on-demand | 1 | 0 | `bin/omarchy-models` |
| postgresql-libs | drop | 0 | 0 |  |
| python-poetry-core | drop | 0 | 0 |  |
| qemu-user-static-binfmt | drop | 0 | 0 |  |
| ruby | drop | 4 | 0 | `bin/omarchy-install-dev-env` `bin/omarchy-remove-dev-env` `default/agents/skills/omarchy/apps.md` `default/omarchy/omarchy-menu.jsonc` |
| signed | drop | 0 | 0 |  |
| superwhisper-bin | on-demand | 12 | 2 | `bin/omarchy-default-dictation` `bin/omarchy-dictation-superwhisper` `bin/omarchy-install-dictation-superwhisper` `bin/omarchy-provision-first-run` +8 |
| system-config-printer | drop | 0 | 1 |  |
| tldr | swap | 0 | 0 |  |
| tobi-try | drop | 1 | 0 | `default/bash/init` |
| ufw-docker | on-demand | 2 | 1 | `bin/omarchy-upgrade-to-quattro` `install/config/firewall.sh` |
| yt-dlp | drop | 6 | 1 | `bin/omarchy-chromium-ytdlp-host` `bin/omarchy-install-chromium-ytdlp` `config/chrome-flags.conf` `config/chromium-flags.conf` +2 |
| zbar | drop | 0 | 1 |  |
