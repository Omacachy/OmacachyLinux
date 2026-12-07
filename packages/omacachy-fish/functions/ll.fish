function ll --wraps eza --description 'Long listing, directories first'
    eza -l --group-directories-first --icons=auto $argv
end
