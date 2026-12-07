# Shared TUI, logging, progress, and initramfs helpers for
# omacachy-offline-install.

SHARE=${SHARE:-/usr/share/omacachy-offline}
PREBUILT=/var/tmp/omacachy-initramfs

since_start() {
  local now=${EPOCHREALTIME/./}
  printf '%d.%03d' $(((now - ${START_US:-$now}) / 1000000)) $(((now - ${START_US:-$now}) / 1000 % 1000))
}

step() {
  local pct=$1
  shift
  printf '==> [%d:%02d] %s\n' $((SECONDS / 60)) $((SECONDS % 60)) "$*" >>"$LOG"
  [[ -n ${PROGRESS:-} ]] && printf '%s\t%s\n' "$pct" "$*" >"$PROGRESS" || true
}

run() {
  printf '+ [%s] %s\n' "$(since_start)" "$*" >>"$LOG"
  "$@" </dev/null >>"$LOG" 2>&1 || die "'$*' exited with status $?"
}

die() {
  local drawn=${LOGO_H:-${PROGRESS_PID:-}}
  printf 'FAILED: %s\n' "$*" >>"$LOG"
  stop_progress
  if [[ -n $drawn && -w /dev/tty ]]; then
    screen
    gum style --foreground 1 --padding "0 0 0 $PAD" "${DIE_PREFIX:-Failed}: $*"
    echo
    gum style --padding "0 0 0 $PAD" "The full log is in $LOG." \
      "${DIE_HINT:-Press Alt+F2 for another console.}"
    if [[ ${DIE_RETRY:-0} == 1 ]]; then
      read -r _ </dev/tty || true
      declare -F cleanup >/dev/null && cleanup || true
      exec "$0"
    fi
  else
    printf '\n%s: %s\nThe full log is in %s.\n' "${DIE_PREFIX:-Failed}" "$*" "$LOG" >&2
  fi
  exit 1
}

