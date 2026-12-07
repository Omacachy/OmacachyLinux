# Third-Party Licenses and Attribution

Omacachy combines and adapts components from CachyOS, Omarchy, and related open-source projects. Verbatim copies of upstream license texts are stored in [`LICENSES/`](LICENSES/).

- **Combined repository & CachyOS-derived components** (`iso/`, `iso-offline/`, `branding/fastfetch-logo.svg.tpl`, and related build scripts): distributed under **GPL-3.0-or-later** (see [`LICENSE`](LICENSE) and [`LICENSES/GPL-3.0-or-later.txt`](LICENSES/GPL-3.0-or-later.txt)).
- **Omarchy-derived packages and patch queue** (`packages/omacachy*`, `patches/`): retain their **MIT** license terms (see [`LICENSES/MIT-omarchy.txt`](LICENSES/MIT-omarchy.txt), [`LICENSES/MIT-omarchy-iso.txt`](LICENSES/MIT-omarchy-iso.txt), and [`LICENSES/MIT-omarchy-fish.txt`](LICENSES/MIT-omarchy-fish.txt)).

## Upstream Components

| Project | Repository | License | Copyright / Notice | Omacachy Paths |
| :--- | :--- | :--- | :--- | :--- |
| **Omarchy** | https://github.com/omacom/omarchy | MIT | Copyright (c) David Heinemeier Hansson ([`LICENSES/MIT-omarchy.txt`](LICENSES/MIT-omarchy.txt)) | `patches/`, `packages/omacachy/`, `packages/omacachy-settings/`, `profiles/omarchy-packages.tsv` |
| **omarchy-pkgs** | https://github.com/omacom-io/omarchy-pkgs | MIT | Copyright (c) David Heinemeier Hansson ([`LICENSES/MIT-omarchy.txt`](LICENSES/MIT-omarchy.txt)) | `tools/make-omacachy-pkgbuild` |
| **omarchy-iso** | https://github.com/omacom/omarchy-iso | MIT | Copyright (c) 2026 Anton Hvornum ([`LICENSES/MIT-omarchy-iso.txt`](LICENSES/MIT-omarchy-iso.txt)) | `tools/build-offline-iso`, `iso-offline/` |
| **omarchy-fish** | https://github.com/omacom-io/omarchy-fish | MIT | Copyright (c) 2025 Ryan Hughes ([`LICENSES/MIT-omarchy-fish.txt`](LICENSES/MIT-omarchy-fish.txt), also installed via `packages/omacachy-fish/licenses/LICENSE.omarchy-fish`) | `packages/omacachy-fish/` |
| **fzf.fish** | https://github.com/PatrickF1/fzf.fish | MIT | Upstream `LICENSE.md` installed as `LICENSE.fzf.fish` by `packages/omacachy-fish/PKGBUILD` | `packages/omacachy-fish/PKGBUILD` |
| **CachyOS Live ISO** | https://github.com/CachyOS/cachyos-live-iso | GPL-3.0-or-later | Free Software Foundation / CachyOS contributors ([`LICENSES/GPL-3.0-or-later.txt`](LICENSES/GPL-3.0-or-later.txt)) | `iso/`, `tools/build-iso`, `tools/build-offline-iso` |
| **CachyOS Calamares** | https://github.com/CachyOS/cachyos-calamares | GPL-3.0-or-later | Calamares / CachyOS contributors ([`LICENSES/GPL-3.0-or-later.txt`](LICENSES/GPL-3.0-or-later.txt)) | `iso/upstream-netinstall.yaml`, `iso-offline/image-setup`, `tools/build-offline-iso` |
| **CachyOS Settings** | https://github.com/CachyOS/cachyos-settings | GPL-3.0-or-later | CachyOS contributors ([`LICENSES/GPL-3.0-or-later.txt`](LICENSES/GPL-3.0-or-later.txt)) | `branding/fastfetch-logo.svg.tpl`, `tools/make-logo-template` |
| **CachyOS Fish Config** | https://github.com/CachyOS/cachyos-fish-config | MIT | CachyOS contributors (declared `license=('MIT')` in `cachyos-pkgbuilds/cachyos-fish-config/PKGBUILD`) | `packages/omacachy-fish/` |
