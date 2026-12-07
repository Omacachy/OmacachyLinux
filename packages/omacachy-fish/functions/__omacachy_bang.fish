function __omacachy_bang --description 'Expand !! to the previous command'
    switch "$(commandline -t)"
        case '!'
            commandline -t $history[1]
            commandline -f repaint
        case '*'
            commandline -i !
    end
end
