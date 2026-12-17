function __mlems_complete
    set -l tokens (commandline -opc)
    set -l current (commandline -ct)
    set -l preceding

    if test (count $current) -eq 0
        set current ''
    end

    if test (count $tokens) -gt 1
        set preceding $tokens[2..-1]
    end

    command MLEMS __complete $preceding $current
end

complete --command MLEMS --no-files --arguments '(__mlems_complete)'