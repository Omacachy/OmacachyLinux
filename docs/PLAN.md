# Omacachy: Omarchy desktop on a CachyOS base

Analysis date: 2026-11-23. Sources: `omarchy/` (version `4.0.0.alpha`), `omarchy-on-cachyos/`, `vendor/cachyos-*`.

## 1. Goal

- Base system: CachyOS. Keep its kernels (`linux-cachyos*`), its x86-64-v3/v4 repos, `chwd` GPU detection and `cachyos-settings` tuning.
- Desktop: the Omarchy Hyprland experience (Quickshell shell, themes, keybindings, menu, `omarchy-*` commands).
- Leave out the parts of Omarchy that are bloat for this use, then ship the result as a CachyOS-based ISO.

## 2. Findings

### 2.1 Omarchy 4.0 is now package-based, so the existing port script no longer applies

- The vendored Omarchy has no `install.sh`, `install/preflight/`, `login/plymouth.sh`, `limine-snapper.sh` or walker. Installation moved into Omarchy's own ISO.
- The repo now builds two pacman packages (the PKGBUILDs live in a separate `omarchy-pkgs` repo, which is not vendored):
  - `omarchy`: `bin/`, `install/`, `migrations/`, `themes/`, `shell/` (Quickshell desktop).
  - `omarchy-settings`: `/etc/skel` seeds, `/etc` drop-ins, fonts, the SDDM/Plymouth themes and the Limine/Snapper configs.
- Its ISO then runs two entry points in the target: `omarchy-apply-system --install-user U --first-install` (root setup plus hardware fixes) and `omarchy-provision-user` (setup for each user).
- `omarchy-on-cachyos/bin/install-omarchy-on-cachyos.sh` edits about ten files that no longer exist, or no longer mean the same thing, in 4.0. Example: Omarchy 4.0 *disables* iwd and uses NetworkManager. The script's step that forces NetworkManager onto the iwd backend now fights upstream.
- That script works only for Omarchy 3.x. Use it as a checklist of known conflicts, not as a base.

**These two entry points are the seam to build on.** Install the two packages, built from a patched tree, on CachyOS, then run the same two entry points. Omarchy's own ISO does the same.

### 2.2 Conflicts between Omarchy and CachyOS

| # | Area | Omarchy 4.0 assumes | CachyOS provides | Resolution |
|---|------|---------------------|------------------|------------|
| 1 | Pacman repos | `omarchy-apply-pacman` **replaces** `/etc/pacman.conf` with `[omarchy]` plus a pinned Arch snapshot (`stable-mirror.omarchy.org`) | `cachyos`, `cachyos-v3`/`-v4`, `cachyos-core-v3`… layered over Arch | Never run `apply-pacman`. Ship a CachyOS `pacman.conf` with `[omarchy]` appended after the CachyOS repos. Any package found in both must be resolved on purpose. |
| 2 | Update model | `omarchy update` owns upgrades. `00-omarchy-update-guard.hook` aborts a plain `pacman -Syu`. | Rolling CachyOS. `paru`, `cachyos-kernel-manager` and `cachyos-hello` all run pacman directly. | Keep `omarchy update`, because migrations depend on it. Patch the guard to warn without aborting, or drop it. You lose Omarchy's tested Arch snapshot; snapshots and rollback are the safety net. |
| 3 | Kernel | `linux-omarchy` (+`-nvidia-open`) | `linux-cachyos`, `-lts`, `-nvidia-open`, `-zfs` | Remove `linux-omarchy*` from the lists. `omarchy-kernel` reads `pkgbase` from module trees, so it should work as is. Patch `omarchy-update-restart` (the old script already shows the sed). |
| 4 | NVIDIA | `install/hardware/nvidia.sh` installs DKMS drivers | `chwd` plus prebuilt `linux-cachyos-nvidia-open` | Replace `nvidia.sh` with a version that defers to `chwd`. Pinning 580xx (as the old port does) is optional. |
| 5 | Bootloader | Limine + `limine-entry-tool` + UKIs; about 30 scripts touch Limine | Calamares offers GRUB, rEFInd, systemd-boot and **Limine** (CachyOS packages Limine itself) | Install CachyOS **with Limine**. This removes most of the boot conflict, and `omarchy-kernel` and the hardware boot fixes keep working. Still to check: CachyOS's `/etc/default/limine` against Omarchy's `limine-entry-tool.d` drop-ins and UKI mode. |
| 6 | Snapshots | `snapper` + `limine-snapper-sync`, template `default/snapper/root` | `cachyos-snapper-support` (`snapper` + `snap-pac`) | Use one stack. Recommended: Omarchy's (`limine-snapper-sync`), because it gives boot menu entries for snapshots. Drop `snap-pac` if it creates duplicate snapshots. |
| 7 | Shell | Bash. `default/bash/env-bootstrap` is sourced by every session entry point. | Fish is the default login shell | Keep **bash as the login shell** so the Omarchy session works. Fish can stay the interactive shell in the terminal. Mise activation for fish comes from the old script. |
| 8 | AUR helper | `yay` (`omarchy-update-aur-pkgs`) | `paru` | Keep both, or patch `omarchy-update-aur-pkgs` to use `paru`. This is a minor issue. |
| 9 | Hyprland | Lua config (`config/hypr/*.lua`), version taken from Omarchy's snapshot | CachyOS rebuilds `hyprland` on its own schedule | **Highest risk on a rolling base.** If CachyOS's Hyprland drifts from what Omarchy's Lua config expects, the session breaks. Pin with `IgnorePkg` or take Hyprland from `[omarchy]`, and test on every bump. |
| 10 | System tuning | `etc/sysctl.d/99-omarchy-sysctl.conf`, `zram-generator`, `etc/udev`, `etc/systemd` | `cachyos-settings`: sysctl, zram, ananicy, udev, `xswap-generator` | Compare the two file by file. CachyOS wins on performance knobs, and the duplicates should be dropped from our settings package. |
| 11 | Login | SDDM + Omarchy theme (`install/login/sddm.sh`), Plymouth | No-DE install has no display manager | Let Omarchy's `sddm.sh` own it. Do not install the CachyOS Hyprland preset (see 2.3). |
| 12 | Hardware fixes | About 100 leaves in `install/hardware/all.sh`, each checked against the machine's DMI or platform | `chwd` | Keep them: they do nothing on non-matching hardware. Drop only the ARM package lists. |

### 2.3 Don't use the CachyOS Hyprland preset

The Calamares "Hyprland" choice installs `hyprland dolphin kitty sddm cachyos-hypr-noctalia`. Noctalia is a complete Quickshell desktop shell. Omarchy 4.0 ships its own Quickshell shell (`shell/`).

The preset also writes `/etc/skel` files (`uwsm/env`, `mimeapps.list`, `kdeglobals`, `btop.conf`) that collide with `omarchy-settings`. The only useful part is the `hyprland` package itself, which is one line in a package list.

**Install CachyOS with "No Desktop" + Limine + Btrfs.**

### 2.4 Where the bloat is

The `omarchy-base.packages` file lists 179 packages, and `bin/` has 630 commands. Grouped:

