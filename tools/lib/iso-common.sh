# Shared by tools/build-iso and tools/build-offline-iso. Expects $root.

# An ISO must carry the versions the hosted repo serves: one carrying a version
# the server later publishes with other contents would never be offered it.
# tools/publish-repo writes artifacts/build/repo/.published once the server has them.
repo_is_published() {
  [[ -f $root/artifacts/build/repo/.published ]] || return 1
  local pkg file rest rel ver name
  for pkg in "$root"/artifacts/build/repo/*.pkg.tar.zst; do
    file=${pkg##*/}; rest=${file%-*.pkg.tar.zst}
    rel=${rest##*-}; rest=${rest%-*}; ver=${rest##*-}; name=${rest%-*}
    grep -qxF "$name $ver $rel" "$root/artifacts/build/repo/.published" || return 1
  done
}

# A keyring for the build only, so verifying [omarchy] packages doesn't need
# Omarchy's key in the host's /etc/pacman.d/gnupg. artifacts/build/repo is signed
# (tools/build-packages), so the build verifies it too.
ensure_build_keyring() {
  local gnupg_dir=$1
  local omarchy_key=40DFB630FF42BCFFB047046CF0134EE680CAC571
  local omacachy_key=8A95FEECA87FA55935B3DA007F530C173158D6EB
  if ! pacman-key --gpgdir "$gnupg_dir" --list-keys "$omarchy_key" &>/dev/null; then
    say "Creating the build keyring in $gnupg_dir"
    rm -rf "$gnupg_dir"
    pacman-key --gpgdir "$gnupg_dir" --init
    pacman-key --gpgdir "$gnupg_dir" --populate archlinux cachyos
    pacman-key --gpgdir "$gnupg_dir" --recv-keys "$omarchy_key"
    pacman-key --gpgdir "$gnupg_dir" --lsign-key "$omarchy_key"
  fi
  if ! pacman-key --gpgdir "$gnupg_dir" --list-keys "$omacachy_key" &>/dev/null; then
    pacman-key --gpgdir "$gnupg_dir" --add "$root/packages/omacachy-keyring/omacachy.gpg"
    pacman-key --gpgdir "$gnupg_dir" --lsign-key "$omacachy_key"
  fi
}

# mkarchiso and pacstrap cache into the host's pacman cache, and a rebuild of
# an omacachy package keeps its version but not its bytes, so a copy cached by
# an earlier build fails the checksum. Ours always come from artifacts/build/repo.
drop_cached_omacachy_packages() {
  rm -f /var/cache/pacman/pkg/omacachy-*.pkg.tar.zst /var/cache/pacman/pkg/omacachy-*.pkg.tar.zst.sig
}
