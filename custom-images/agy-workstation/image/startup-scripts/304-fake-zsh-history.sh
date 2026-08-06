#!/bin/bash
set -e
TARGET_USER="user"
HOME_DIR="/home/$TARGET_USER"
echo ": $(date +%s):0;gcloud auth login --update-adc" >> $HOME_DIR/.zsh_history
echo ": $(date +%s):0;gcloud auth application-default login" >> $HOME_DIR/.zsh_history
echo ": $(date +%s):0;gh auth login" >> $HOME_DIR/.zsh_history
chown $TARGET_USER:$TARGET_USER $HOME_DIR/.zsh_history 2>/dev/null || true