| Tier | Contents | Proposal |
|------|----------|----------|
| Core | hyprland, uwsm, quickshell, qt6-*, xdg-desktop-portal-*, pipewire/wireplumber, networkmanager, bluez, sddm, plymouth, fonts, grim/slurp/wl-clipboard, theming (`theme-*`, 44 commands), menu, bindings, `update`/`migrate` | Keep |
| AI and agents | `agent-*` (49 commands), `pi-coding-agent`, `omarchy-local-ai`, `herdr`, `superwhisper-bin`, `voxtype` | Optional module |
| Desktop apps | `libreoffice-fresh`, `obsidian`, `google-chrome`, `localsend`, `pinta`, `papers`, `aether`, `cliamp`, `omacalc`/`omacut`/`omaview`/`omawrite`, `flowtunes`, `monologue`, `folio` | Optional module, or none |
| Development | `docker*`, `podman`, `crun`, `ufw-docker`, `mariadb-libs`, `postgresql-libs`, `ruby`, `dotnet-runtime`, `luarocks`, `lua51`, `cmake`, `tree-sitter-cli`, `mise-bin` | Optional module |
| Input methods | 7 `fcitx5*` packages | Optional (keep if you type CJK) |
| Video backgrounds | `owe`, `omarchy-themes-intros`, `omarchy-themes-loops`, `omarchy-screensaver` | Decide: needed for parts of the lock screen |
| Platform-only | `omarchy-aarch64*.packages`, ARM and Apple Silicon support | Drop (x86 only) |

**Catch:** Omarchy's `AGENTS.md` says default packages are runtime invariants. Commands, menu entries (`default/omarchy/omarchy-menu.jsonc`) and keybindings call them **without** checking that they exist.

Dropping a package therefore also means pruning the menu entries, bindings and `install-*`/`launch-*` commands that call it. Otherwise you get dead menu items and errors.

## 3. Architecture

```
omacachy/
├── upstream/omarchy        git subtree or submodule, pinned to a tag
├── patches/                ordered patch queue over upstream (quilt or git am)
├── profiles/               package lists: core.packages, ai.packages, dev.packages, apps.packages …
├── pkgbuilds/
│   ├── omacachy            replaces omarchy (provides=omarchy, conflicts=omarchy)
│   ├── omacachy-settings   replaces omarchy-settings (provides/conflicts likewise)
│   └── omacachy-meta-*     one meta package per profile (depends= the profile list)
├── tools/
│   ├── debloat-check       for each dropped package: grep bin/ default/ config/ shell/ for its executables
│   ├── conflict-audit      compare omarchy etc/ against cachyos-settings files
│   └── build-repo          makepkg everything into a local signed pacman repo
├── bootstrap.sh            post-install path: add repo, install meta, run apply-system + provision-user
└── iso/                    overlay for cachyos-live-iso (profile, airootfs, calamares configs)
```

How this structure resolves the main choices:

- **Patch queue, not sed in a script.** Each conflict in 2.2 becomes one named patch. It is reviewable, and rebasing on a new Omarchy tag shows exactly which patches stopped applying. The old script's sed lines fail silently when upstream changes.
- **Our own packages with `provides=omarchy`.** `omarchy update`, migrations and `omarchy-update-available` query `pacman -Q omarchy`, so `provides` keeps those working. Packages that exist only in Omarchy (`quickshell` builds, `owe`, `omasnap`, `omarchy-nvim`, themes) still come from the `[omarchy]` repo, placed after the CachyOS repos.
- **Profiles as meta packages.** "Debloat" becomes "don't install `omacachy-ai`", and you can add it back later with one command.

## 4. Phases

Each phase ends in a state you can check before moving to the next.

### Phase 0: Decide and pin (about 1 day)
- Pick the Omarchy target (decision D1 below).
- Get `omarchy-pkgs` so the real `omarchy` and `omarchy-settings` PKGBUILDs (install hooks, `post_install` `cp -f` of the `etc-overrides`) are copied, not guessed from `docs/file-layout.md`.
- Install CachyOS (No Desktop, Limine, Btrfs) in a QEMU VM with UEFI and take a snapshot. Every later phase starts from this snapshot.
- **Check:** a clean VM boots `linux-cachyos` from Limine, and you have recorded `pacman -Si hyprland quickshell` from both the CachyOS and `[omarchy]` repos (the version-skew baseline for row 9).

### Phase 1: Working desktop by hand (2–4 days)
- Add the `[omarchy]` repo and keyring with CachyOS repos first. Install upstream `omarchy` and `omarchy-settings` unchanged. Run `omarchy-apply-system` and `omarchy-provision-user`.
- Record every failure. The list becomes the patch queue. Expected failures: pacman.conf takeover, kernel lists, the NVIDIA leaf, the Limine config merge, the update guard.
- **Check:** after a reboot you reach the SDDM login, the Omarchy Hyprland session starts, and the bar, menu (Super+Alt+Space) and a theme switch all work. `uname -r` shows a CachyOS kernel and `pacman.conf` still has the CachyOS repos.

### Phase 2: Patch queue + packages (3–5 days)
- Turn the phase 1 notes into `patches/`, build `omacachy` and `omacachy-settings`, and start the local repo.
- Patch list to start from: `apply-pacman` (no-op or CachyOS-aware), the update guard, `update-restart` for cachyos kernels, the `nvidia.sh` to `chwd` handoff, the `cachyos-settings` dedupe, the Limine drop-in merge, and the `paru`/`yay` choice.
- **Check:** `bootstrap.sh` on a fresh snapshot gives the same result as phase 1 with no manual steps. Running `omarchy update` once performs a CachyOS upgrade and runs migrations without the guard aborting.

### Phase 3: Debloat (2–4 days)
- Split `omarchy-base.packages` into profiles (2.4). Write `tools/debloat-check`. For every dropped package, patch out or guard the menu entries, bindings and commands it reports.
- Run Omarchy's own suites: `./test/all`, and `oligarchy-tests/` in QEMU, which covers the menu, lock screen and launcher.
- **Check:** with only `omacachy-core` installed, `./test/all` passes (or each failure is explained) and no menu entry points at a missing binary. Record the package count and the idle memory use against upstream.

