_mlems_complete() {
    local current="${COMP_WORDS[COMP_CWORD]}"
    local -a preceding

    preceding=("${COMP_WORDS[@]:1:COMP_CWORD-1}")
    mapfile -t COMPREPLY < <(
        command MLEMS __complete "${preceding[@]}" "$current"
    )
}

complete -F _mlems_complete MLEMS