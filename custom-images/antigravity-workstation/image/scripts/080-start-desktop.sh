#!/bin/bash
# 080-start-desktop.sh — Start XFCE4 desktop via KasmVNC, serve on port 80
# Runs as a workstation startup script in /etc/workstation-startup.d/
# This script runs as root; we use sysctl to allow user to bind port 80.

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

# ── Allow unprivileged user to bind port 80 ──
sysctl -w net.ipv4.ip_unprivileged_port_start=80

# ── Expand /dev/shm from default 64MB to 2GB ──
# Chrome/Electron use shared memory heavily for renderer processes.
# The Docker default of 64MB causes SIGKILL on renderer tabs.
mount -o remount,size=2G /dev/shm 2>/dev/null || echo "[080-start-desktop] WARNING: Could not remount /dev/shm"

# ── Generate self-signed SSL cert if missing (KasmVNC requires it even with sslOnly 0) ──
CERT_DIR="${HOME_DIR}/.vnc"
mkdir -p "${CERT_DIR}"
if [ ! -f "${CERT_DIR}/self.pem" ]; then
    echo "[080-start-desktop] Generating self-signed SSL certificate..."
    openssl req -x509 -nodes -days 3650 -newkey rsa:2048 \
        -keyout "${CERT_DIR}/self.key" \
        -out "${CERT_DIR}/self.pem" \
        -subj '/CN=localhost' 2>/dev/null
fi

# ── KasmVNC YAML config ──
# Note: user_session.session_type must be shared|exclusive, NOT a DE name
cat > "${CERT_DIR}/kasmvnc.yaml" << YAML
desktop:
  resolution:
    width: 1920
    height: 1080
  allow_resize: true
network:
  protocol: http
  interface: 0.0.0.0
  websocket_port: ${WEB_PORT}
  ssl:
    require_ssl: false
    pem_certificate: ${CERT_DIR}/self.pem
    pem_key: ${CERT_DIR}/self.key
  udp:
    public_ip: auto
YAML

# ── Create xstartup to launch XFCE4 ──
cat > "${CERT_DIR}/xstartup" << 'XSTARTUP'
#!/bin/sh
unset SESSION_MANAGER
unset DBUS_SESSION_BUS_ADDRESS
export XDG_SESSION_TYPE=x11
exec startxfce4
XSTARTUP
chmod +x "${CERT_DIR}/xstartup"

# ── Mark DE as already selected — bypasses KasmVNC's interactive select-de.sh ──
touch "${CERT_DIR}/.de-was-selected"

# ── Fix ownership ──
chown -R "${WS_USER}:${WS_USER}" "${CERT_DIR}"

# ── Set VNC password ──
# Random per-boot password (ceremonial — Cloud Workstations proxy handles real auth via IAM)
VNC_PASS=$(openssl rand -base64 12)
runuser -u "${WS_USER}" -- bash -c "printf '%s\n%s\n' '${VNC_PASS}' '${VNC_PASS}' | kasmvncpasswd -u ${WS_USER} -w" 2>/dev/null || \
    echo "[080-start-desktop] WARNING: Could not set VNC password"

echo ""
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║  KasmVNC Desktop Credentials (random per boot)              ║"
echo "║                                                              ║"
echo "║  Username: ${WS_USER}"
echo "║  Password: ${VNC_PASS}"
echo "║                                                              ║"
echo "║  NOTE: When connecting via Cloud Workstations proxy you      ║"
echo "║  should NOT need these — IAM handles auth automatically.     ║"
echo "║  Use these only if you see a KasmVNC login prompt.           ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""

# ── Start dbus if needed (required by XFCE) ──
if [ ! -e /run/dbus/system_bus_socket ]; then
    mkdir -p /run/dbus
    dbus-daemon --system --fork 2>/dev/null || true
fi

# ── Launch KasmVNC as user (sysctl allows binding port 80) ──
echo "[080-start-desktop] Launching kasmvncserver as '${WS_USER}' on display :${DISPLAY_NUM}..."
runuser -u "${WS_USER}" -- bash -c "
    export HOME=${HOME_DIR}
    export DISPLAY=:${DISPLAY_NUM}
    kasmvncserver :${DISPLAY_NUM} \
        -geometry ${RESOLUTION} \
        -depth 24 \
        -websocketPort ${WEB_PORT} \
        -sslOnly 0 \
        -interface 0.0.0.0 \
        -xstartup ${CERT_DIR}/xstartup
" 2>&1 &

# Give it a moment to start
sleep 5

# Verify
HTTP_CODE=$(curl -s -o /dev/null -w '%{http_code}' http://localhost:${WEB_PORT} 2>/dev/null || echo "000")
if [ "${HTTP_CODE}" != "000" ]; then
    echo "[080-start-desktop] ✅ KasmVNC desktop started on port ${WEB_PORT} (HTTP ${HTTP_CODE})"
else
    echo "[080-start-desktop] ⚠️  KasmVNC may not have started. Check ${HOME_DIR}/.vnc/*.log"
    cat "${HOME_DIR}/.vnc/"*.log 2>/dev/null | tail -10
fi

# ── Set wallpaper on first boot ──
if [ -f /usr/share/backgrounds/antigravity_background.jpg ]; then
    # Wait for XFCE to initialise its config
    sleep 3
    runuser -u "${WS_USER}" -- bash -c "
        export DISPLAY=:${DISPLAY_NUM}
        xfconf-query -c xfce4-desktop -p /backdrop/screen0/monitorVNC-0/workspace0/last-image \
            -s /usr/share/backgrounds/antigravity_background.jpg --create -t string 2>/dev/null
        xfconf-query -c xfce4-desktop -p /backdrop/screen0/monitorVNC-0/workspace0/image-style \
            -s 5 --create -t int 2>/dev/null
    " && echo "[080-start-desktop] 🖼️  Wallpaper set" || true
fi
