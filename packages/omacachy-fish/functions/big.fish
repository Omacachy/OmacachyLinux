function big --description 'Installed packages by size'
    expac -H M '%m\t%n' | sort -h | nl
end
