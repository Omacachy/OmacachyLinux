function psmem --description 'Processes by memory use (top N, default 10)'
    set -l n 10
    set -q argv[1]; and set n $argv[1]
    ps auxf | sort -nr -k 4 | head -n $n
end
