# omacachy-fish

One fish setup for omacachy. It replaces both `omarchy-fish` 1.5.0 (Omarchy) and `cachyos-fish-config` 16 (CachyOS) through `provides`/`conflicts`/`replaces`. Everything installs into fish's vendor directories, so `~/.config/fish/config.fish` still runs last and overrides any of it.

## Shell model

bash stays the **login shell**, so the Hyprland session and Omarchy's scripts keep Omarchy's bash environment (`env-bootstrap`). Interactive terminals hand over to fish from `~/.bashrc`. `omacachy-setup-fish` installs that `.bashrc` (with a backup), and `omacachy-setup-fish --undo` restores the newest backup.

The handoff template is **fixed for Omarchy 4**. `omarchy-fish` 1.5.0's template sources `~/.local/share/omarchy/default/bash/rc`, which is the Omarchy 3 path. This one sources `/usr/share/omarchy/default/bash/env-bootstrap` and `$OMARCHY_PATH/default/bash/rc`, the same as Omarchy 4's own `default/bashrc`.

## What comes from where

| | From Omarchy | From CachyOS | Left out |
|---|---|---|---|
| Prompt | starship (themed by Omarchy) | | pure prompt |
| Tool init | mise, zoxide, starship, fzf.fish bindings | | |
| Environment | `SUDO_EDITOR`, `BAT_THEME`, history size, `FZF_DEFAULT_OPTS`, bat man pages | `~/.local/bin` and `~/.cargo/bin` on PATH, `~/.fish_profile` | |
| Key bindings | | fish defaults plus `!!` and `!$` (a `!` anywhere else, even inside a quoted string spanning lines, types itself) | Omarchy's forced vi mode (Omarchy's bash and CachyOS's fish both use the default bindings) |
| Greeting | | fastfetch at startup, now with the themed Omarchy + CachyOS logo | |
| Listing | `ls`, `lsa`, `lt`, `lta` (eza) | `ll`, `la` | CachyOS's `ls` alias (it would shadow Omarchy's) |
| Functions | `n`, `g`/`ga`/`gcm`/`gcam`/`gcad`/`gd`, `d`, `t`, `tsl`, `ff`/`eff`/`sff`, `zd`/`cd`, `open`, `compress`/`decompress`, `img2*`, `transcode-video-*`, `iso2sd`, `format-drive`, `fip`/`dip`/`lip`, `...`, `....` | `history` (timestamps), `backup`, `big`, `rip`, `cleanup`, `jctl`, `psmem`, `mirror`, done.fish notifications | **AI shortcuts** `c`, `cx` (claude with permissions skipped), `ic`, `icx`, `nic`, `nicx`, `ix`, `tdl`, `tdlm`; `r` (rails); `try` (tobi-try is dropped) |
| CachyOS aliases | | | `update` (would bypass `omarchy update`), `grubup` (Limine here), `fixpacman`, `copy` (calls an undefined `trim-right`), `apt`/`apt-get` jokes, `tb` (termbin upload), `wget -c`, `hw` (hwinfo isn't installed) |
| Completions | `omarchy` CLI, fzf.fish | | |

`fastfetch` (a fish function) shows the themed Omarchy + CachyOS logo, which Omarchy renders on every theme switch (`patches/0014`):
- **foot:** sixel.
- **kitty and Ghostty:** the Kitty graphics protocol.
- **Other terminals, and anything inside tmux:** coloured blocks through chafa.

It steps aside (plain `fastfetch`) when you pass your own logo, when output isn't a terminal, or before a theme has rendered the logo.

## Checked

- `fish -n` passes on all 53 fish files.
- In a fish session with no user config and the package's functions first on the path: every kept function resolves, every dropped one is absent, done.fish picks up its 10 s threshold, `ll` and `psmem` run.
- The `fastfetch` function picks sixel for `TERM=foot`, kitty for `xterm-kitty` and `xterm-ghostty`, and chafa for `alacritty` and inside tmux. It passes `fastfetch --logo …` and piped output through untouched. Checked with a stub `fastfetch` under a pseudo-terminal.
- Builds with makepkg (`tools/build-packages`). **Not installed yet**, and the images themselves haven't been seen in a real terminal.
