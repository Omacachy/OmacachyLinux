# Package pruning

Covers both Omarchy's default set and CachyOS's default install. It extends section 2.4 of `PLAN.md`.

- **Source of truth:** `profiles/omarchy-packages.tsv`. It assigns one tier to each of the 172 upstream packages.
- **Evidence:** `tools/prune-audit` writes `reports/prune-audit.md`. It lists every file that calls each pruned package, plus the migrations that could reinstall one. It exits 1 when a new Omarchy release adds or removes a package the manifest doesn't know, so a rebase can't quietly pull bloat back in.

## 1. Omarchy already has most of the mechanism

You don't need to invent stubs. Upstream already has the pieces:

| Mechanism | Where | What it does |
|-----------|-------|--------------|
| Preinstalls opt-out | `bin/omarchy-remove-preinstalls`, marker `~/.local/state/omarchy/preinstalls-removed` | Drops 13 apps (LibreOffice, Obsidian, Pinta, Aether, cliamp, omacut, omacalc, omawrite, monologue, hype, signed, fantasi, flowtunes), all web apps and TUIs, and the default mise tools. |
| Binding gate | `default/hypr/helpers.lua` `o.preinstalled_bindings_enabled()` | Turns off the app keybindings (Super+Shift+O/W/Q, Tmux, Herdr, cliamp) and the region web-app bindings while that marker exists. |
| Install on first launch | `bin/omarchy-install-and-launch <name> <pkgs> <desktop-id>` | Installs in a floating terminal, then launches. This is the stub primitive. |
| Install menu | `omarchy-install-*` (47 commands), `install.*` menu entries | AI tools, editors, browsers, gaming, services. Already opt-in. |
| Lazy AI CLIs | `etc/mise/conf.d/omarchy-tools.toml` | About 30 agent CLIs declared `lazy = true`: nothing downloads until first run, but every shim exists from day one. |

So the job is to **reverse the default**. Ship the preinstalls-removed state, and keep the bindings and dock icons as stubs instead of removing them.

## 2. Omarchy prune

