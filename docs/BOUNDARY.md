# Desktop layer vs. CachyOS system

**Rule:** CachyOS owns the system: boot, kernel, initramfs, disk encryption, snapshots, pacman, PAM policy, sysctl, I/O, networking stack and hardware. Omacachy installs Hyprland, the Omarchy shell and apps, their configuration, and the few system hooks a desktop session cannot work without.

So omacachy does **not** run `omarchy-apply-system` or `omarchy-apply-hardware`. It runs its own allow-list (`omacachy-apply-desktop`), and its settings package ships only the allowed `/etc` files. Upstream's leaves stay untouched, so a rebase only ever re-checks this list.

## 1. Login and encryption

Omarchy 4.0 does have a login screen: SDDM with an Omarchy theme and a Hyprland greeter (`etc/sddm.conf.d/`). It assumes full-disk encryption, though:

- On an encrypted install its ISO turns on SDDM **autologin**, so the LUKS password is the only password typed at boot.
- `install/login/sddm.sh` **removes `pam_gnome_keyring`** from `/etc/pam.d/sddm`.
- `install/user/default-keyring.sh` creates a **passwordless** "Default keyring".

On an unencrypted disk, that combination leaves saved secrets (browser passwords via libsecret, tokens) in plain text under `~/.local/share/keyrings`.

