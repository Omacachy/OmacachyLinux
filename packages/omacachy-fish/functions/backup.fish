function backup --argument-names file --description 'Copy FILE to FILE.bak'
    cp -- $file $file.bak
end
