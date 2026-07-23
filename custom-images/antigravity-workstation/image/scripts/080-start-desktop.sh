#!/bin/bash
# 080-start-desktop.sh — Start XFCE4 desktop via KasmVNC, serve on port 80
# Runs as a workstation startup script in /etc/workstation-startup.d/

set -e

# Wait for display manager readiness
sleep 2

DISPLAY_NUM=1
VNC_PORT=$((5900 + DISPLAY_NUM))
WEB_PORT=80
RESOLUTION="1920x1080"

# Determine the user — Cloud Workstations creates the user dynamically
WS_USER="${USER:-user}"
HOME_DIR=$(eval echo "~${WS_USER}")

# Create VNC config directory
mkdir -p "${HOME_DIR}/.vnc"

# Generate KasmVNC config
cat > "${HOME_DIR}/.vnc/kasmvnc.yaml" << 'YAML'
desktop:
  resolution:
    width: 1920
    height: 1080
  allow_resize: true
network:
  protocol: http
  interface: 0.0.0.0
  websocket_port: 80
  ssl:
    require_ssl: false
  udp:
    public_ip: auto
user_session:
  session_type: xfce
YAML

# Set a default VNC password (Cloud Workstations handles auth at the proxy level)
echo -e "workstation\nworkstation\n" | kasmvncpasswd -u "${WS_USER}" -w

# Configure XFCE as the desktop session
mkdir -p "${HOME_DIR}/.config"
cat > "${HOME_DIR}/.config/xfce4-session.xml" << 'XML'
<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfce4-session" version="1.0">
  <property name="general" type="empty">
    <property name="SessionName" type="string" value="Default"/>
  </property>
</channel>
XML

# Start KasmVNC server
# The -websocketPort flag serves the HTML5 client directly on port 80
kasmvncserver \
    ":${DISPLAY_NUM}" \
    -geometry "${RESOLUTION}" \
    -websocketPort "${WEB_PORT}" \
    -depth 24 \
    -sslOnly 0 \
    -SecurityTypes VncAuth \
    -interface 0.0.0.0 \
    -Log *:stderr:30 &

echo "KasmVNC desktop started on port ${WEB_PORT} (VNC :${DISPLAY_NUM})"
