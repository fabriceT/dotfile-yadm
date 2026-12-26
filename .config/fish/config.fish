# XDG compliance
set -gx XDG_DATA_HOME $HOME/.local/share
set -gx XDG_CONFIG_HOME $HOME/.config
set -gx XDG_STATE_HOME $HOME/.local/state
set -gx XDG_CACHE_HOME $HOME/.cache

set -gx ANSIBLE_HOME $XDG_DATA_HOME/ansible
set -gx HISTFILE $XDG_STATE_HOME/bash/history
set -gx CARGO_HOME $XDG_DATA_HOME/cargo
set -gx GNUPGHOME $XDG_DATA_HOME/gnupg
set -xg GOPATH $XDG_DATA_HOME/go
set -gx LESSHISTFILE $XDG_STATE_HOME/less/history
set -gx SQLITE_HISTORY $XDG_CACHE_HOME/sqlite_history
set -xg PARALLEL_HOME $XDG_CONFIG_HOME/parallel
set -xg IMAPFILTER_HOME $XDG_CONFIG_HOME/imapfilter
set -xg RUSTUP_HOME $XDG_DATA_HOME/rustup
set -xg MINETEST_USER_PATH $XDG_DATA_HOME/minetest
set -xg MINIKUBE_HOME $XDG_DATA_HOME/minikube
set -xg WGETRC $XDG_CONFIG_HOME/wgetrc
set -xg MBSYNCRC $XDG_CONFIG_HOME/isync/mbsyncrc
set -xg _JAVA_OPTIONS -Djava.util.prefs.userRoot=$XDG_CONFIG_HOME/java
set -xg PYTHONSTARTUP $XDG_CONFIG_HOME/python/pythonrc

# Fix act https://github.com/nektos/act/issues/303
set -gx DOCKER_HOST unix://$XDG_RUNTIME_DIR/podman/podman.sock
set -gx MOZ_ENABLE_WAYLAND 1
set -gx AQUA_GLOBAL_CONFIG $HOME/.config/aquaproj-aqua/aqua.yaml
set -gx LIBVA_DRIVER_NAME i965

set -gx EDITOR micro
set -gx OLLAMA_EDITOR micro

# pacdiff
set -gx DIFFPROG delta
set -gx MERGEPROG mergiraf merge

set -gx SSH_AUTH_SOCK $XDG_RUNTIME_DIR/gcr/ssh

# Aliases XDG (wget, mbsync, dosbox)
alias wget='wget --hsts-file="$XDG_DATA_HOME/wget-hsts"'
alias mbsync='mbsync -c "$XDG_CONFIG_HOME/isync/mbsyncrc"'
alias dosbox='dosbox -conf "$XDG_CONFIG_HOME/dosbox/dosbox.conf"'

if status --is-interactive
    #zoxide init fish | source
    intelli-shell init fish | source
    # Hack pour intelli-shell
    bind --erase --preset -M insert ctrl-space
    bind --erase ctrl-space
    bind -M insert ctrl-space _intelli_search

    tv init fish | source
    bind -M insert ctrl-t tv_smart_autocomplete

    # atuin
    #set -gx ATUIN_NOBIND true
    #atuin init fish --disable-up-arrow | source
    #bind \cr _atuin_search
    #bind -M insert \cr _atuin_search

    source ~/.config/fish/alias.fish
end

fish_add_path $GOPATH/bin ~/.local/bin ~/.local/share/aquaproj-aqua/bin $CARGO_HOME/bin
