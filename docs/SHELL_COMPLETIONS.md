# Shell Completions

Tab completion for the subcommands of `computer-use-linux` and its short alias `cul`.
After the subcommand, the snippets fall back to file names.

## Bash

Add to `~/.bashrc`:

```bash
_cul() {
  local cur="${COMP_WORDS[COMP_CWORD]}" i
  local commands="
    setup setup-gnome caps observe windows window launch tree tree-page
    find click click-text fill move scroll drag set-text key type
    screenshot do wait sleep run screen keys terms term-read term-send
    sessions cleanup cursor cursor-hide point bench service skill
  "
  COMPREPLY=()
  for ((i = 1; i < COMP_CWORD; i++)); do
    case "${COMP_WORDS[i]}" in
      --agent) ((i++)) ;;   # skip the agent name
      -*) ;;
      *) return ;;          # subcommand already given
    esac
  done
  ((i > COMP_CWORD)) && return
  COMPREPLY=($(compgen -W "$commands --json --agent --version" -- "$cur"))
}
complete -o default -F _cul computer-use-linux cul
```

## Zsh

Add to `~/.zshrc`, after `compinit` has run:

```zsh
_cul() {
  local -a commands
  commands=(
    setup setup-gnome caps observe windows window launch tree tree-page
    find click click-text fill move scroll drag set-text key type
    screenshot do wait sleep run screen keys terms term-read term-send
    sessions cleanup cursor cursor-hide point bench service skill
  )
  _arguments \
    '--json[machine-readable output]' \
    '--agent[agent name]:name:' \
    '--version[show version]' \
    "1:command:($commands)" \
    '*:file:_files'
}
compdef _cul computer-use-linux cul
```

## Fish

Save as `~/.config/fish/conf.d/cul.fish`:

```fish
set -l commands \
    setup setup-gnome caps observe windows window launch tree tree-page \
    find click click-text fill move scroll drag set-text key type \
    screenshot do wait sleep run screen keys terms term-read term-send \
    sessions cleanup cursor cursor-hide point bench service skill

for c in computer-use-linux cul
    complete -c $c -n "not __fish_seen_subcommand_from $commands" -f -a "$commands"
    complete -c $c -n "not __fish_seen_subcommand_from $commands" -l json -d "machine-readable output"
    complete -c $c -n "not __fish_seen_subcommand_from $commands" -l agent -x -d "agent name"
    complete -c $c -n "not __fish_seen_subcommand_from $commands" -l version -d "show version"
end
```

Open a new shell, type `cul ` and press Tab. For the options of one subcommand, run
`cul <subcommand> --help`.
