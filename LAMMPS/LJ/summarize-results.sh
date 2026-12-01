#!/usr/bin/env bash
set -u
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
shopt -s nullglob
status=0
printed=0
for mode in cpu gpu; do
    logs=(small-${mode}-*/lammps.out medium-${mode}-*/lammps.out large-${mode}-*/lammps.out)
    if (( ${#logs[@]} )); then
        printed=1
        python3 3-collect-and-validate-results.py "${logs[@]}" || status=1
    fi
done
if (( ! printed )); then printf '\n'; fi
exit "$status"
