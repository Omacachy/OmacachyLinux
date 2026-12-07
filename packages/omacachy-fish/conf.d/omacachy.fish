# omacachy fish defaults: Omarchy's environment and tool init, plus the
# CachyOS conveniences worth keeping. Ships in vendor_conf.d, so
# ~/.config/fish/config.fish runs after it and overrides anything here.

# A graphical session gets OMARCHY_PATH from Omarchy's env-bootstrap; a fish
# login on a text console doesn't, and omarchy-i18n (fastfetch's greeting)
# fails under set -u without it.
set -q OMARCHY_PATH; or set -gx OMARCHY_PATH /usr/share/omarchy

set -gx SUDO_EDITOR "$EDITOR"
set -gx BAT_THEME ansi
set -g fish_history_max_size 32768
set -gx FZF_DEFAULT_OPTS '--cycle --layout=default --height=90% --preview-window=wrap --marker="*"'
set -gx fzf_history_opts
set -gx MANROFFOPT -c
set -gx MANPAGER "sh -c 'col -bx | bat -l man -p'"

# done.fish: notify when a command that ran longer than 10 s finishes.
set -g __done_min_cmd_duration 10000
set -g __done_notification_urgency_level low

fish_add_path ~/.local/bin ~/.cargo/bin

# fish-compatible .profile additions
if test -f ~/.fish_profile
    source ~/.fish_profile
end

if status is-interactive
    if command -q mise
        mise activate fish | source
    end
    if command -q zoxide
        zoxide init fish | source
    end
    if command -q starship
        starship init fish | source
    end
    if functions -q fzf_configure_bindings
        fzf_configure_bindings --processes=
    end

    # !! and !$ from bash
    if test "$fish_key_bindings" = fish_vi_key_bindings
        bind -M insert ! __omacachy_bang
        bind -M insert '$' __omacachy_bang_args
    else
        bind ! __omacachy_bang
        bind '$' __omacachy_bang_args
    end
end
