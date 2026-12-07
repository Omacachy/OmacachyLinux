function jctl --description 'Errors from this boot'
    journalctl -p 3 -xb $argv
end
