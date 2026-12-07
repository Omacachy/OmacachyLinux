function la --wraps eza --description 'List all files, directories first'
    eza -a --group-directories-first --icons=auto $argv
end
