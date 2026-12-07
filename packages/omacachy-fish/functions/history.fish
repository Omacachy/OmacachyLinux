function history --wraps history --description 'History with timestamps'
    builtin history --show-time='%F %T ' $argv
end
