#!/bin/bash
# 080-start-desktop.sh — Start XFCE4 desktop via KasmVNC, serve on port 80
# Runs as a workstation startup script in /etc/workstation-startup.d/
# This script runs as root; KasmVNC binds to privileged port 80.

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

# ── Generate self-signed SSL cert (KasmVNC requires it even with sslOnly 0) ──
if [ ! -f /etc/ssl/private/ssl-cert-snakeoil.key ]; then
    echo "[080-start-desktop] Generating self-signed SSL certificate..."
    openssl req -x509 -nodes -days 3650 -newkey rsa:2048 \
        -keyout /etc/ssl/private/ssl-cert-snakeoil.key \
        -out /etc/ssl/certs/ssl-cert-snakeoil.pem \
        -subj '/CN=localhost' 2>/dev/null
fi

# ── Configure KasmVNC for the user ──
mkdir -p "${HOME_DIR}/.vnc"

# KasmVNC YAML config (note: user_session.session_type must be shared|exclusive, NOT a DE name)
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

# Mark DE as already selected — bypasses KasmVNC's interactive select-de.sh prompt
touch "${HOME_DIR}/.vnc/.de-was-selected"

chown -R "${WS_USER}:${WS_USER}" "${HOME_DIR}/.vnc"

# ── Configure root's VNC (server runs as root to bind port 80) ──
mkdir -p /root/.vnc
cp "${HOME_DIR}/.vnc/kasmvnc.yaml" /root/.vnc/kasmvnc.yaml
cp "${HOME_DIR}/.vnc/xstartup" /root/.vnc/xstartup
touch /root/.vnc/.de-was-selected

# ── Set VNC password ──
# Generate a random password at boot (purely ceremonial — Cloud Workstations
# proxy handles real auth via IAM, this just satisfies KasmVNC's requirement)
VNC_PASS=$(openssl rand -base64 12)
printf '%s\n%s\n' "${VNC_PASS}" "${VNC_PASS}" | kasmvncpasswd -u "${WS_USER}" -w 2>/dev/null || \
    echo "[080-start-desktop] WARNING: Could not set VNC password"

# Start dbus if not running (required by XFCE)
if [ ! -e /run/dbus/system_bus_socket ]; then
    mkdir -p /run/dbus
    dbus-daemon --system --fork 2>/dev/null || true
fi

# ── Launch KasmVNC as root (needed for port 80) ──
echo "[080-start-desktop] Launching kasmvncserver on display :${DISPLAY_NUM}..."
export HOME=/root
kasmvncserver \
    ":${DISPLAY_NUM}" \
    -geometry "${RESOLUTION}" \
    -depth 24 \
    -websocketPort "${WEB_PORT}" \
    -sslOnly 0 \
    -interface 0.0.0.0 \
    -xstartup "${HOME_DIR}/.vnc/xstartup" 2>&1 &

# Give it a moment to start
sleep 5

# Verify
HTTP_CODE=$(curl -s -o /dev/null -w '%{http_code}' http://localhost:${WEB_PORT} 2>/dev/null || echo "000")
if [ "${HTTP_CODE}" != "000" ]; then
    echo "[080-start-desktop] ✅ KasmVNC desktop started on port ${WEB_PORT} (HTTP ${HTTP_CODE})"
else
    echo "[080-start-desktop] ⚠️  KasmVNC may not have started. Check /root/.vnc/*.log"
    cat /root/.vnc/*.log 2>/dev/null | tail -10
fi
