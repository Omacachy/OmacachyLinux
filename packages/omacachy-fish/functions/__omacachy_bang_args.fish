function __omacachy_bang_args --description 'Expand !$ to the previous command'"'"'s last argument'
    switch "$(commandline -t)"
        case '!'
            commandline -t ''
            commandline -f history-token-search-backward
        case '*'
            commandline -i '$'
    end
end
