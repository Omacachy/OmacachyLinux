# The installer runs once, on tty1. Other consoles (Alt+F2) get a root shell.
# A VM test hands it answers through QEMU's fw_cfg (tools/vm install --answers).
if [[ $(tty) == /dev/tty1 && ! -e /run/omacachy-offline-install.started ]]; then
  : >/run/omacachy-offline-install.started
  answers=/sys/firmware/qemu_fw_cfg/by_name/opt/omacachy/answers/raw
  modprobe qemu_fw_cfg 2>/dev/null || true
  if [[ -r $answers ]]; then
    cp "$answers" /run/omacachy-answers.env
    /usr/local/bin/omacachy-offline-install --answers /run/omacachy-answers.env
  else
    /usr/local/bin/omacachy-offline-install
  fi
  echo
  echo "Installer exited. Run omacachy-offline-install to start it again."
fi
