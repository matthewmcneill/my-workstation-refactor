#!/bin/bash
set -e
TARGET_USER="user"
HOME_DIR="/home/$TARGET_USER"
ZSHRC_FILE="$HOME_DIR/.zshrc"
cat << 'EOF' > "$ZSHRC_FILE"
export ZSH=/opt/workstation/zsh
export HISTFILE=$HOME/.zsh_history
export HISTSIZE=10000
export SAVEHIST=10000
setopt HIST_IGNORE_ALL_DUPS
setopt HIST_FIND_NO_DUPS
setopt SHARE_HISTORY
source $ZSH/plugins/fast-syntax-highlighting/fast-syntax-highlighting.plugin.zsh
source $ZSH/plugins/zsh-autosuggestions/zsh-autosuggestions.zsh
fpath=($ZSH/plugins/zsh-completions/src $fpath)
EOF
chown $TARGET_USER:$TARGET_USER "$ZSHRC_FILE" 2>/dev/null || true
