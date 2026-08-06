#!/bin/bash
set -e
TARGET_USER="user"
HOME_DIR="/home/$TARGET_USER"
GEMINI_DIR="$HOME_DIR/.gemini"
PLUGINS_DIR="$GEMINI_DIR/config/plugins"
mkdir -p "$PLUGINS_DIR"
if [ -d "/opt/gemini-config/plugins" ]; then
    cp -rn /opt/gemini-config/plugins/* "$PLUGINS_DIR/" 2>/dev/null || true
fi
SETTINGS_FILE="$GEMINI_DIR/settings.json"
if [ ! -f "$SETTINGS_FILE" ]; then
    cat << 'EOF' > "$SETTINGS_FILE"
{
  "version": "1.0",
  "configured": true
}
EOF
fi
GCP_PROJECT=$(curl -s -H "Metadata-Flavor: Google" "http://metadata.google.internal/computeMetadata/v1/project/project-id" 2>/dev/null || true)
if [ -z "$GCP_PROJECT" ]; then
    GCP_PROJECT="failed-to-set"
fi
CLI_DIR="$GEMINI_DIR/antigravity-cli"
mkdir -p "$CLI_DIR"
CLI_SETTINGS_FILE="$CLI_DIR/settings.json"
if [ ! -f "$CLI_SETTINGS_FILE" ]; then
    cat << EOF > "$CLI_SETTINGS_FILE"
{
  "editor": "code",
  "gcp": {
    "project": "${GCP_PROJECT}",
    "location": "global"
  }
}
EOF
fi
chown -R $TARGET_USER:$TARGET_USER "$GEMINI_DIR"
chmod -R 755 "$GEMINI_DIR"
echo "Initialized $GEMINI_DIR for user."