### Phase 4: ISO (3–5 days)
Reuse `vendor/cachyos-live-iso` (archiso + CachyOS's Calamares fork) instead of Omarchy's ISO builder. That keeps CachyOS's partitioning, ZFS/Btrfs and `chwd` flow.

1. Add a new profile under `iso/` and add our local repo to `archiso/pacman.conf`.
2. Calamares: add an "Omacachy" entry to `packagechooser_desktop.conf` and a matching group to `netinstall.yaml` (core profile, with optional groups as checkboxes). Force the bootloader to Limine.
3. Add a `shellprocess` step after `users` that runs `omarchy-apply-system --install-user ${USER} --first-install` and `omarchy-provision-user` in the target chroot.
4. Optional live session: in `packages_desktop.x86_64`, replace Plasma and `plasma-login-manager` with the omacachy core packages, and autologin the live user into the Omarchy Hyprland session so you can try it before installing. Calamares is Qt and runs under Hyprland.
5. Still to check: whether `/etc/calamares/` in the airootfs overrides the configs the `cachyos-calamares` package ships, or whether the package has to be forked.
- **Check:** `testiso.sh` or QEMU boots the ISO, an install finishes with no manual steps, and the installed system passes the phase 1 checks.

### Phase 5: Keeping up with upstream (ongoing)
- A script that rebases `patches/` on a new Omarchy tag and reports patches that no longer apply.
- A canary VM that runs `omarchy update` against CachyOS daily. The main hazard is Hyprland drift (row 9).

## 5. Decisions for you

| ID | Decision | Recommendation |
|----|----------|----------------|
| D1 | Target Omarchy 4.0 (alpha, package-based, in vendor) or 3.x stable (works with the old script)? | **Decided 2026-11-23: Omarchy's edge channel** (`pkgs.omarchy.org/edge`, the `quattro` branch), pinned at `fee089f16`. All 10 patches target that commit. Stable v4.5.0 is 867 commits behind and 7 patches don't apply to it. Rebase onto the next stable tag when it's cut from `quattro`. |
| D2 | Keep the `[omarchy]` repo for Omarchy-only packages, or rebuild them all yourself? | Keep it at first. Rebuild only what conflicts. |
| D3 | Hyprland source: CachyOS rolling or Omarchy-pinned? | **Decided 2026-11-25: Omarchy's build, carried in `[omacachy]` (listed first) and pinned in `profiles/curated-stack.tsv`.** Not `IgnorePkg`, which would be a partial upgrade. Quickshell stays with CachyOS. See section 11. |
| D4 | Which optional profiles to install by default? | Core only. AI, dev, apps and IME are opt-in. |
| D5 | Snapshot stack | Omarchy's `limine-snapper-sync`. Drop `snap-pac` if it duplicates snapshots. |
| D6 | NVIDIA | `chwd` default (nvidia-open). Pin 580xx only if the flicker or VA-API problems the old port lists show up on your hardware. |

## 6. Risks

- **Omarchy 4.0 is alpha.** Paths and entry points may still move, which is why everything lives in a patch queue.
- **Rolling base without Omarchy's snapshot mirror.** A CachyOS update can break the desktop. The mitigations are snapper boot entries, the canary VM and pinning Hyprland and Quickshell.
- **Unconditional calls.** Omarchy calls default packages without checking for them. Debloat is a code change, not only a shorter package list.
- **`omarchy-pkgs` is not vendored.** Until it is, the settings package's install hooks are inferred from docs.

## 7. Status (2026-11-23)

Ready for the first VM run.

| Piece | Where | State |
|-------|-------|-------|
| Omarchy patches (13) | `patches/` | Apply cleanly to `fee089f16` (edge, `quattro`). Each was checked with the affected upstream suites; failures that also fail on unmodified upstream in this environment are noted in PRUNE.md. |
| Boundary allow-list | `BOUNDARY.md` | Decided. |
| `omacachy` (Omarchy, patched) | generated by `tools/make-omacachy-pkgbuild` | Builds. Provides `omarchy`; no Limine/Snapper dependency. |
| `omacachy-settings` | `packages/omacachy-settings/` | Builds. Ships only allow-listed `/etc` files plus the `/etc/omarchy/desktop-only` marker; overwrites nothing CachyOS owns. Contains `omacachy-apply-desktop`. |
| `omacachy-fish` | `packages/omacachy-fish/` | Builds. Replaces `omarchy-fish` and `cachyos-fish-config`. |
| Local repo | `tools/build-packages` → `build/repo/` | Built (about 50 s). |
| Post-install path | `bootstrap.sh --repo build/repo` | Written, **never run**. |

**VM procedure (phase 1):**
1. Install CachyOS in QEMU/KVM with UEFI (OVMF): No Desktop, Limine, Btrfs, a normal user, no encryption. Snapshot the disk.
2. Copy `build/repo/`, `bootstrap.sh` and `profiles/` into the VM (scp, or a 9p/virtiofs share).
3. Run `./bootstrap.sh --repo <copied repo>` as the user. Reboot.
4. Check: SDDM shows the Omarchy theme and asks for a password; the Omarchy session starts; bar, menu, `Super+Return`, `Super+Shift+F` (Strata) and a theme switch all work; `uname -r` shows a CachyOS kernel; `/etc/pacman.conf` still has the CachyOS repos; `pacman -Syu` isn't blocked; the keyring at `~/.local/share/keyrings` is password-protected; a terminal opens fish and greets with fastfetch showing the themed Omarchy + CachyOS logo at Omarchy's logo size (54×26): as an image in foot (sixel), kitty and Ghostty, and as coloured blocks in Alacritty and tmux; after a theme switch, a new terminal shows the logo in the new colours.
5. Revert the snapshot and repeat for each fix.

**Open items:**
- ~~Theme videos are left out~~: checked 2026-11-25. Boot, login and theme switches work without them, and the boot journal names none of them.
- ~~`omarchy-update-available` and `omarchy-version`~~: checked 2026-11-25. Both report the omacachy build correctly, before and after `omarchy update`.
- ~~The opt-ime, opt-media and opt-dev meta packages~~: not needed (2026-11-25). Input methods are on-demand (patch 0045) and cmake is dropped. See section 11.

## 8. Phase 1 VM results (2026-11-23)

**Passed, reproducibly.** Starting from snapshot `base` (CachyOS No Desktop, Limine, Btrfs, no encryption), `bootstrap.sh --repo … --yes` installed omacachy 15 with no manual steps. Then, after reboot:

- SDDM shows the Omarchy theme and logs in with a password. `login.keyring` is unlocked by it; there's no passwordless keyring.
- The Hyprland 0.57.2 + Quickshell session starts on kernel `7.3.5-2-cachyos`.
- `/etc/pacman.conf` keeps the CachyOS repos first, with `[omarchy]` and `[omacachy]` appended. A plain `pacman -Syu` isn't blocked (guard exit 0).
- `omarchy-version` reports the omacachy build. `pacman -Qq omarchy` resolves to `omacachy`. `omarchy-update-available` answers "up to date".
- First login: only the "Learn Keybindings" tip, no agent invitation (patch 0015). The menu, bar, `Super+Return` and `Super+Shift+F` (Strata 1.2.1, themed) all work.
- foot opens fish with the fastfetch greeting. The themed logo shows through sixel at 54×26 and changes colour with the theme (Tokyo Night blue; Retro 82 orange after a switch).

**Fixes found by the VM run:**
- `cp --reflink` without `--sparse` in `tools/vm`.
- `bootstrap.sh` copies the repo where pacman's `alpm` user can read it, and its preflight uses `sudo true`, not `sudo -v`.
- `cachyos-fish-config` is removed explicitly, since pacman won't resolve the conflict with `--noconfirm`.
- `omacachy-apply-desktop` seeds SDDM's `state.conf`, because the Omarchy theme has no username field.
- Patch 0015: no agent invitation on desktop-only installs, and the logo PNG is rendered at setup.

**Snapshots:** `base` (clean CachyOS) and `bootstrapped-v14` (omacachy 14, after manual checks).

**Not checked yet:**
- The logo in kitty, Ghostty and Alacritty (chafa fallback) and inside tmux.
- ~~Running `omarchy update` itself.~~ Done 2026-11-25, see section 11.
- A full theme switch on build 15. Theme switching was already seen working on build 14.

**Notes:**
- CachyOS's installer sets the user's login shell to fish. That works, so the bash-login and fish-handoff path is only used when bash is the login shell.
- `nvim` in the package list makes pacman ask which `neovim` to use; it picks CachyOS's v3 build. Listing `neovim` directly would avoid the prompt.

### 8.1 Second VM round (build 18, 2026-11-23)

`tools/vm-bootstrap-test` restores `base`, runs `bootstrap.sh` unattended and reboots into SDDM. It passed. Checked on screen and over SSH:

- **Removed:** Firefox, Vim, Nano, Alacritty. **Kept:** Micro with `cachyos-micro-settings`, scx-manager, Shelly, CachyOS Package Installer.
- **Micro** selects the theme-rendered `omarchy` scheme (patch 0018).
- **Dock** is off and the Apps grid works (patch 0017).
- **Install menu:** no Service or Windows. Package is a submenu (Arch & AUR, CachyOS Package Installer, Shelly). Development has only Docker and Docker DB.
- **fastfetch logo:** crisp sixel in foot, and it follows a theme switch (Retro 82). It was blocky for two reasons:
  - fastfetch's resize (fixed by rendering 400 px and showing it 1:1, patch 0016);
  - Omarchy runs foot with `TERM=xterm-256color`, so detection by `TERM` sent foot to chafa. omacachy-fish 1.4.0 detects foot by the shell's parent process, kitty by `KITTY_WINDOW_ID` and Ghostty by `TERM_PROGRAM`.

### 8.2 Upgrade bug found in the VM (fixed in patch 0020)

Upgrading `omacachy-settings` inside a running session put Hyprland into emergency mode ("bootstrap.lua: no such file"). Omarchy's hooks that pause Hyprland's config auto-reload around a settings upgrade, and the hook that revokes temporary passwordless-sudo grants, matched only the package names `omarchy-settings`/`-dev`. pacman hooks match real names, not `provides`, so none of them ran for `omacachy-settings`. Patch 0020 adds `Target = omacachy-settings` to all three, and to the text `omarchy-sudo-passwordless` verifies. Checked: reinstalling `omacachy-settings` now prints the revoke and pause steps, and `hyprctl configerrors` is empty.

**New test step:** upgrade a live session from the previous build (`pacman -U` the new packages with the desktop running), not only a fresh `bootstrap.sh`. Any pacman hook or check that names `omarchy` or `omarchy-settings` needs the omacachy name added.

### 8.3 App Grid check (build 23)

The owner launched every app in the App Grid by hand on build 23 (2026-11-23): all of them start without errors. Build 23 includes the gap sizes, the Retro 82 default, the Disks/Document Viewer and Game Vibes removals, and Strata as the file chooser.

## 9. Live ISO v2: Hyprland live session (2026-11-24)

v1 booted CachyOS's KDE Plasma live session and ran the Omacachy installer from it. v2 boots straight into the Omarchy Hyprland session and installs Omacachy only. Build with `sudo tools/build-iso`; test with `tools/vm-iso-install`. The v1 sources are in `build/iso-v1-sources.tar`.

**Live session**
- The live image installs CachyOS's live tools (`vendor/.../packages_desktop.x86_64`) minus `iso/live-remove.packages` (Plasma, Firefox, Alacritty, Vim, Nano, `cachyos-hello`, `cachyos-fish-config`), plus the same core set the installer puts on disk (`tools/make-netinstall-yaml --core-packages`).
- SDDM autologins `liveuser` into `omarchy.desktop` (`iso/airootfs/etc/sddm.conf.d/50-omacachy-live.conf`).
- `liveuser` is provisioned once, while mkarchiso installs packages (`96-omacachy-live-session.hook` runs `live-session-setup`, which runs `omacachy-apply-desktop` as the installer does). It also starts the user in Omarchy's Stay Awake mode: with no password, an idle lock would strand the session behind a prompt nothing can answer (seen in the VM during an install).
- Hyprland autostarts `omacachy-install` (also an "Install Omacachy" app entry). It refreshes the keyrings, adds Omarchy's key, and runs Calamares as root on `liveuser`'s Wayland display.
- `48-omacachy-live-nomount.rules` denies udisks mounts to `liveuser`, so Omarchy's `udiskie --automount` can't mount partitions while Calamares formats them.

**Installer**
- No Desktop page and no "No Desktop" option. The netinstall Omacachy group is hidden and always selected; Printing, Accessibility and Plymouth stay optional.
- `omacachy-post-install` fails the install when `omacachy-settings` is missing, instead of skipping.

**Build**
- `[omarchy]` packages are verified with a build-only keyring (`build/iso-gnupg`), not the host's.
- `tools/build-iso` holds `build/.iso-build.lock`: two runs sharing `build/iso-work` skip each other's steps through mkarchiso's run-once markers and produce no ISO.

**Test driver (`tools/vm-iso-install`)**
- Waits for Calamares to autostart, drives the wizard and installs, saves snapshot `iso-v2-installed`, then boots the disk, logs in through SDDM, waits for the Omarchy session, and runs `INSTALLED_CHECK` on tty3. That check prints `VERDICT-PASS` only if no live-ISO piece (autologin config, `liveuser`, Calamares) leaked into the target, and the omacachy packages, SDDM, the `[omacachy]` repo and a CachyOS kernel are in place.
- After the install it ticks "Restart now" and clicks Done with the ISO still attached, as a person would, and fails if the reboot lands in the live ISO. `INSTALLED_CHECK` also fails on live-only apps (GParted, lftp, OCCT, the "Install Omacachy" entry).
- `tools/vm install` resets the UEFI variables and boots the CD once (`-boot once=d`). Saved boot entries from an earlier install override `-boot`, and a `bootindex` on the CD makes every reboot go back to the live ISO, so a fresh install seemed to be full of live-ISO apps (2026-11-24).
- `--verify-only` restores the snapshot and runs just the boot-and-check phase (about 3 minutes instead of 15).
- QMP returns before QEMU delivers queued keys, so the driver waits for typing to drain before pressing Enter.
- OCR runs at 1:1 and 2x and keeps both word lists: neither scale reads every Calamares page under the Omarchy theme.
- Keys typed into the Hyprland session get dropped, even 0.3 s apart. A text console doesn't drop them, so the check types there (`tools/vm type --delay`).

**Fixed along the way:** a fish login on a text console didn't set `OMARCHY_PATH`, so fastfetch's greeting printed `omarchy-i18n: OMARCHY_PATH: unbound variable` (omacachy-fish 1.4.1). This affected v1 and `bootstrap.sh` installs too.

**Cleaned up after v2 (2026-11-24):**
- Calamares says Omacachy (`calamares-overlay-apply` renames `productName`/`versionedName` in the `cachyos` branding; `bootloaderEntryName` stays CachyOS).
- The live session closes Omarchy's critical "Learn Keybindings" toast once first-run has sent it (`omacachy-live-quiet-welcome`). The Wi-Fi toast stays.
- The driver types the numbers/dates locale 0.15 s per key (the list selects by type-ahead) and now fails if it doesn't take.
- Snapshots kept: `base` (clean CachyOS, for `tools/vm-bootstrap-test`) and `iso-v2-installed`. The v1 ISO was deleted; `build/iso-v1-sources.tar` can rebuild it.
- The SDDM greeter runs its own Hyprland as the `sddm` user from `/usr/share/sddm/hyprland.lua`, which didn't set `ecosystem.no_update_news`/`no_donation_nag`. On the second boot (and after every Hyprland update, plus the July/December donation windows) Hyprland opened its "thanks for updating / donate" screen over the login screen. Patch 0042 sets both in the greeter config; `INSTALLED_CHECK` checks for it.

## 10. Updates for installed systems: the hosted repo (2026-11-24)

Installs used to get `[omacachy]` as an unsigned `file://` copy of the ISO's repo, so they could never update omacachy itself.

**Server.** Hosted `[omacachy]` pacman repository (default: GitHub Releases `Omacachy/OmacachyLinux@repo-x86_64`, with optional local staging server via `.env.local`). Integrity comes from GPG signatures. Everything there can be rebuilt from source.

**Signing.** ed25519 key `8A95FEECA87FA55935B3DA007F530C173158D6EB`, no passphrase, in `~/.local/share/omacachy/signing-gnupg` (`OMACACHY_GNUPGHOME`), backed up in offline key storage. `tools/build-packages` signs packages and the database whenever the key is present; `tools/build-iso` refuses an unsigned repo.

**`omacachy-keyring`.** The key (`pacman-key --populate omacachy`) and a hook that copies the last synced `omacachy.db` (+ `.sig`) to `/var/cache/omacachy-repo`.

**Installed `pacman.conf`.**
```
[omacachy]
SigLevel = Required
Server = https://github.com/Omacachy/OmacachyLinux/releases/download/repo-$arch
Server = file:///var/cache/omacachy-repo
```
Calamares installs from the bundled copy only (so a VM tests exactly what the ISO carries); `omacachy-post-install` then adds the hosted Server first. Off the LAN, pacman reads the local copy and `pacman -Syu` still succeeds for every other repo. It prints one harmless `error: failed retrieving file 'omacachy.db'` line for the unreachable server.

**Publishing.** `tools/publish-repo [--dry-run] [--iso]`: builds, signs, uploads packages before the database, and keeps old versions. Inputs are hashed into `state/inputs.tsv` on the server: unchanged packages are skipped, and changed ones with the same pkgver get the next pkgrel (a revert counts as a change).

**Older installs.** `scp tools/switch-to-hosted-repo <host>:/tmp/ && ssh -t <host> bash /tmp/switch-to-hosted-repo`, once, on the LAN.

**Checked in the VM.** A fresh install from the ISO passes all three `INSTALLED_CHECKS`. After publishing `omacachy-fish 1.4.1-3`, `pacman -Sy` in the VM offered `1.4.1-2 -> 1.4.1-3` from the hosted repo and installed it (the hook ran). With the server blocked in `/etc/hosts`, `pacman -Sy` exited 0 and read `[omacachy]` from the local copy.

## 11. Update process and the curated Hyprland (2026-11-25)

### How an installed system updates

One `pacman -Syu` (through **Menu > Update > System**, i.e. `omarchy update`) pulls three streams:

| Stream | Repository | Moves when |
|---|---|---|
| Omacachy's own packages and the curated stack | `[omacachy]`, first in `pacman.conf` | `tools/publish-repo` publishes |
| Base system (kernel, Mesa, Quickshell, almost everything) | CachyOS, then Arch | CachyOS rolls |
| Omarchy-only packages (themes, `owe`, `omarchy-keyring`…) | `[omarchy]` edge, last | Omarchy publishes |

`omarchy update` snapshots (Omarchy's own snapshot plus `snap-pac`'s pre/post pair), refreshes keyrings (including `cachyos-keyring` and `omacachy-keyring`, listed in `/usr/share/omarchy-platform/keyrings`), upgrades, runs migrations, removes orphans and updates mise. A plain `pacman -Syu` or paru also works (patch 0012), but skips the migrations: use `omarchy update` after a new `omacachy`.

### The curated stack

Omarchy holds Hyprland in its own repository until its config is ready for the next release, and lists that repository before Arch's. Omacachy listed CachyOS first, so it ran CachyOS's Hyprland, which moves on CachyOS's schedule while our Omarchy config stays pinned. Now:

- `profiles/curated-stack.tsv` pins `hyprland 0.57.2` from Omarchy's edge repo.
- `tools/curate-stack` takes the newest pkgrel of the held pkgver (Omarchy's rebuilds for library bumps), falling back to the hosted repo once Omarchy has moved on. It verifies the checksum and Omarchy's signature, and checks every soname the build links against fresh CachyOS/Arch databases (exit 3 when one is gone). `tools/build-packages` adds the packages to `build/repo`, signed with the omacachy key. `tools/publish-repo` publishes them with their own pkgrel, keyed by file checksum.
- `[omacachy]` goes first in `pacman.conf`: the ISO configs, `tools/build-iso`, `bootstrap.sh`, and `omacachy-repo-first` (run by `omacachy-keyring` 20261125 on install and upgrade) for existing machines. BOUNDARY.md decision 5.
- Quickshell stays with CachyOS: it builds against Qt's private API and declares no soname dependencies, so a copy would break silently on CachyOS's next Qt release.
- Hyprland's binary declares its sonames (`libhyprutils.so=13-64`…), so when CachyOS moves a Hyprland library before we publish a matching build, pacman refuses that upgrade instead of breaking the session. `tools/curate-stack --check` (and the canary) says so first.
- **To move Hyprland:** change the pin in the same change that moves the Omarchy pin (`tools/rebase-patches`), then run the canary.

### Checked in the VM (2026-11-25)

- **Baseline:** `omarchy update -y` on an ISO install finished (exit 0, 72 s) and took `omacachy-fish 1.4.1-3` from the hosted repo.
- **Upgrade path from the published build (omacachy43):** update 1 installs the new omacachy, settings and keyring (which moves `[omacachy]` first); the next update replaces Hyprland `0.57.2-1.1` (CachyOS) with `0.57.2-4` (Omarchy). After a reboot the SDDM login reaches the session on Omarchy's Hyprland, `hyprctl configerrors` is empty and Quickshell runs. Machines that get the keyring list first do it in one update.
- **Input methods (patch 0045):** `omarchy setup input mozc` installs fcitx5, its frontends and Mozc, starts Fcitx and adds Mozc to the group.
- `tools/curate-stack` refuses a tampered package (checksum) and reports a missing soname (exit 3).

### Found and fixed

- **First update failed on ISO installs:** `omacachy: signature … is invalid`. The ISO's synced `omacachy.db` was newer than the hosted one, so pacman kept it but fetched the hosted signature. The fix (`omacachy-post-install` deletes the synced database) was written after the 2026-11-25 ISO was built; pacman recovers on the second try anyway. The next ISO carries the fix, and `INSTALLED_CHECKS` also checks the repo order and the Hyprland build.
- **ISO and hosted repo could ship different packages under one version:** the 2026-11-25 ISO carried `omacachy44-1`, never published; publishing another `44-1` would never reach its installs (pacman flagged the cached copy as corrupted in the VM). `tools/publish-repo` now writes `build/repo/.published`, `tools/build-iso` refuses unpublished packages without `--unpublished` (test ISOs, marked `<iso>.unpublished`), and `publish-repo --iso` refuses test ISOs. Publish first, then build the ISO.
- **The hosted repo was behind:** it served omacachy43; patches 0043 and 0044 were never published.

### Published and released (2026-11-25)

- `tools/publish-repo` published omacachy45 (patches 0043–0045), omacachy-keyring 20261125 and Hyprland/hyprpm 0.57.2-4.
- The ISO `build/iso-out/omacachy-2026.11.25-x86_64.iso` (10:52) was built from the published packages. `tools/vm-iso-install` installed it, and all six `INSTALLED_CHECKS` pass (run over SSH: the typed run dropped or doubled a key twice). On that install, `tools/vm-update-test` (hosted repo only) passed: the first `omarchy update` has no signature error, and the session checks pass after a reboot.
- `tools/vm-iso-install` now saves its snapshot even when a check fails. Before, `--verify-only` after a failed check restored the previous install over the new one.
- Snapshots: `base`, `iso-v2-installed` (this ISO), `iso-v2-installed-ssh` (the canary's default), and `pre-update-test-20261125` (the VM as it was before this work).

### New tools

- `tools/curate-stack`: see above.
- `tools/vm-update-test`: the update canary. `--prepare iso-v2-installed` makes an SSH-ready snapshot (`iso-v2-installed-ssh`). Then `tools/vm-update-test [--repo build/publish-stage/x86_64]` runs `omarchy update` twice, reboots, logs in and checks the session. Run it after `tools/publish-repo --dry-run`, before publishing.
- `tools/rebase-patches REF`: applies the queue to another Omarchy commit and reports clean, 3-way or FAILED per patch; `--write` exports a rebased queue to `build/rebased-patches/`.

### Still open

- ~~Rebase onto Omarchy edge~~: done 2026-11-25, see section 12.
- **Snapshots:** each update makes three (Omarchy's plus `snap-pac`'s pair). Kept on purpose: `snap-pac` is the only snapshot for plain `pacman -Syu` and paru.
- The fastfetch logo in kitty, Ghostty and tmux (Alacritty is no longer installed).

## 12. Rebase onto Omarchy edge 54cffbd5d (2026-11-25)

The pin moved from `fee089f16` to `54cffbd5d` (`v4.5.0-rc1-1114`, 99 commits). The pin now lives in `profiles/omarchy-pin`, which `tools/build-packages` and `tools/publish-repo` read. The old queue is kept in `build/patches-fee089f16/`. Omarchy still pins Hyprland 0.57.2-4, so `profiles/curated-stack.tsv` is unchanged.

**Conflicts resolved**
- 0003: upstream writes the Passwords key as `keyboard.key("SLASH")`. Kept that, without Obsidian and Omawrite.
- 0004: upstream already dropped the local-models bar widget (the patch drops agents). Kept upstream's new push-to-talk tests and its ChatGPT binding line in the tests.
- 0005: upstream merged its `systemctl enable` lines and added units. The cups/docker guard stays; the rest is upstream's list.
- 0007: upstream wrapped the firewall rules in a versioned stamp. The `ufw-docker` guard moved inside it.
- 0008: upstream's reworded web-app bindings (ChatGPT back on Super+Shift+A) stay removed.
- 0011: upstream added `ca` (Antigravity); it goes with the other agent aliases.
- 0024: upstream removed the Agent menu entry and the Local models panel. Only the guarded Agents binding is left.
- 0009, 0015, 0021, 0023, 0043, 0007: upstream deleted test files these patches edited (its test suite was reorganized). The edits were dropped.

**Changed to follow upstream**
- 0043: the agents panel sets up a cabled DGX Spark with `omarchy-models link setup` in a terminal. `link` now installs the engine there, like `use` and `pair`.
- 0040: upstream's new test expects `vi` without a display. It now expects `micro`, as the patch does.

**New: 0046, skip host-owned migrations.** Upstream added migrations that install Papers and Podman/crun, and three that wait (exit 75) for omarchy-settings files: the shutdown-ramfs timer, zram/sysctl tuning and the `session.slice` limits. omacachy-settings ships none of those, and a waiting migration holds back every later one. On desktop-only installs `omarchy-migrate` marks the ones in `default/omarchy/desktop-only-skipped-migrations` done without running them, and `--pending` leaves them out. Hardware migrations still run; they do nothing on other hardware.

**Not taken from upstream**, as BOUNDARY.md says: the new `/etc` files (shutdown-ramfs timer, `session.slice` drop-in with `MemorySwapMax=0`/`CPUWeight=500`, ldconfig/thermald/ufw drop-ins, faster-shutdown `user.conf`). The `session.slice` drop-in is the one that could help the desktop under memory pressure: a candidate for the allow-list if wanted.

**Checks**
- `test/cli` passes. `test/shell --group noncomp` fails 31 files on plain upstream in this environment and the same 31 on the rebased tree, plus 3 more. Two of those 3 come from this workstation having `ungoogled-chromium-bin` installed (they pass with it hidden), and the third was the `vi`/`micro` test, now fixed. `provision-owner-keyboard-test.sh` hangs on both trees here.
- The package file lists against omacachy45 show only the new migrations, hardware scripts and the skip list.
- `tools/vm-update-test --repo build/publish-stage/x86_64` from the omacachy45 ISO install: PASS. Seven new migrations ran, the five skipped ones were marked done, nothing is pending, and Papers/Podman/crun are not installed.

**Released (2026-11-25):** omacachy46 published. ISO `omacachy-2026.11.25-x86_64.iso` (12:45) built from it: `tools/vm-iso-install` passes all six checks. Starting from an omacachy45 install, `tools/vm-update-test` against the hosted repo also passes. `tools/vm-iso-install` now types a failed check again (up to 3 tries) and `tools/vm-update-test --prepare` retries its typed setup once, because QEMU drops or repeats keys now and then.

## 13. Login: username field, no autologin (2026-11-25)

- **Autologin on a test laptop** came from local host automation, not from an omacachy update. It deployed `/etc/sddm.conf.d/20-hide-automation-users.conf` (2026-11-24 20:43) with `[Autologin] User=daedalus`, which took effect at the first reboot. Removing that drop-in restored normal login. `agents` and `ansible` have locked passwords (`!`), so they can only use SSH keys.
- **Patch 0047:** the SDDM greeter asks for the username, starting empty, then the password, so it names no account. A failed login clears the password only. It keeps `#ffffff`/`#1a1b26`, which `omarchy-plymouth-set` recolors per theme. Checked in the VM: a wrong user fails, the right user and password open the session.
- `tools/vm-iso-install` and `tools/vm-update-test` type the username first, and both fail when any SDDM config names an autologin user (before, they typed the password whether or not SDDM asked for one).
- `tools/vm-update-test --repo build/publish-stage/x86_64` with omacachy47: PASS.
- **Released:** omacachy47 published, and ISO `omacachy-2026.11.25-x86_64.iso` (14:19) built from it. `tools/vm-iso-install` passes all seven checks (one needed a second try, after a typing glitch), logging in through the username and password greeter. The first install attempt failed in `pacstrap` because a CachyOS mirror was mid-sync (`cachyos-v3` signature invalid, other mirrors refusing connections); the next attempt passed.
- Seen while debugging: on the live ISO's text console, fish's greeting calls `fastfetch`, which the live image does not install ("Unknown command: fastfetch"). Cosmetic, live session only.

## 14. Offline installer ISO (2026-11-25)

A second ISO, next to the Calamares one, modeled on Omarchy's installer: a text screen, no network, and an image written straight to the disk. Build with `sudo tools/build-iso --offline` (the existing sudoers rule covers it; the work is in `tools/build-offline-iso`). Test with `tools/vm-offline-install`.

**What the build does**
- **Image:** `pacstrap` into `build/offline/rootfs` with exactly what a Calamares install gets. That is pacstrap's `basePackages` minus netctl, the Limine and snapper set, both microcodes, and the default netinstall selection (`tools/make-netinstall-yaml --selected-packages`). Against the VM's Calamares install, the only differences are chwd's VM drivers (from the driver repo at install time) and `bind`, which provides `dnsutils`. Repos are x86-64-v3, CachyOS's level for most PCs. The installer refuses CPUs without it.
- **`iso-offline/image-setup`** runs in the image: the mkinitcpio hooks, `limine-snapper-sync` setup, en_US locale, the services a Calamares install has enabled, and ufw enabled (written into its config, not into the build host's netfilter). It adds a working Arch mirrorlist and fails if any repo has no server. Then it removes everything machine-specific (machine-id, keyring, host keys, caches, the build host's kernels in `/boot`).
- **Driver repo** (`omacachy/drivers`, about 1.9 GB): every package any chwd profile can name, for any GPU or VM, except the AI SDK profiles (`tools/chwd-offline-packages`). It includes packages already in the image, because `pacman -S` can't find a target that no repo lists. Signatures come from the source repos' databases. The build fails if any profile would need the network.
- **Live system:** CachyOS's archiso boot files and a minimal package list (`iso-offline/live.packages`). Root autologin on tty1 runs `omacachy-offline-install`. `rootfs.sfs` and the driver repo are added with xorriso, which replays the boot records and keeps the volume UUID.

**The installer** (`iso-offline/airootfs/usr/local/bin/omacachy-offline-install`)
- Asks Omarchy's own setup form (`setup-form.sh` and its i18n files, copied from the image): language, keyboard, username, password, timezone, and the generated hostname. Then it asks for a disk and confirms the erase (No is the default).
- Erases the disk to GPT with a 4 GiB ESP at `/boot` and Btrfs with CachyOS's subvolumes and mount options, then unpacks the image.
- Then the per-machine steps, as Calamares does them: fstab, machine-id, hostname, timezone, keymap plus XKB layout (Omarchy's mapping), language marker, keyring init, the snapper config, `chwd --autoconfigure` against the ISO's driver repo, the Limine config, `limine-install` and `limine-mkinitcpio`, the user (Calamares's groups, root gets the same password), `omacachy-post-install` (the Calamares ISO's script), fish, and the installation snapshot.
- UEFI only. Every target command runs with stdin from `/dev/null`: Limine's `mkinitcpio` wrapper asks a question, and on the console it waited 14 minutes behind the output filter.
- `--answers FILE` runs it without questions. The VM test passes the answers through QEMU fw_cfg (`tools/vm install --offline --answers FILE`, no network card).

**Checked in the VM (no network card during the install)**
- `tools/vm-offline-install`: install from boot to finish in 118 s. chwd picked the `qemu` profile and installed it from the ISO. On the installed disk (booted with the network on) all 7 `INSTALLED_CHECKS` of the Calamares test pass, including the first `sudo pacman -Sy` against the hosted repo, plus the 3 `OFFLINE_CHECKS`: chwd's drivers with no leftover repo config; a machine-id of its own, the installation snapshot, Btrfs root and FAT `/boot`; Limine entries for both kernels.
- Interactive run, typed through VNC: Omarchy's language, keyboard, username, password, timezone and review screens, then the disk list (the ISO's own drive is not offered) and the erase confirmation, which defaults to Back. The install took 1 min 1 s after the questions, and Enter restarts into the SDDM greeter.
- Bugs found on the way: Limine's `mkinitcpio` wrapper prompt (above); Arch's mirrorlist with no servers, which broke the first `pacman -Sy`; and the snapper config, which `cachyos-snapper-support` can't create in a non-subvolume build root, so the installer creates it.

**Size and limits**
- The ISO is 6.1 GB: image 2.9 GB, driver repo 1.9 GB, the rest is the live system. Legacy NVIDIA (470xx/580xx DKMS), the Steam Deck/handheld and T2 MacBook profiles are a good part of the driver repo. Drop them in `tools/chwd-offline-packages` if size matters.
- Not tested: real NVIDIA, AMD or Intel GPUs (only the build-time check that every profile resolves offline), DKMS builds offline (580xx/470xx compile against the image's headers), a USB stick on real hardware, or BIOS machines (refused by design).
- Like the Calamares ISO, it must be built from published packages (`tools/publish-repo` first; `--unpublished` for test ISOs). `--reuse-image` rebuilds only the live system after installer changes.

**Round 2 (2026-11-25): hostname, branding, speed**
- **Hostname** is asked after the password, prefilled with Omarchy's generated name (user plus machine). Enter keeps it, and Omarchy's own strings and pattern check it. A name typed earlier survives "No, change it".
- **Login logo:** `omacachy-settings` installs `packages/omacachy-settings/sddm-logo.png` (from `branding/omacachy-mockup-transparent-01.png`, trimmed, 800 px wide) as the SDDM theme's `logo.png`. The navy background stays (user's choice).
- **Black boot screen:** `omacachy-settings` ships the Plymouth theme `omacachy-black`. `omacachy-apply-desktop` selects it when none is set and rebuilds the initramfs if it changed it, and the offline image selects it at build time. BOUNDARY.md records the exception.
- **Speed, measured per step** (the installer prints the elapsed time after each step):
  - The image is now the finished Btrfs filesystem (CachyOS's subvolumes, data at zstd:15, shrunk to its minimum, zstd-wrapped: 3.0 GB). It is written to the partition in one stream, then `btrfstune -m` gives it its own UUID and it is grown to fill the partition. Writing took 16 s, against 45 s for unsquashfs, which made Btrfs compress all 6.8 GB again. A `btrfs receive` of compressed extents was slower still (single-threaded, file by file, about 60 s) and was dropped.
  - The initramfs is built once, at the end (15 s for both kernels). During chwd, pacman's mkinitcpio and Limine hooks are masked (a `HookDir` with `/dev/null` links), and so is the mkinitcpio chwd runs itself. Before, it was built three times, and `limine-update` repeated `limine-mkinitcpio`.
  - The live ISO boots without copying its 1 GB system to RAM (`copytoram=n`), and its GRUB menu waits 3 s instead of 10.
  - Result in the VM: install 50 s after the questions, 80 s from power-on with the answers file. All 11 checks pass, including the new one that the black splash is inside the initramfs.
- `--reuse-image` now repacks the image from `build/offline/rootfs` when the packed image is missing.
- **Released (2026-11-25):** omacachy47-2 published (omacachy-settings: login logo, black splash; omacachy rebuilt with it, unchanged). `tools/vm-update-test` against the staged repo: PASS. Both ISOs built from the published packages: `tools/vm-iso-install` 7/7, and `tools/vm-offline-install` 11/11, installed in 55 s from boot. Both were copied to the Ventoy drive (`MULTIBOOT`, `/.ISOs/`) on test laptop, checksums verified. That replaced the 15:10 Calamares ISO of the same name.
- **Ventoy:** the ISO is mounted through device-mapper, so the installer now follows the device chain (`lsblk -s`) to every whole disk under its mount and never offers the Ventoy drive itself as a target.
- **Patch 0048 (2026-11-25):** CachyOS's SchedExt GUI Manager (`org.cachyos.scx-manager.desktop`) is hidden from the App Grid and opens from Setup › Config › System, as Btrfs Assistant does from Storage (`hidden-applications`, a menu entry, and migration `1795700000.sh`). Seen on test laptop. Checked in the VM after `omarchy update` with omacachy48 staged: gone from the grid, found by menu search at Setup › Config › System, and it launches. `tools/vm-update-test`: PASS. Omarchy's `i18n-test.sh` fails one keybindings-catalog test with or without the patch (already broken).

**Round 3 (2026-11-26): a faster install and a faster test**
- **`tools/vm-offline-install` went from 674 s to 57–70 s** (install, boot, SDDM login, 11 checks; the spread is the host's disk and memory during the image write). Most of it was the check half: each check was typed into tty3 (about 0.1 s per character) and read back with OCR, 40–60 s each, after a fixed 75 s wait for SDDM.
- **Guest agent:** `tools/vm` adds a QEMU guest-agent port. `tools/vm agent [--wait S]` and `tools/vm exec CMD` run commands as root and return exact output. Installed systems have `qemu-guest-agent` from chwd's `qemu` profile, and the offline live ISO now carries it too (`iso-offline/live.packages`). It starts only on a virtio agent port, so it does nothing on real hardware.
- **Checks** (`tools/vm-iso-install`, shared with `tools/vm-offline-install`): they run in the user's login shell through the agent, all at once, each with its time. `INSTALLED_CHECKS` (and `OFFLINE_CHECKS`) start in the background when the greeter appears. `SESSION_CHECKS` (the start-up `sudo` journal check, the home-folder check) run after the "Learn Keybindings" toast, which is read by OCR of that corner only. Checked: a wrong password and a false condition both report FAIL. `tools/vm-iso-install --verify-only` on the Calamares snapshot: 7/7 in 30 s.
- **Test boot:** Enter is pressed until the agent answers, which skips the GRUB (3 s) and Limine (5 s) menu timeouts. Typing starts when the greeter's own Hyprland reports its window mapped and `acceptsInput` (about 2 s after the greeter process starts; keys typed before that were lost). The username is typed at 0.2 s per key and read back from its box, then typed over if keys were dropped. The password stays at 0.3 s per key. The install is followed through the agent: the log's step lines, until its last line, `DONE`.
- **Installer, 32 s → 25 s** (log lines now carry `[seconds.ms]` since the start):
  - The two kernels' initramfs images are built in parallel (4.4 s, against about 9 s one after the other). `limine-mkinitcpio` then runs with a mkinitcpio shim that hands over each prebuilt image, so its entries, hooks and file layout are its own. A build it asks for that wasn't prebuilt (a fallback) runs the real mkinitcpio. The installer fails if any prebuilt image is left unused.
  - One `sfdisk` call writes the GPT (same layout, type GUIDs and names). The two `sgdisk` calls waited about 1 s each.
  - The keyring (`pacman-key --init/--populate`, 4–5 s) is built by the live system in `/run/omacachy-gnupg` while the image is written, from the image's keyrings (copied to `usr/share/omacachy-offline/keyrings` at build time, `--populate-from`). It is copied to the target's `/etc/pacman.d/gnupg` before chwd. Measured with the image cached: the write takes the same time with or without it. Its master key is still this install's own.
- **Live boot:** the offline ISO's live initramfs drops the `kms` hook and uses zstd. `kms` put 200 MB of GPU firmware in the early image, which GRUB reads from the stick before Linux starts (slow at UEFI USB speeds). The text installer needs no early KMS: the console starts on simpledrm and the GPU driver loads from the live system (checked: the installer screen renders, `bochs` takes over in the VM). The installer starts about 2 s sooner.
- **Limits measured:** the image write (12–17 s) is bound by reading the ISO. In the VM that is the host's disk under memory pressure: a virtio-scsi CD-ROM read only slightly faster, and a cached ISO reads in under 1 s. `dd conv=sparse` would save about 1.4 s, but it is unsafe on a used disk (an all-zero block of a file would keep the old disk's bytes), so it was dropped. The rest is desktop time: the installed system boots to the greeter in about 9 s, and first login takes about 8 s to the toast (4 s of that is `omarchy-notification-wait` for the shell).

**Round 4 (2026-11-26): Omarchy's installer flow, encryption, free space**
- **On real hardware:** test laptop installed in 1 min 35 s, 80 s of it writing the image (39 MB/s). The Ventoy drive (SSK enclosure, Intel 660p) linked at USB 2 (`480M`, `usb-storage`) over its cable. With another cable it links at 10 Gbit/s with `uas` and reads 1.0 GB/s. The install then took 19 s.
- **Screens, after Omarchy's ISO configurator** (`omacom/omarchy-iso`, `configs/airootfs/root/configurator`): the logo centred with "Press Enter to start the install" (drawn again if the console changes size), then each question on its own screen under the logo, aligned with its left edge (`GUM_*_PADDING`). The order is language, keyboard, timezone, username, password, hostname, then Omarchy's review. Then storage: the disk (only asked with more than one), encryption (defaults to "No encryption"), the whole disk or its free space (only offered with 36 GB or more free on a GPT disk), and a summary table with the data-loss warning, which defaults to Back. During the install the logo is centred again, with `NN%   m:ss` under it and the step dimmed below (a background loop; pv's percentage moves the bar through the image write). The last screen says "Omacachy is installed in m:ss". The step output now goes only to the log.
- **Logo:** `tools/make-console-logo` turns `packages/omacachy-settings/sddm-logo.png` into `iso-offline/airootfs/usr/share/omacachy-offline/logo-{120,96,72}.ans`, and the installer takes the widest that fits. One full block (█) per pixel in indexed colours: the live font (Terminus `ter-v22b`) has no half blocks (the kernel drew them as `#`) and no rounded box corners, so the storage table uses square borders. The Linux console only renders the 16 indexed colours faithfully.
- **Encryption:** LUKS2 on the root partition with the account password (as Omarchy does), with the image written into it. `sd-encrypt` goes before `filesystems` in the image's HOOKS, and `rd.luks.name=<uuid>=omacachy-root` goes on Limine's command line. The `omacachy-black` splash already draws the password prompt. Benchmarking the argon2id keyslot took 15–17 s, so the header is made with a volume key and a throwaway keyslot (random 32-byte passphrase), opened with the volume key, and the password's keyslot is added in the background during the write. The throwaway slot is then killed and the password test-opened. The installer checks that one keyslot is left.
- **Free space:** the largest free region of a GPT disk gets Omacachy's own 4 GiB EFI partition and its root (`sfdisk --append`, found again by start sector). Partitions already there are not touched. As in Omarchy, it never shares another system's ESP. `limine-install` adds a firmware boot entry (it comes first), and `FIND_BOOTLOADERS=yes` lists the other system's boot loader in Limine.
- **Tests:** `tools/vm-offline-install --encrypt` types the password at the splash's prompt (found by OCR, with no Enter before it: each would count as a wrong password). `--free-space` installs onto a 64 GB disk that already has an EFI partition and a "Microsoft basic data" partition, both with random bytes at their start, and fails if those bytes or partition entries change. Results: full disk 11/11 (61 s), free space 12/12 (62 s), encrypted 13/13 (85 s; the install itself 27 s). The answers file takes `encrypt=yes|no` and `install=full|free`.

## 15. A Hyprland rebuild that broke every update (2026-11-26)

- **What happened:** publishing omacachy48 also published hyprland/hyprpm **0.57.2-5**. Omarchy had released that rebuild after the dry run and update test (which saw -4), and `publish-repo` rebuilds at publish time, so `tools/curate-stack` took the newest pkgrel. -5 is built against Arch's hyprgraphics 0.7.0 (`libhyprgraphics.so=6`). CachyOS still ships hyprgraphics and hyprtoolkit 0.6.0 (`.so=5`), and CachyOS's repos come first. So `omarchy update` stopped with "installing hyprgraphics (0.7.0-1) breaks dependency 'libhyprgraphics.so=5-64' required by hyprtoolkit". Pacman aborted before changing anything, so installed systems stayed on -4, but no update could go through.
- **`tools/curate-stack`** now checks each versioned soname against the package pacman would actually install (CachyOS's build first), not just any provider. It takes the newest pkgrel that fits, and also considers builds the hosted repo published before (from its `state/inputs.tsv` and each package's `.PKGINFO`). Hyprland moves to -5 by itself once CachyOS rebuilds hyprgraphics.
- **`tools/publish-repo`** lists an earlier published build again when the database lists another, so the database can go back to -4. A real publish refuses anything the last `--dry-run` didn't plan (`build/publish-plan.txt`, a sha256 per package), so what goes out is what `tools/vm-update-test` checked.
- Checked: `tools/vm-update-test --repo build/publish-stage/x86_64` with -4 listed again: PASS.
- **Fixed (2026-11-26):** the correction is published (hyprland/hyprpm -4 listed again, matching the dry-run plan). `tools/vm-update-test` against the live hosted repo: PASS, on omacachy48 with hyprland 0.57.2-4.
