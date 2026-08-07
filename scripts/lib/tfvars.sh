#!/bin/bash
# Consolidated tfvars reader — single place to fix parsing logic.
# Source this: source "$(dirname "$0")/lib/tfvars.sh"

# Read a value from a .tfvars file.
# Usage: tfvars_read <key> <file>
# Returns: unquoted value, or empty string if key/file not found.
tfvars_read() {
    local key="$1" file="$2"
    [ -f "$file" ] || { echo ""; return; }
    local line
    line=$(grep "^${key}[[:space:]]*=" "$file" 2>/dev/null | head -1) || { echo ""; return; }
    if echo "$line" | grep -q '"'; then
        echo "$line" | cut -d '"' -f 2
    else
        echo "$line" | cut -d '=' -f 2 | tr -d ' '
    fi
}

# Check if a key exists in a .tfvars file.
# Usage: tfvars_has <key> <file>
# Returns: 0 (true) if found, 1 (false) if not.
tfvars_has() {
    local key="$1" file="$2"
    [ -f "$file" ] && grep -q "^${key}[[:space:]]*=" "$file" 2>/dev/null
}
