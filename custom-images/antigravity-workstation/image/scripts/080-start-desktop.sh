#!/bin/bash
# 080-start-desktop.sh — Start XFCE4 desktop via KasmVNC, serve on port 80
# Runs as a workstation startup script in /etc/workstation-startup.d/
# This script runs as root; we configure and launch KasmVNC for the 'user' account.

# Don't use set -e — we want to log errors, not die silently
set +e

DISPLAY_NUM=1
WEB_PORT=80
RESOLUTION="1920x1080"
WS_USER="user"
HOME_DIR="/home/${WS_USER}"

echo "[080-start-desktop] Starting XFCE4 desktop via KasmVNC on port ${WEB_PORT}..."

# Wait for user account to exist (created by 010_add-user.sh)
for i in $(seq 1 30); do
    id "${WS_USER}" &>/dev/null && break
    echo "[080-start-desktop] Waiting for user '${WS_USER}' to exist... (attempt ${i}/30)"
    sleep 1
done

if ! id "${WS_USER}" &>/dev/null; then
    echo "[080-start-desktop] ERROR: User '${WS_USER}' does not exist after 30s. Aborting."
    exit 1
fi

# Create VNC config directory (owned by user)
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

# Create xstartup to launch XFCE4
cat > "${HOME_DIR}/.vnc/xstartup" << 'XSTARTUP'
#!/bin/sh
unset SESSION_MANAGER
unset DBUS_SESSION_BUS_ADDRESS
export XDG_SESSION_TYPE=x11
exec startxfce4
XSTARTUP
chmod +x "${HOME_DIR}/.vnc/xstartup"

# Generate a random VNC password at boot (purely ceremonial — Cloud Workstations
# proxy handles real auth via IAM, this just satisfies KasmVNC's startup requirement)
VNC_PASS=$(openssl rand -base64 12)
runuser -u "${WS_USER}" -- bash -c "printf '%s\n%s\n' '${VNC_PASS}' '${VNC_PASS}' | kasmvncpasswd -u ${WS_USER} -w" 2>&1 || \
    printf '%s\n%s\nyes\n' "${VNC_PASS}" "${VNC_PASS}" | runuser -u "${WS_USER}" -- kasmvncpasswd "${HOME_DIR}/.vnc/passwd" 2>&1 || \
    echo "[080-start-desktop] WARNING: Could not set VNC password"

# Fix ownership — everything in .vnc must be owned by user
chown -R "${WS_USER}:${WS_USER}" "${HOME_DIR}/.vnc"

# Start dbus session bus if not running (required by XFCE)
if [ ! -e /run/dbus/system_bus_socket ]; then
    mkdir -p /run/dbus
    dbus-daemon --system --fork 2>/dev/null || true
fi

# Start KasmVNC server as user
# Using -websocketPort to override the config and bind to port 80
# Running as root so we can bind to privileged port 80, then the VNC session runs as user
echo "[080-start-desktop] Launching kasmvncserver on display :${DISPLAY_NUM}..."
kasmvncserver \
    ":${DISPLAY_NUM}" \
    -geometry "${RESOLUTION}" \
    -depth 24 \
    -websocketPort "${WEB_PORT}" \
    -sslOnly 0 \
    -interface 0.0.0.0 \
    -xstartup "${HOME_DIR}/.vnc/xstartup" \
    -Log "*:stderr:30" 2>&1 &

# Give it a moment to start
sleep 3

# Verify it started
if netstat -tlnp 2>/dev/null | grep -q ":${WEB_PORT}" || \
   grep -q "Listening" /tmp/.X${DISPLAY_NUM}-lock 2>/dev/null || \
   test -e /tmp/.X11-unix/X${DISPLAY_NUM}; then
    echo "[080-start-desktop] ✅ KasmVNC desktop started on port ${WEB_PORT} (display :${DISPLAY_NUM})"
else
    echo "[080-start-desktop] ⚠️  KasmVNC may not have started correctly. Check ~/.vnc/*.log"
    ls -la "${HOME_DIR}/.vnc/"*.log 2>/dev/null
    cat "${HOME_DIR}/.vnc/"*.log 2>/dev/null | tail -20
fi
