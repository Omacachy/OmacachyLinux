function fastfetch --wraps fastfetch --description 'fastfetch with the themed Omarchy + CachyOS logo'
    # Omarchy renders this on every theme switch (omarchy-theme-set-fastfetch).
    set -l logo ~/.local/state/omarchy/current/theme/fastfetch-logo.png

    # A logo the caller picked, output that isn't a terminal, or no rendered
    # logo yet: plain fastfetch with its usual config.
    if not isatty stdout; or not test -f $logo; or string match -qr -- '^(--logo|-l$|--sixel|--kitty|--chafa|--iterm)' $argv
        command fastfetch $argv
        return
    end

    # Images need a protocol the terminal speaks: sixel in foot, the kitty
    # protocol in kitty and Ghostty. Anything else, and tmux (which may not pass
    # images through), gets the same picture in coloured blocks via chafa.
    # TERM can't tell them apart: Omarchy runs foot as xterm-256color. kitty and
    # Ghostty announce themselves in the environment; foot is the shell's parent.
    set -l type chafa
    if not set -q TMUX
        set -l parent (ps -o comm= -p (ps -o ppid= -p $fish_pid | string trim) 2>/dev/null | string trim)
        if set -q KITTY_WINDOW_ID; or test "$TERM" = xterm-kitty
            set type kitty
        else if test "$TERM_PROGRAM" = ghostty; or test "$TERM" = xterm-ghostty
            set type kitty
        else if contains -- "$parent" foot footclient; or string match -q 'foot*' -- "$TERM"
            set type sixel
        end
    end

    # Sixel shows the image pixel for pixel: it is rendered at the size of
    # Omarchy's own 54x26 logo, and fastfetch's resize would only blur it.
    # kitty scales smoothly itself and chafa draws in cells, so they get the
    # cell size.
    if test $type = sixel
        command fastfetch --logo-type $type --logo $logo $argv
    else
        command fastfetch --logo-type $type --logo $logo --logo-width 54 --logo-height 26 $argv
    end
end