**Omacachy default (no encryption):**
- SDDM with the Omarchy theme and **password login, no autologin**.
- `pam_gnome_keyring` left in SDDM's PAM stack, so the login password unlocks the login keyring.
- Neither `sddm.sh`'s PAM edit nor `default-keyring.sh` runs.
- Encryption stays opt-in: a CachyOS installer checkbox, and in the offline installer a question that defaults to "No encryption" (LUKS2 with the account password, systemd's `sd-encrypt`, the `omacachy-black` splash asks for it). SDDM still asks for the password after unlocking. Autologin can be offered later as an opt-in.

## 2. Install steps (`install/**/all.sh`)

| Leaf | What it does | Omacachy |
|------|--------------|----------|
| config/theme-system.sh | Chrome/Chromium first-run color scheme | **Run** |
| config/browser-policy.sh | Browser policy dirs (theme switching writes there) | **Run** |
| config/lockscreen-pam.sh | `omarchy-apply-lock`: PAM for the Omarchy lock screen | **Run** (the lock screen needs it) |
| config/region.sh | `environment.d` for the cn region | **Run** (no-op for global) |
| config/ssh-command-path.sh | Adds mise shims and `~/.local/bin` to `pam_env` PATH for SSH sessions | Review: mise-related but edits system PAM env |
| config/pacman-keyring.sh, post-install/pacman.sh | Omarchy keyring, takes over `pacman.conf` and mirrors | Skip (CachyOS) |
| config/snapper.sh | Snapper retention template | Skip (CachyOS installer / `cachyos-snapper-support`) |
| config/increase-lockout-limit.sh | Edits faillock in `/etc/pam.d/system-auth` | Skip (system PAM policy) |
| config/ssh-keepalive.sh | Global SSH client keepalive | Skip (system SSH config) |
| config/locale.sh, config/language.sh | locale.gen and locale.conf | Skip (CachyOS installer) |
| config/docker.sh | No-op | Skip |
| config/enable-services.sh | Enables cups, avahi, linux-modules-cleanup, docker, **systemd-resolved**, NetworkManager, power-profiles-daemon, **sddm**, systemd-oomd | **sddm only**. Review systemd-oomd (Omarchy's app.slice OOM handling). Skip the rest: CachyOS enables its own networking and power, and **resolved would replace CachyOS's DNS setup**. |
| config/firewall.sh | UFW defaults plus LocalSend ports | Skip (CachyOS installer enables UFW); Docker rules come from `omarchy-install-docker` |
| login/sddm.sh | Strips gnome-keyring from SDDM PAM | **Skip** (section 1) |
| hardware/all.sh (~100 leaves) | Kernel parameters, initramfs, firmware, laptop quirks, NVIDIA, Bluetooth | Skip, except **bluetooth.sh** (enables bluetooth.service for the Bluetooth panel). NVIDIA and firmware belong to `chwd`. Laptop quirks could become opt-in later. |
| post-install/udev.sh | udev reload | Skip |
| user/* | theme, chromium, xcompose, language, region, input-method, mise, mise-work, platform-setup | **Run** |
| user/default-keyring.sh | Passwordless keyring | **Skip** (section 1) |

## 3. `/etc` drop-ins (shipped by `omarchy-settings`)

| Path | Omacachy |
|------|----------|
| `sddm.conf.d/` (theme, Wayland greeter), `xkb/` (compose key option), `xdg/kitty`, `fastfetch/`, `mise/`, `profile.d/omarchy.sh` (sources Omarchy's env bootstrap), `systemd/user/` (keeps the shell alive across Hyprland restarts), `pipewire/client.conf.d/` | **Ship** |
| `systemd/logind.conf.d/10-ignore-power-button.conf` | **Ship**: Hyprland binds the power key to Omarchy's power menu. Without this, logind powers off on a press. |
| `systemd/logind.conf.d/20-inhibit-delay.conf`, `systemd/user.conf.d/` (nofile) | Ship (session-level) |
| `sudoers.d/omarchy-theme-browser`, `omarchy-tzupdate` | Review: NOPASSWD rules for specific Omarchy helpers (theme switching writes browser policy; automatic time zone) |
| `sudoers.d/omarchy-passwd-tries`, `omarchy-sudo-timeout`, `omarchy-dns`, `omarchy-locale-generate`, `tmpfiles.d/omarchy-nopasswd-sudo.conf` | Skip (sudo policy) |
| `limine-entry-tool.d/`, `mkinitcpio.conf.d/`, `plymouth/`, `modprobe.d/` | Skip (boot, initramfs, kernel modules) |
| `udev/rules.d/60-omarchy-io-scheduler.rules` | **Skip**: forces `kyber` on every disk, against CachyOS's own `60-ioschedulers.rules` |
| `sysctl.d/`, `tmpfiles.d/omarchy-zswap.conf` | Skip (cachyos-settings owns sysctl, zram and zswap) |
| `systemd/system.conf.d/`, `systemd/system/*` drop-ins (suspend, hibernate, binfmt, docker, cups-browsed, plocate, user@) | Skip |
| `systemd/oomd.conf.d/` | Review (goes with systemd-oomd above) |
| `systemd/resolved.conf.d/` | Skip |
| `NetworkManager/conf.d/omarchy-connectivity.conf` | **Skip**: points connectivity checks at `ping.omacom.io` |
| `NetworkManager/conf.d/omarchy-wifi-powersave.conf` | Skip (system networking) |
| `security/faillock.conf`, `nsswitch.conf`, `cups/`, `docker/`, `sysusers.d/`, `gnupg/` | Skip |

Boot-related files shipped under `/usr/share` (the `default/limine`, `default/snapper` and `default/plymouth` trees, and the Plymouth and SDDM themes) are inert data. Only the **SDDM theme** is installed; the Limine, Snapper and Plymouth trees are left out of the package.

**Exception, the boot splash (user's request, 2026-11-25):** the boot screen is black. `omacachy-settings` ships a Plymouth theme of its own, `omacachy-black` (a black screen, plus a password prompt if a disk is encrypted), and `omacachy-apply-desktop` selects it only when `plymouthd.conf` names no theme, rebuilding the initramfs when it does. The offline image selects it at build time. Omarchy's Plymouth tree and `omarchy-plymouth-*` stay out. The SDDM theme's logo is Omacachy's (`branding/omacachy-mockup-transparent-01.png`).

**Exception, OS display branding (user's request, 2026-12-19):** `omacachy-settings` ships `zz-omacachy-branding.hook` and `/usr/share/libalpm/scripts/omacachy-branding` to run after CachyOS's branding hooks and set only the display names (`NAME`, `PRETTY_NAME`, and `DISTRIB_DESCRIPTION`) to `"Omacachy"`. `ID=cachyos`, `ID_LIKE=arch`, and `DISTRIB_ID=cachyos` remain untouched. `post_remove()` restores CachyOS branding if `cachyos-branding` is present. `etc/fastfetch/config.jsonc` is likewise patched to print `Omacachy $version` on its `OS` line.

## 4. Commands that reach into the system

These stay installed, but they assume Omarchy owns the boot stack, so they need guards or hiding:

- **Kernel, boot and snapshots:** `omarchy-kernel`, `omarchy-refresh-limine`, `omarchy-snapshot`, `omarchy-hibernation-setup` and `-remove`, `omarchy-plymouth-*`, `omarchy-system-factory-reset`, `omarchy-drive-password` (LUKS).
- **Pacman:** `omarchy-apply-pacman` and `omarchy-update-keyring`.
- **Update guard:** the `00-omarchy-update-guard.hook`.

Each one should either be hidden from the menu or check for the stack it drives. That's a patch to write after this boundary is agreed.

## Decisions

1. **systemd-oomd: leave it to CachyOS.** `cachyos-settings` already runs systemd-oomd. A user generator (`cachyos-oomd-generator`) makes every user slice a kill candidate at 80% memory pressure, and `session.slice` gets `ManagedOOMPreference=omit`. uwsm runs Hyprland in `session.slice`, so the compositor is protected the same way Omarchy's `app.slice` drop-in protects it. Omarchy's stricter global thresholds (50% / 20s) are not shipped.
2. **The two NOPASSWD rules: ship them.** Both are narrow and `%wheel` only. `omarchy-theme-set-browser-policy` accepts only a 6-hex-digit color, so a theme switch can recolor Chrome without a password prompt. `timedatectl set-timezone` accepts only a zone name, for automatic time zone (tzupdate). Without them, every theme change prompts for a password.
3. **`ssh-command-path.sh`: run it.** It adds a default PATH (mise shims and `~/.local/bin`) to `/etc/security/pam_env.conf` only when none is set, so `ssh host <cmd>` finds mise tools. Login shells set their own PATH anyway.
4. **Hardware leaves: skip all of them** (inventory in section 5).
5. **The one exception in `pacman.conf`: `[omacachy]` goes first** (2026-11-25). CachyOS still owns the file and every other repository in it. omacachy only adds its own section and keeps it ahead of the rest (`omacachy-repo-first`, run by `omacachy-keyring`), because `[omacachy]` carries Omarchy's Hyprland build in place of CachyOS's (`profiles/curated-stack.tsv`, PLAN.md section 11). Its other packages have names no other repository uses.

## 5. Hardware leaves (`install/hardware/all.sh`, 87 entries)

| Group | Count | Examples | Status on CachyOS x86 |
|-------|------:|----------|------------------------|
| ARM only: Snapdragon, NVIDIA N1x/GB10, Apple Silicon, Raspberry Pi | ~45 | Qualcomm firmware/DTB/UKI, Zenbook A14/A16 disk unlock, Surface Pro 11, DGX Spark | Irrelevant on x86 |
| Generic, already covered by CachyOS | 6 | `bluetooth.sh`, `set-wireless-regdom.sh`, `intel/sof-firmware.sh`, `intel/video-acceleration.sh`, `vulkan.sh`, `network.sh` | **Covered.** The CachyOS installer enables `bluetooth` (services-systemd.conf); `cachyos-iw-set-regdomain` sets the regulatory domain; `sof-firmware` is in its base install; `chwd` installs GPU, VA-API and Vulkan drivers; NetworkManager is CachyOS's |
| Boot and kernel tweaks | 3 | `gpu-memory.sh` (iGPU gets all RAM but 8 GiB, mainly for local AI), `intel/fred.sh` (Panther Lake), `fix-synaptic-touchpad.sh` | Kernel command line and modprobe changes belong to CachyOS. Revisit only if a machine needs one. |
| Intel power daemons | 2 | `intel/thermald.sh`, `intel/lpmd.sh` | CachyOS packages both (`thermald` in cachyos-extra-v3, `intel-lpmd` in cachyos) but does not enable them by default. Worth enabling on Intel laptops. |
| Specific x86 laptop models | ~20 | ASUS ROG (asusctl), Framework 16 (+ qmk-hid), Dell XPS 13/14/16 (haptics, amps, speaker firmware, Wi-Fi 7), ASUS ExpertBook B9406 (3), ROG Flow Z13, HP ZBook Ultra G3a (2), Lenovo Yoga Pro 7, x86 Surface (2), Tuxedo backlight, Intel Macs (SPI keyboard, NVMe suspend, T2, FaceTime HD, Broadcom Wi-Fi) | Not done by CachyOS. Packages available from CachyOS/Arch repos: `asusctl`, `broadcom-wl-dkms`. Not available there: linux-surface, the T2 kernel, tuxedo-drivers, qmk-hid, iptsd. |
| Peripherals and odd NICs | 4 | Elgato Cam Link 4K, Motorcomm YT6801 Ethernet, ath12k board data, speaker-tuning LV2 plugins | Niche |

**Recommendation:** run none of the hardware leaves. The only gap that matters broadly is Intel power management (thermald and intel-lpmd), and enabling those is a CachyOS-side system choice, not a desktop one. For the model-specific fixes, cherry-pick a leaf only for hardware you actually run.