measure() {
  local size width
  size=$(stty size </dev/tty 2>/dev/null) || size="24 80"
  ROWS=${size% *} COLS=${size#* }
  LOGO="" LOGO_W=8 LOGO_H=1
  for width in 120 96 72; do
    if ((COLS >= width + 2)) && [[ -r $SHARE/logo-$width.ans ]]; then
      LOGO=$SHARE/logo-$width.ans LOGO_W=$width
      LOGO_H=$(wc -l <"$LOGO")
      break
    fi
  done
  PAD=$(((COLS - LOGO_W) / 2))
  ((PAD > 0)) || PAD=0
  PAD_SPACES=$(printf '%*s' "$PAD" "")
  export GUM_CHOOSE_PADDING="0 0 0 $PAD" GUM_FILTER_PADDING="0 0 0 $PAD" GUM_INPUT_PADDING="0 0 0 $PAD" \
    GUM_CONFIRM_PADDING="0 0 0 $PAD" GUM_SPIN_PADDING="0 0 0 $PAD"
}

draw_logo() {
  local row=$1 line
  if [[ -z $LOGO ]]; then
    printf '\e[%d;%dH\e[1;32mOmacachy\e[0m' "$row" "$((PAD + 1))"
    return
  fi
  while IFS= read -r line; do
    printf '\e[%d;%dH%s' "$row" "$((PAD + 1))" "$line"
    row=$((row + 1))
  done <"$LOGO"
}

center() {
  local row=$1 style=$2 text=$3 col
  col=$(((COLS - ${#text}) / 2 + 1))
  ((col > 0)) || col=1
  printf '\e[%d;1H\e[2K\e[%d;%dH\e[%sm%s\e[0m' "$row" "$row" "$col" "$style" "$text"
}

screen() {
  measure
  {
    printf '\e[0m\e[?25h\e[H\e[2J'
    draw_logo 2
    printf '\e[%d;1H' $((LOGO_H + 4))
  } >/dev/tty
}

notice() {
  screen
  gum style --foreground 1 --padding "0 0 0 $PAD" "$1"
  sleep "${2:-1}"
  screen
}

progress_loop() {
  local size="" top pct label p shown=0 elapsed
  while true; do
    if [[ $(stty size </dev/tty 2>/dev/null) != "$size" ]]; then
      measure
      size="$ROWS $COLS"
      top=$(((ROWS - LOGO_H - 4) / 2))
      ((top > 0)) || top=1
      { printf '\e[0m\e[?25l\e[H\e[2J'; draw_logo "$top"; } >/dev/tty
    fi
    IFS=$'\t' read -r pct label <"$PROGRESS" 2>/dev/null || true
    pct=${pct:-0}
    if [[ $pct == *-* && -n ${WRITE_PROGRESS:-} ]]; then
      p=$(tail -n 1 "$WRITE_PROGRESS" 2>/dev/null) || p=0
      if [[ $p == *" "* ]]; then
        local d=${p% *} t=${p#* }
        [[ $d =~ ^[0-9]+$ && $t =~ ^[0-9]+$ ]] && ((t > 0)) && p=$((d * 100 / t)) || p=0
      fi
      [[ $p =~ ^[0-9]+$ ]] || p=0
      pct=$((${pct%-*} + (${pct#*-} - ${pct%-*}) * p / 100))
    fi
    ((pct > shown)) && shown=$pct
    elapsed=$(((${EPOCHREALTIME/./} - START_US) / 1000000))
    {
      center $((top + LOGO_H + 2)) "1;32" "$(printf '%d%%   %d:%02d' "$shown" $((elapsed / 60)) $((elapsed % 60)))"
      center $((top + LOGO_H + 4)) 2 "${label:-}"
    } >/dev/tty
    sleep 0.25
  done
}

start_progress() {
  [[ -w /dev/tty ]] || return 0
  : >"$PROGRESS"
  progress_loop &
  PROGRESS_PID=$!
}

stop_progress() {
  [[ -n ${PROGRESS_PID:-} ]] || return 0
  kill "$PROGRESS_PID" 2>/dev/null || true
  wait "$PROGRESS_PID" 2>/dev/null || true
  PROGRESS_PID=""
  [[ -w /dev/tty ]] && printf '\e[0m\e[?25h' >/dev/tty || true
}

# Hand prebuilt images in $TARGET$PREBUILT to limine-mkinitcpio via a temporary
# mkinitcpio shim. Any build it asks for that is not prebuilt (a fallback)
# runs the real mkinitcpio.
install_limine_initramfs() {
  local kver shim=/var/tmp/omacachy-mkinitcpio real=/var/tmp/omacachy-mkinitcpio.real
  run cp "$TARGET/usr/bin/mkinitcpio" "$TARGET$real"
  cat >"$TARGET$shim" <<SHIM
#!/bin/bash
kver= out= fallback=
args=("\$@")
while ((\$#)); do
  case \$1 in
    --kernel) kver=\$2; shift 2 ;;
    --generate) out=\$2; shift 2 ;;
    -S) fallback=1; shift 2 ;;
    *) shift ;;
  esac
done
if [[ -z \$fallback && -n \$out && -f $PREBUILT/\$kver ]]; then
  exec mv "$PREBUILT/\$kver" "\$out"
fi
exec $real "\${args[@]}"
SHIM
  run chmod 755 "$TARGET$shim"
  run mount --bind "$TARGET$shim" "$TARGET/usr/bin/mkinitcpio"
  in_target limine-mkinitcpio
  run umount "$TARGET/usr/bin/mkinitcpio"
  for kver in "$TARGET$PREBUILT"/*; do
    [[ -e $kver ]] && die "limine-mkinitcpio did not take $kver"
  done
  run rm -rf "$TARGET$PREBUILT" "$TARGET$shim" "$TARGET$real"
}

parse_answers_file() {
  local file=$1 key value
  [[ -r $file ]] || die "answers file $file not readable"
  while IFS='=' read -r key value; do
    case "$key" in
      disk) disk=$value ;;
      username) username=$value ;;
      password) password=$value ;;
      luks_password) luks_password=$value ;;
      timezone) timezone=$value ;;
      language) language=$value ;;
      keyboard) keyboard=$value ;;
      hostname) hostname=$value ;;
      encrypt) encrypt=$value ;;
      install) install_mode=$value ;;
      ''|\#*) ;;
      *) die "unknown key '$key' in $file" ;;
    esac
  done <"$file"
}