| Tier | Count | Packages | Known installed size* |
|------|------:|----------|----------------------:|
| core | 88 | Hyprland, Quickshell, uwsm, plain, omaview, omasnap, owe, papers, SDDM, Plymouth, fonts, CLI basics | n/a |
| cachy | 28 | Already in CachyOS's base install: leave them off our list | n/a |
| **stub** | 2 | aether (theme designer), disktree (disk usage TUI) | Omarchy repo |
| **mise** | 2 | pi-coding-agent → mise `pi`, herdr → mise `herdr`. The ~25 agent CLIs Omarchy declares as lazy mise tools also get no shims until picked (section 2.3). | n/a |
| **on-demand** | 8 | superwhisper-bin (dictation installer), omarchy-local-ai, podman and crun (`omarchy models` installs them), docker, docker-buildx, docker-compose and ufw-docker (_Install > Development > Docker_, patch 0007) | ≈ 302 MiB known |
| **opt-dev** | 1 | cmake (for building Omarchy apps) | ≈ 106 MiB |
| opt-ime | 8 | fcitx5 and 7 addons | ≈ 97 MiB |
| drop | 32 | **Removed by you, no stub:** libreoffice-fresh, obsidian, localsend, yt-dlp, cliamp, omacalc, omawrite, omacut, signed, pinta, fantasi, flowtunes, hype, monologue. **Printing:** cups, cups-filters, cups-pk-helper, ghostscript, system-config-printer. **Apple displays:** asdcontrol. **Dev libraries:** ruby, libyaml, mariadb-libs, postgresql-libs, python-poetry-core, tobi-try. **Theme videos:** omarchy-themes-intros, omarchy-themes-loops (the themes stay). **Also:** dotnet-runtime (only Pinta needed it), kmscon (first-boot owner form, unused with Calamares), qemu-user-static-binfmt, zbar (no callers) | ≈ 750 MiB known (LibreOffice is 446); 9 more are Omarchy-repo packages |
| swap | 3 | folio → strata (section 5) · tldr → tealdeer (same `tldr` command; CachyOS's fish config already depends on tealdeer, and the two conflict) · omarchy-power-profiles-daemon → power-profiles-daemon (the fork exists for ARM) | n/a |

\* Sizes come from `pacman -Si` against the CachyOS repos and count the package alone. They leave out dependencies and the roughly 20 packages only the Omarchy repo carries, so the real savings are higher. **At least 1.3 GiB of directly listed packages are not installed by default.**

### 2.1 Removed apps: `patches/0003-Drop-the-preinstalled-apps-omacachy-does-not-ship.patch`

| App | Was wired into | Patch 0003 |
|-----|----------------|------------|
| omacalc | `Super+Shift+Q`, `XF86Calculator`, dock | Bound only when `omacalc` is installed, then unpinned. Kept as guarded binds because Omarchy's keybinding menu pairs the two calculator chords. |
| omawrite | `Super+Shift+W`, dock, default for `text/markdown` | Unbound and unpinned. Markdown falls back to the `text/plain` editor (Plain). |
| obsidian | `Super+Shift+O` | Unbound. The theme hook for it is a no-op when it's absent. |
| cliamp, hype, monologue | Dock, plus `Super+Shift+Alt+M` for cliamp | Unbound and unpinned. The dock is now Strata, browser, terminal. |
| localsend | Share menu and `Super+Ctrl+S` | Menu and binding appear only when `localsend` is installed. |
| omacut | "Cut" action on the screen-recording notification | Action removed. |
| yt-dlp | Chromium/Chrome `--load-extension` | Extension no longer loaded. The native-host registration stays and does nothing. |
| fantasi | Local-models panel | Left alone: that panel belongs to opt-ai. |
| libreoffice, pinta, signed, flowtunes | Nothing outside the package lists | Nothing to change. |

Orphaned catalog strings ("Obsidian", "Omawrite", "Music TUI", the recording "Cut" action) were removed from all 50 locales. `translation-manifest.json` was regenerated with Omarchy's own `scripts/i18n-sync.py manifest`.

**Checked:** all three patches apply in order to upstream `fee089f16`. `./test/cli` and these 14 shell suites pass: browser-handoff, camera, chromium-extensions, chromium-ytdlp, default-apps, dock, platform-app-hooks, preinstalls, theme-templates, video-decode, windows-vm-compose, i18n, menu, terminal-cwd. Two failures are **pre-existing** and happen on unmodified upstream in this environment too: `keybindings-menu` ("keybinding descriptions show in the Omarchy language") and `brave-widevine` (`omarchy-install-video-decode: command not found`). **Not checked:** a live Hyprland session.

**Not handled:** Omaview's `E` key still offers "trim in Omacut". That's inside the Omaview app itself, not Omarchy's config.

### 2.3 AI is opt-in: `patches/0004-Make-AI-opt-in-installed-through-mise-launched-once-.patch`

Nothing AI is installed, shimmed or launchable on a fresh install. Everything arrives when you pick it.

| Piece | Upstream | Patch 0004 |
|-------|----------|------------|
| Agent CLIs (claude, codex, opencode, grok, copilot, cursor-agent, amp, kimi, qwen…) | ~25 lazy tools declared in `/etc/mise/conf.d/omarchy-tools.toml`, each with a shim from day one | New users start **opted out** through `/etc/skel/.config/mise/miserc.toml`. That is the same `ignored_config_paths` line upstream's _Remove Preinstalls_ writes, so it's a path upstream already tests. No shims exist until an agent is picked. `omarchy-default-agent` then runs `mise use -g <agent>`, and `omarchy-mise-default-tools enable` restores upstream's set. |
| Pi | Base package `pi-coding-agent`, always "installed" | mise tool `pi`, installed like any other agent. The local model, which opens in Pi, installs it too. |
| Herdr | Base package, `Super+Ctrl+Return`, launcher, _Learn > Herdr_ | mise tool `herdr`. The bindings and the Learn entry appear only once `herdr` is on PATH. Herdr Desktop keeps its own installer and launcher. |
| Superwhisper | Base package and preselected dictation backend, set up at first login | Not installed, and no dictation backend is preselected. _Setup > Defaults > Dictation_ installs one. |
| omarchy-local-ai | Base package | `omarchy models use` or `pair` installs it (sudo in a terminal, polkit from the panel). Background reads never install it (patch 0043). |
| Agent skills and config | Omarchy's skills linked into `~/.agents`, `~/.claude`, `~/.codex`, `~/.gemini`, `~/.hermes` and `~/.pi`, plus an empty `~/.agents/AGENTS.md` linked into each, Pi's defaults and `~/.config/opencode`, for every new user | Skills are project-scoped in `~/development/sandbox/omacachy` (`.agents/skills`, `.claude/skills`). `AGENTS.md`, Pi's and OpenCode's defaults appear only when that agent is picked as the default. A migration cleans up existing installs, keeping anything the user wrote (patch 0044). |
| Launchers | Agent, Herdr and ChatGPT (DeepSeek and Qwen for the cn region) seeded on every install | Moved to the template directory. The first installed agent brings the Agent launcher, alongside its own per-agent launcher (`omarchy-agent-launcher`). |
| Bar | Agents and Local Models widgets in the default bar | Removed from the default layout, and can be added back in the shell settings. |

The opt-out also removes the shims for the non-AI tools in Omarchy's set: basecamp, gh, ghui, hey-cli, hunk, node, cf, playwright and uv. They install on demand like the agents do, and node comes along automatically for npm-backed agents.

**Tests:** the opt-out route reuses upstream's covered path. Tests that encoded the old defaults were updated to the new rule rather than weakened:
- Pi and the local model install through mise.
- No dictation default ships.
- The calculator and Herdr keys are bound only when the app is installed.
- Tmux replaces Calculator as the non-web-app region hotkey.

37 shell test files and `./test/cli` pass. The only failure is the `keybindings-menu` translation case, which fails on upstream too. **Not checked:** a live session, meaning picking an agent from the menu, `mise use -g` against the real registry, and the launcher appearing afterwards.

**Shell shortcuts:** `patches/0011-Drop-the-agent-shortcut-aliases-from-bash.patch` removes Omarchy's bash aliases `a`, `c`, `cx` (Claude in auto-permission mode), `cy` (Codex with auto-approve), `h` (Herdr), `ic`, `ix` and `icx`. `packages/omacachy-fish` leaves out the fish equivalents. The `tdl` and `tdlm` tmux layouts stay; they run whatever command you pass them.

**Gap:** installing `herdr` with mise by hand doesn't add the terminal-Herdr launcher, because nothing runs after a manual `mise use`. Its keybinding appears after a Hyprland reload.

### 2.4 Printing, Apple displays, browsers: `patches/0005-Enable-printing-and-Docker-only-where-installed.patch`

- **Install bug found and fixed:** `install/config/enable-services.sh` ran `systemctl enable cups.service` and `docker.socket` unconditionally under `bash -e`. With CUPS dropped and Docker opt-in, that would have **aborted the install**. Patch 0005 enables each only when its unit file exists. `cups-down-migration`, `setup-form` and the brightness tests pass.
- **Apple display brightness:** `omarchy-brightness-display` now takes the Apple path only when `asdcontrol` is installed, and otherwise falls through to DDC.
- **Printing later:** `pacman -S cups cups-filters system-config-printer && systemctl enable --now cups`.

**Browsers (your decision): Google Chrome is the default, as upstream ships it. Chromium is not installed.** _Install > Browser_ offers Chromium, **Ungoogled Chromium** (added by `patches/0006-Offer-Ungoogled-Chromium-as-an-installable-browser.patch`), Brave, Brave Origin, Edge, Firefox and Zen.

- `ungoogled-chromium-bin` comes from the CachyOS repo and is x86_64 only, so its entry shows only on x86. Its package contents were checked from the local pacman cache: it ships Arch's Chromium launcher, which reads `~/.config/chromium-flags.conf`, plus `/usr/bin/chromium` and `chromium.desktop`. Omarchy's Chromium flags, theming and default-browser handling therefore apply to it unchanged, and it appears as "Chromium" under _Setup > Defaults > Browser_.
- **Chrome can sit alongside either one.** Chromium and Ungoogled Chromium conflict: each menu entry is greyed out while either is installed, and `omarchy install browser ungoogled-chromium` refuses rather than replace an installed Chromium.
- **Lag:** Ungoogled is 156 against Chromium 158 (checked 2026-11-23), so it gets security fixes later.
- **Not checked:** that it honours the policies in `/etc/chromium/policies/managed`, and a live install.
- **Tests:** platform-app-hooks, default-apps, menu, menu-guards, browser-policy-dir, chromium-extensions, browser-handoff, i18n and `./test/cli` pass. The new refusal branch was exercised with stubs. Only the English menu label was added, so the other 49 locales will show it as an untranslated string until Omarchy's translation pipeline catches up.

### 2.5 Development tools: `patches/0007-Install-Docker-on-demand.patch`

mise stays core, and every _Install > Development_ language (Ruby/Rails, Node, Go, Python, Rust, Zig…) installs through it.

| Package | What it was for | Now |
|---------|-----------------|-----|
| docker, docker-buildx, docker-compose, ufw-docker | Docker preinstalled with its daemon socket enabled | **On demand.** `omarchy-install-docker` (_Install > Development > Docker_) installs them plus `lazydocker` (so the `Super+Shift+D` TUI binding appears), applies the container firewall rules and enables the socket. _Docker DB_ runs it first if Docker is missing. |
| ruby | "a base Ruby even if one is not installed via mise". Nothing in Omarchy calls it. | Dropped. |
| libyaml | Ruby build dependency | Dropped; the Rails installer adds it itself. |
| mariadb-libs, postgresql-libs | Client libraries for Rails' `mysql2` and `pg` gems, added for the offline ISO | Dropped. |
| lua51, luarocks, tree-sitter-cli | Added for the offline ISO so LazyVim's first start works: lazy.nvim's luarocks support and nvim-treesitter's parser builds | **Moved to core** with Neovim. |
| podman, crun | Local models | On demand: `omarchy models` installs them. |

**Second install-breaking bug found:** `install/config/firewall.sh` ran `ufw-docker` unconditionally under `bash -e`, so an install without Docker would have aborted. Patch 0007 adds the container rules only when `ufw-docker` exists. The new case in `firewall-config-test.sh` fails without the guard and passes with it. Re-running the firewall step from `omarchy-install-docker` also re-enables UFW, which matters only if you had turned it off.

**Removed by you:** tobi-try (Tobi Lütke's `try`; `default/bash/init` wraps it only when installed, so no patch is needed) and python-poetry-core (no runtime use).
- **cmake**: added 2026-11-11 for building Omarchy apps (the `omarchy-make-app` agent skill).

### 2.6 Web apps, extensions, Meld: patches 0008 to 0010

- **0008 Ship no web apps.** Removes every web-app launcher: Basecamp, HEY, Discord, Netflix, Spotify, WhatsApp, X, YouTube, Zoom, the four Google apps, ChatGPT, and cn's Amap, Bilibili, Weibo, DeepSeek and Qwen. It also removes all region web-app hotkeys, including the `Super+Shift+A` "AI" key that fell back to the ChatGPT or DeepSeek web app, and HEY as the `mailto:` handler. Signal's hotkey stays. Fresh installs now get Activity Monitor (btop), foot, Game Vibes, Browser, Editor and Terminal. `omarchy-webapp-install` still works for anyone who wants a web app.
- **0009 Drop the yt-dlp and WhatsApp Slim extensions.** This closes a gap left by patch 0003: **Chrome ignores `--load-extension`, so Omarchy force-installs its bundled extensions into Chrome through policy**, and yt-dlp was still going in. Both extensions are now unbundled (policy, `updates.xml`, CRX files, flags), along with the yt-dlp native-messaging host and its installer. Copy URL stays.
- **0010 Meld** under _Install > Development_, installed and opened on first pick.

Tests that used web apps as examples of a preinstalled or regional binding now use Tmux and Signal. Orphaned keybinding, download and menu strings were pruned in all 50 locales, and the manifest was regenerated with `scripts/i18n-sync.py`. Every affected shell suite and `./test/cli` pass, apart from the two failures that also fail on upstream (`keybindings-menu` translation, `brave-widevine`).

### 2.7 What the audit says must change (from `reports/prune-audit.md`)

- **Zero callers, so they can simply be dropped:** pinta, signed, dotnet-runtime, qemu-user-static-binfmt, lua51, luarocks, mariadb-libs, postgresql-libs, python-poetry-core, tree-sitter-cli, docker-buildx, cups-filters, fcitx5-gtk/qt.
- **Keybindings and dock** (`default/hypr/bindings/applications.lua`, `config/omarchy/shell.json` `dock.pinned`): omacalc, omawrite, obsidian, cliamp, hype, monologue, Herdr and Tmux. Turn these into stubs (section 3), or unpin them from the dock.
- **AI is wired in as defaults, not just packages:**
  - `config/omarchy/defaults/dictation` = `superwhisper`, and `omarchy-provision-first-run` runs `install/user/first-run/superwhisper.sh`. Set it to none and remove that first-run step.
  - `omarchy-default-agent` has no default unless `~/.config/omarchy/defaults/agent` exists. Good: ship no file.
  - `shell/plugins/agents` and `shell/plugins/local-models` are built-in shell plugins. **To check:** whether they hide themselves when no agent or model is installed, or need a patch to disable them.
  - `omarchy-tools.toml`: keep `node`, `uv` and `gh` in core. Move the agent CLIs into the `omacachy-ai` package, so they don't even have shims by default.
- **google-chrome** has 21 runtime callers (browser handoff, default browser, agent page capture, Chrome flags) and 6 migrations. Keep it as a stub: make Chromium the default and make sure `omarchy-default-browser` handles Chrome being absent.
- **docker** (18 callers) and **fcitx5** (19 callers, including `omarchy-theme-set`): check that each caller handles the package being absent. Theme switching must not fail without fcitx5.
- **yay** (6 callers: `pkg-aur-add`, `pkg-aur-install`, `pkg-remove`, `update-aur-pkgs`…): patch them to use paru, or keep yay. That's one patch either way.
- **Migrations:** 21 migrations mention pruned packages. A fresh install seeds them all as done (`/etc/skel/.local/state/omarchy/migrations/*`), so they won't run. Future upstream migrations could still `pkg-add` a pruned package. The rebase step must grep new migrations against the manifest; the audit's Migrations column is that check.

## 3. The stub design

One new command plus data, instead of special cases per app:

1. **`omarchy-launch-or-install <name> <pkgs> <desktop-id>`**: runs `gtk-launch` if the package is installed, and otherwise calls the existing `omarchy-install-and-launch`. Bindings, dock pins and menu entries for stub-tier apps call this command.
2. **`profiles/stubs.tsv`**: one row per stub (name, packages, desktop id, optional binding). It generates:
   - `~/.local/share/applications/omacachy-stub-<id>.desktop` launchers, so stubs appear in the launcher. Each uses a distinct id, so a launcher never shadows the real app or launches itself.
   - the Lua binding block that replaces the preinstalled block in `applications.lua`.
3. Once an install succeeds, the command deletes that app's stub `.desktop`, so the real one takes over. `omarchy-pkg-drop` of the app puts the stub back.
4. Opt-in profiles are meta packages (`omacachy-ai`, `-dev`, `-ime`, `-print`, `-media`). `omacachy-ai` also ships the agent-tools mise drop-in and turns the agent plugins on. One command installs a whole group, and removing it takes the group away again.

Web apps (ChatGPT, DeepSeek, Qwen, Basecamp, HEY, Netflix, WhatsApp, X, YouTube, Zoom, Discord, Spotify, Google *, Bilibili, Weibo, Amap…) are left out of `/etc/skel`, together with the region web-app bindings. `omarchy-webapp-install` stays available for anyone who wants one.

## 4. CachyOS prune

**Confirmed by you (2026-11-23)**, in `profiles/cachyos-remove.packages`:
- cachyos-zsh-config, cachyos-hello, cachyos-wallpapers
- VPN: networkmanager-openvpn, openvpn, xl2tpd
- mobile broadband: modemmanager, usb_modeswitch
- vlc-plugins-all, libdvdcss
- noto-fonts-cjk, replaced by Omarchy's noto-fonts-cjk-vf
- dmraid, netctl
- iwd (NetworkManager uses wpa_supplicant) and reflector (`cachyos-rate-mirrors` writes the mirror list)
- meld, now offered under _Install > Development_ (patch 0010)

`mobile-broadband-provider-info` stays because NetworkManager requires it. `ppp` leaves as an orphan once modemmanager and xl2tpd are gone.

The rest of the table below is still a **proposal** you haven't confirmed (shelly stays, by your call): the duplicate fonts, hwdetect, mesa-utils, nilfs-utils, duplicate editors and terminals, cachyos-kernel-manager.

The CachyOS defaults come from Calamares' `netinstall.yaml` and `pacstrap.conf`. With "No Desktop", these groups still install. Suggested changes for a Hyprland/Omarchy system:

| Group | Drop | Why |
|-------|------|-----|
| CachyOS Packages | `cachyos-hello`, `cachyos-packageinstaller`, `cachyos-wallpapers` | GUI welcome app and package installer; Omarchy has its own menu, installers and themes. |
| CachyOS Packages | `cachyos-kernel-manager` → optional | `omarchy-kernel` picks the boot kernel. Keep it only if you build custom `linux-cachyos` variants. |
| Shell config | `cachyos-zsh-config` | Keep the fish config only if fish is your interactive shell. |
| Network | `iwd` | Omarchy 4.0 disables iwd and uses NetworkManager with wpa_supplicant. |
| Network | `modemmanager`, `usb_modeswitch`, `xl2tpd`, `networkmanager-openvpn` → optional | Mobile broadband and VPN; not everyone needs them. |
| Package management | `reflector`, `shelly` | CachyOS uses `cachyos-rate-mirrors`; `shelly` is a second package manager front end. |
| Desktop integration | `vlc-plugins-all`, `libdvdcss` | Pulls in VLC; Omarchy plays media through ffmpeg/mpv-style apps. |
| Fonts | `noto-fonts-cjk` (Omarchy uses `noto-fonts-cjk-vf`), `ttf-meslo-nerd` (duplicates JetBrains Mono Nerd), `cantarell-fonts`, `ttf-opensans`, `ttf-bitstream-vera` | Duplicates. Keep `ttf-dejavu` and `ttf-liberation` for web compatibility. |
| Hardware | `dmraid`, `hwdetect`, `mesa-utils` | `dmraid` is obsolete; the other two are diagnostics. |
| Filesystem | `nilfs-utils` | Rare filesystem. |
| Applications | `alacritty` (check which terminal Omarchy defaults to), `meld`, `glances`, `micro`, `cachyos-micro-settings`, `nano-syntax-highlighting`, `vim`, `duf`, `fsarchiver` | Duplicate editors, terminals and monitors; Omarchy ships nvim, plain, btop and its default terminal. |
| pacstrap base | `netctl` | Obsolete, and NetworkManager owns networking. |

**Keep:** `linux-cachyos`, `chwd`, `cachyos-settings` (zram, ananicy-cpp, sysctl), the v3/v4 mirrorlists, `cachyos-hooks`, `cachyos-keyring`, `power-profiles-daemon`, and `linux-cachyos-lts` as the fallback kernel (or make it optional).

How it gets applied depends on the phase:
- **Phases 1–3 (post-install):** `bootstrap.sh` removes these from a stock CachyOS install with `pacman -Rns`, using the list in `profiles/cachyos-remove.packages`. That list isn't written yet.
- **Phase 4 (ISO):** our netinstall group replaces CachyOS's "Base-devel + Common packages" group, so they are never installed.

## 5. Folio → Strata

Strata (`vendor/strata`, v1.2.x, Rust/GTK4) replaces Folio. It already supports Omarchy: it follows the Omarchy 4 theme live, ships its own portal file chooser, and answers "Open file location" through `org.freedesktop.FileManager1`.

### 5.1 Patches (`patches/`, applied to upstream `fee089f16`; both apply cleanly)

| Patch | What it changes | Upstreamable |
|-------|-----------------|--------------|
| `0001-Route-every-Files-launch-through-omarchy-launch-file.patch` | `omarchy-launch-files` passes a path through. The four direct `folio` calls (cwd launcher, background folder, RetroArch setup, Dropbox panel) now go through it. | Yes. It removes hard-coding and changes no behavior. |
| `0002-Use-Strata-as-the-file-manager.patch` | `omarchy-launch-files` runs `strata`. It reveals a *file* through FileManager1 over D-Bus, because Strata takes only folders as arguments. Also: `inode/directory` → `io.github.lgse.Strata.desktop`, portal `FileChooser=strata;gtk`, the dock pin, a floating rule for `io.github.lgse.Strata.FileChooser`, the transparency rule, and the acceptance test's folder-handler check. | No, this one is ours. |

Checked so far: both patches apply in order, Omarchy's `./test/cli` passes with 0 failures, and `terminal-cwd-test.sh` and `theme-templates-test.sh` pass. **Not checked yet:** a running session. That means `Super+Shift+F`, a portal Open dialog from a browser, "Open file location", the Dropbox panel reveal, and the dock icon.

The remaining `folio` mentions are harmless: a commented-out menu example, doc text in two agent skills, the `omarchy dock` help example, and the cwd check in `omarchy-cmd-terminal-cwd`.

### 5.2 Packaging

- **Package:** `strata-bin`, built from Strata's signed release archive (template in `vendor/strata/packaging/aur/PKGBUILD.in`). The generated copy in the repo is stuck at 0.9.0, so build ours from the template at the current release. It writes `install-source.toml`, which tells Strata that pacman owns updates, so the in-app updater stands down.
- **New dependencies:** `gtk4`, `gtksourceview5`, `bubblewrap` (preview sandbox), `gstreamer` + `gst-plugins-base`, `poppler-glib`, `gvfs`. Optional: `ffmpeg`, `ffmpegthumbnailer` and `imagemagick`, which Omarchy core already has, plus `gst-plugins-good`, `gst-libav` and `gvfs-smb`.
- **`omacachy-settings` must ship the system-wide activation files.** `strata-bin` only stores `FileManager1.service` under `/usr/share/strata/`, and the portal files are created per user by `strata --install-portal`. Settings package them for every user:
  - `/usr/share/xdg-desktop-portal/portals/strata.portal`, from `data/portal/strata.portal`
  - `/usr/share/dbus-1/services/org.freedesktop.impl.portal.desktop.strata.service`, with `Exec=/usr/bin/strata --portal`
  - `/usr/share/dbus-1/services/io.github.lgse.Strata.FileManager1.service`, from `data/io.github.lgse.Strata.FileManager1.service`

### 5.3 What you lose or need to check

- **Terminal opens in Strata's folder:** Omarchy's `omarchy-cmd-terminal-cwd` reads the file manager's process cwd. Strata `chdir`s to `/` at startup, so a new terminal opened while Strata is focused won't start in the folder Strata shows. Use Strata's own *Open in Terminal*, which runs `xdg-terminal-exec`.
- **Folio's Space-preview window rule** is gone, because Strata previews inside its own window.
- **Update check:** Strata checks for updates by default. Check that a pacman-managed install doesn't contact GitHub. If it does, turn it off in the default Strata config in `/etc/skel`.

## 6. Next steps

1. Decide the tiers you disagree with. The likely candidates are `tesseract` (text capture), `lazygit`, `gpu-screen-recorder`, `owe` and the video themes, `linux-cachyos-lts`, and Chromium versus Firefox as the default browser. Change the TSV and rerun `tools/prune-audit`.
2. Write `profiles/cachyos-remove.packages` from section 4.
3. Write `profiles/stubs.tsv` and `omarchy-launch-or-install`, and patch `applications.lua`, `shell.json` (dock pins), the dictation default and the first-run step.
4. Phase 1 VM test: install core only and confirm that every keybinding and dock icon either launches something or installs it.

- **Disks (gnome-disk-utility) and Document Viewer (papers):** dropped at the owner's request. Patch 0022 opens PDFs in the default browser: the Browser launcher declares `application/pdf` and `mimeapps.list` points PDFs at it. Window rules that still name the two apps are harmless.
- **Game Vibes:** removed in patch 0023, with the omarchy-make-game agent skill that builds games for it.
- **File chooser:** `omacachy-settings` ships `strata.portal` and its D-Bus service system-wide and depends on `strata`. Omarchy's portals.conf already prefers `strata;gtk`, but the Folio-to-Strata swap left no Strata backend registered, so apps fell back to the GTK dialog.
