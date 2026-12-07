function cleanup --description 'Remove orphaned packages'
    set -l orphans (pacman -Qtdq)
    if test (count $orphans) -eq 0
        echo 'No orphaned packages.'
        return 0
    end
    sudo pacman -Rns $orphans
end
