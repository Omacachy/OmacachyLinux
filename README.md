<p align="center">
  <img src="branding/omacachy-mockup-transparent-01.png" alt="Omacachy" width="360" />
</p>

# Omacachy

Omarchy desktop on a CachyOS base.

CachyOS owns the system layer (boot, kernel, initramfs, disk encryption, snapshots, pacman, PAM policy, sysctl, networking, and hardware). Omacachy provides Hyprland, the Omarchy shell and apps, desktop configuration, and the minimal session hooks needed to run them. See [docs/BOUNDARY.md](docs/BOUNDARY.md) for the exact split.

## Host Build Prerequisites

Build on an Arch or CachyOS x86_64 host with:

- `git`
- `base-devel` (`makepkg`, `pacman`)
- `python`
- `gnupg`
- `rsync` (for local rsync publishing)
- `github-cli` (`gh`, for publishing to GitHub Releases)
- `archiso` (only for building ISOs)

## Quickstart (Clone to Build)

```bash
git clone https://github.com/Omacachy/OmacachyLinux.git
cd OmacachyLinux

# 1. Fetch pinned Omarchy and CachyOS upstream repositories
./tools/sync-upstreams

# 2. Build Omacachy packages and local [omacachy] pacman repo in artifacts/build/repo/
./tools/build-packages

# 3. Optional: build the online or offline installer ISO
sudo ./tools/build-iso --unpublished
sudo ./tools/build-iso --offline --unpublished
```

To verify that all upstream checkouts match their pinned commits without modifying anything:

```bash
./tools/sync-upstreams --check
```

## Upstream Pins

Omacachy stays rebuildable by pinning every upstream input explicitly:

- `profiles/omarchy-pin`: Pinned Omarchy commit (`https://github.com/omacom/omarchy.git`, synced to `upstream/omarchy/`). `tools/build-packages` archives this exact commit and applies `patches/*.patch`.
- `profiles/upstreams.tsv`: Pinned commits for the 5 required CachyOS and Omarchy helper repositories under `upstream/`:
  - `upstream/cachyos-live-iso` (archiso base profile)
  - `upstream/cachyos-calamares` (`pacstrap.conf` base package list for offline ISO)
  - `upstream/omarchy-pkgs` (`omarchy` PKGBUILD template)
  - `upstream/omarchy-iso` (`omarchy-image-write.c` for offline ISO)
  - `upstream/cachyos-settings` (`cachyos.svg` for branding template regeneration)
- `profiles/curated-stack.tsv`: Curated upstream packages carried in `[omacachy]` ahead of CachyOS (currently `hyprland`).

To rebase `patches/*.patch` onto a newer Omarchy commit:

```bash
./tools/rebase-patches <new-commit-or-ref>
```

## Repository Hosting and Signing

By default, `tools/publish-repo` publishes the signed `[omacachy]` pacman repository to GitHub Releases (`gh:Omacachy/OmacachyLinux@repo-x86_64`), which pacman consumes via:

```ini
[omacachy]
SigLevel = Required
Server = https://github.com/Omacachy/OmacachyLinux/releases/download/repo-$arch
Server = file:///var/cache/omacachy-repo
```

### Signing Key

`tools/build-packages` and `tools/publish-repo` sign packages and the repository database using the GPG key in `OMACACHY_GNUPGHOME` (default `~/.local/share/omacachy/signing-gnupg`). The public key is tracked in `packages/omacachy-keyring/omacachy.gpg`. Without the private key present, `tools/build-packages` builds an unsigned repository suitable for local tests.

### Publishing

```bash
# Stage and verify what would be uploaded
./tools/publish-repo --dry-run

# Publish the planned build to GitHub Releases
./tools/publish-repo
```

### Local Staging and VM Testing

Copy `.env.example` to `.env.local` (gitignored) to point `tools/publish-repo`, `tools/curate-stack`, `tools/vm`, and `tools/vm-update-test` at a local rsync file server or Proxmox test VM.

## Repository Layout

- `bootstrap.sh`: Converts a fresh CachyOS "No Desktop" install into Omacachy.
- `packages/`: PKGBUILDs and sources for `omacachy`, `omacachy-settings`, `omacachy-fish`, and `omacachy-keyring`.
- `patches/`: Ordered patch queue applied on top of pinned Omarchy.
- `profiles/`: Package manifests, curated stack pins, and upstream commit pins.
- `iso/`: Online (`iso/online/`, Calamares) and offline (`iso/offline/`) archiso overlays.
- `tools/`: Build, upstream sync, rebase, publish, and VM test scripts.
- `branding/`: Fastfetch logo template and SDDM/branding assets.
- `docs/`: Architecture boundary (`BOUNDARY.md`), handheld setup (`HANDHELD.md`), project plan (`PLAN.md`), package pruning (`PRUNE.md`), and prune audit (`prune-audit.md`).
- `artifacts/` (gitignored): Generated outputs organized into `build/` (packages, local repo, ISOs, staging), `vm/` (VM state, SSH keys, and `screenshots/`), and `logs/`.
- `upstream/` (gitignored): Pinned upstream Omarchy and CachyOS clones managed by `tools/sync-upstreams`.

## License

This repository is distributed under the **GNU General Public License v3.0** ([LICENSE](LICENSE)) to cover CachyOS-derived ISO overlays and branding templates, while Omarchy-derived packages and patches retain their **MIT** license terms. See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) and [`LICENSES/`](LICENSES/) for full upstream copyright notices and verbatim license texts.
