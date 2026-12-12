#!/bin/bash
# Turn a fresh CachyOS "No Desktop" install into omacachy: the Omarchy desktop
# on CachyOS's base. Run as the user who will log in, with sudo rights.
#
# Usage: ./bootstrap.sh --repo <dir> [--edition NAME] [--no-fish] [--yes]
#
#   --repo DIR     the local repository tools/build-packages made (artifacts/build/repo)
#   --edition NAME edition to install: desktop (default) or handheld
#   --no-fish      keep bash as the interactive shell (default: fish)
#   --yes          don't ask before changing the system
#
# Examples:
#   ./bootstrap.sh --repo artifacts/build/repo
#   ./bootstrap.sh --repo artifacts/build/repo --edition handheld
#
# Steps, each safe to rerun:
#   1. Add Omarchy's signing key and edge repository (after CachyOS's, so
#      CachyOS and Arch packages win wherever both exist), and the local
#      omacachy repository first (its curated packages win over CachyOS's).
#   2. Remove the CachyOS defaults in profiles/cachyos-remove.packages.
#   3. Install the core set from profiles/omarchy-packages.tsv plus the swaps
#      and omacachy's own packages.
#   4. Seed this user's home from /etc/skel without overwriting anything,
#      retire CachyOS's fish config, and run omacachy-apply-desktop.

set -euo pipefail

root=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
repo=""
edition=desktop
fish=1
assume_yes=0

usage() { sed -n '2,15p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; }

while (($#)); do
  case "$1" in
    --repo) repo=${2:-}; shift 2 ;;
    --edition) edition=${2:-}; shift 2 ;;
    --no-fish) fish=0; shift ;;
    --yes) assume_yes=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; exit 1 ;;
  esac
done

say() { printf '\e[32m==>\e[0m %s\n' "$*"; }
die() { printf '\e[31mError:\e[0m %s\n' "$*" >&2; exit 1; }

case "$edition" in
  desktop|handheld) ;;
  *) die "unknown edition '$edition' (expected: desktop or handheld)" ;;
esac

# --- Preflight ---------------------------------------------------------------

(( EUID != 0 )) || die "run as the user who will log in, not root (sudo is used where needed)"
[[ -n $repo && -f $repo/omacachy.db ]] || die "--repo must point at the directory tools/build-packages made (it holds omacachy.db)"
repo=$(cd "$repo" && pwd)
grep -q '^ID=cachyos$' /etc/os-release || die "this is not CachyOS (/etc/os-release)"
command -v pacman >/dev/null || die "pacman not found"
sudo true || die "sudo is required"

if (( ! assume_yes )); then
  echo "This adds Omarchy's repository, removes $(grep -cvE '^\s*(#|$)' "$root/profiles/cachyos-remove.packages") CachyOS default packages,"
  echo "installs the Omarchy desktop and sets it up for $USER."
  read -r -p "Continue? [y/N] " answer
  [[ $answer == [yY]* ]] || exit 1
fi

# --- 1. Repositories ---------------------------------------------------------

omarchy_key=40DFB630FF42BCFFB047046CF0134EE680CAC571
if ! sudo pacman-key --list-keys "$omarchy_key" &>/dev/null; then
  say "Adding Omarchy's package signing key"
  sudo pacman-key --recv-keys "$omarchy_key"
  sudo pacman-key --lsign-key "$omarchy_key"
fi

add_repo() {
  local name=$1 body=$2
  if grep -q "^\[$name\]" /etc/pacman.conf; then
    return 0
  fi
  say "Adding the [$name] repository"
  printf '\n[%s]\n%s\n' "$name" "$body" | sudo tee -a /etc/pacman.conf >/dev/null
}
# Appended after CachyOS's and Arch's repositories: pacman takes a package
# from the first repository that has it.
add_repo omarchy 'Server = https://pkgs.omarchy.org/edge/$arch'
repo_path=$repo
if id -u alpm &>/dev/null && ! sudo -u alpm test -r "$repo/omacachy.db"; then
  repo_path=/var/cache/omacachy-repo
  say "Copying local repo to $repo_path (pacman's alpm user cannot read $repo)"
  sudo rm -rf "$repo_path"
  sudo cp -a "$repo" "$repo_path"
  sudo chmod -R a+rX "$repo_path"
fi
add_repo omacachy "SigLevel = Optional TrustAll
Server = file://$repo_path"
# [omacachy] goes first: it carries a few packages in place of CachyOS's
# (profiles/curated-stack.tsv). omacachy-keyring does the same on upgrades.
sudo sh "$root/packages/omacachy-keyring/omacachy-repo-first"

say "Refreshing package databases and upgrading"
sudo pacman -Syu --noconfirm

# --- 2. CachyOS defaults omacachy leaves out --------------------------------

mapfile -t unwanted < <(grep -vE '^\s*(#|$)' "$root/profiles/cachyos-remove.packages")
installed=()
for pkg in "${unwanted[@]}"; do
  pacman -Q "$pkg" &>/dev/null && installed+=("$pkg")
done
if (( ${#installed[@]} )); then
  say "Removing CachyOS defaults: ${installed[*]}"
  if ! sudo pacman -Rns --noconfirm "${installed[@]}"; then
    # Something else still needs one of them: remove what can go, report the rest.
    for pkg in "${installed[@]}"; do
      sudo pacman -Rns --noconfirm "$pkg" 2>/dev/null || echo "  kept $pkg: another installed package requires it"
    done
  fi
fi

# --- 3. The omacachy package set --------------------------------------------

mapfile -t core < <(awk -F'\t' '!/^#/ && NF > 1 && $2 == "core" { print $1 }' "$root/profiles/omarchy-packages.tsv")
# Swaps (PRUNE.md) and omacachy's own packages.
extra=(strata tealdeer power-profiles-daemon omacachy omacachy-settings omacachy-fish)
if [[ $edition != desktop ]]; then
  edition_file="$root/profiles/editions/$edition.packages"
  [[ -f $edition_file ]] || die "edition manifest missing: $edition_file"
  mapfile -t edition_pkgs < <(grep -vE '^\s*(#|$)' "$edition_file")
  extra+=("${edition_pkgs[@]}")
fi
say "Installing ${#core[@]} core packages and omacachy ($edition)"
sudo pacman -S --needed --noconfirm "${core[@]}" "${extra[@]}"

# --- 4. This user's desktop --------------------------------------------------

say "Seeding $HOME from /etc/skel (existing files are kept)"
cp -rn /etc/skel/. "$HOME/"

# cachyos-fish-config is replaced by omacachy-fish; its stock config.fish
# sources a file that is now gone.
fish_config=$HOME/.config/fish/config.fish
if [[ -f $fish_config ]] && grep -q '/usr/share/cachyos-fish-config/' "$fish_config"; then
  mv "$fish_config" "$fish_config.cachyos-backup"
  printf '# Your fish config. omacachy-fish sets the defaults; override them here.\n' >"$fish_config"
  say "Retired CachyOS's config.fish (backup: $fish_config.cachyos-backup)"
fi

say "Setting up the Omarchy desktop"
sudo omacachy-apply-desktop --user "$USER"

if (( fish )); then
  omacachy-setup-fish
fi

say "Done. Reboot, then log in to the Omarchy session in SDDM."
