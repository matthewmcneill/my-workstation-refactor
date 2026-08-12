#!/bin/bash
# 080-start-desktop.sh — Start XFCE4 desktop via nginx → KasmVNC
# Runs as a workstation startup script in /etc/workstation-startup.d/
#
# Architecture:
#   nginx (port 80) → KasmVNC (port 6901)
#
# Nginx handles:
#   - HEAD requests (KasmVNC returns 404 on HEAD, breaking console health check)
#   - WebSocket upgrades for VNC streaming
#   - CORS header stripping (console cross-origin probes)
#
# See docs/STATUS.md Issue #1c for full root cause analysis.

# Don't use set -e — we want to log errors, not die silently
set +e

DISPLAY_NUM=1
KASM_PORT=6901   # KasmVNC default websocket port for display :1
NGINX_PORT=80    # Cloud Workstations facing port
RESOLUTION="1920x1080"
WS_USER="user"
HOME_DIR="/home/${WS_USER}"

echo "[080-start-desktop] Starting XFCE4 desktop (nginx:${NGINX_PORT} → KasmVNC:${KASM_PORT})..."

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

# NOTE: sysctl for unprivileged port 80 binding removed — nginx (root)
# handles port 80, KasmVNC binds its default unprivileged port 6901.

# ── Expand /dev/shm from default 64MB to 2GB ──
# Chrome/Electron use shared memory heavily for renderer processes.
# The Docker default of 64MB causes SIGKILL on renderer tabs.
mount -o remount,size=2G /dev/shm 2>/dev/null || echo "[080-start-desktop] WARNING: Could not remount /dev/shm"

# ── Pre-create Antigravity user data directories ──
# Antigravity (Electron) needs writable ~/.config/Antigravity and
# ~/.antigravity/extensions at launch. Without these, it throws EACCES
# because /home/user/.config may not exist or may be root-owned.
mkdir -p "${HOME_DIR}/.config/Antigravity" "${HOME_DIR}/.antigravity/extensions"
chown -R "${WS_USER}:${WS_USER}" "${HOME_DIR}/.config" "${HOME_DIR}/.antigravity"
echo "[080-start-desktop] 📁 Antigravity user data directories ensured"

# ── Generate self-signed SSL cert if missing (KasmVNC requires it) ──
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
# KasmVNC listens on its default port (6901 for display :1).
# Nginx on port 80 reverse-proxies to it.
cat > "${CERT_DIR}/kasmvnc.yaml" << YAML
desktop:
  resolution:
    width: 1920
    height: 1080
  allow_resize: true
network:
  protocol: http
  interface: 0.0.0.0
  websocket_port: ${KASM_PORT}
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

# ── Create VNC user (required even with -disableBasicAuth) ──
# KasmVNC v1.4.0's Perl launcher requires a user record to exist, otherwise
# it blocks on an interactive "create user" prompt. The password is irrelevant
# since -disableBasicAuth bypasses the login screen entirely.
# Cloud Workstations proxy handles real auth via IAM (roles/workstations.user).
VNC_PASS="workstation"
runuser -u "${WS_USER}" -- bash -c "printf '%s\n%s\n' '${VNC_PASS}' '${VNC_PASS}' | kasmvncpasswd -u ${WS_USER} -w" 2>/dev/null || \
    echo "[080-start-desktop] WARNING: Could not set VNC password"

# ── Start dbus if needed (required by XFCE) ──
if [ ! -e /run/dbus/system_bus_socket ]; then
    mkdir -p /run/dbus
    dbus-daemon --system --fork 2>/dev/null || true
fi

# ── Launch KasmVNC on its default port (6901 for display :1) ──
# NOTE: Do NOT pass -sslOnly <value> — it's a boolean flag (no argument).
# Passing "-sslOnly 0" ENABLES SSL and orphans "0" as a positional arg,
# causing KasmVNC to bind to port 980 instead of 6901.
# SSL is disabled via kasmvnc.yaml (require_ssl: false) above.
echo "[080-start-desktop] Launching kasmvncserver as '${WS_USER}' on port ${KASM_PORT}..."
runuser -u "${WS_USER}" -- bash -c "
    export HOME=${HOME_DIR}
    export DISPLAY=:${DISPLAY_NUM}
    kasmvncserver :${DISPLAY_NUM} \
        -geometry ${RESOLUTION} \
        -depth 24 \
        -websocketPort ${KASM_PORT} \
        -interface 0.0.0.0 \
        -disableBasicAuth \
        -BlacklistThreshold 0 \
        -xstartup ${CERT_DIR}/xstartup
" 2>&1 &

# Give KasmVNC a moment to start
sleep 5

# Verify KasmVNC is up on its internal port
KASM_CODE=$(curl -s -o /dev/null -w '%{http_code}' http://localhost:${KASM_PORT} 2>/dev/null || echo "000")
if [ "${KASM_CODE}" != "000" ]; then
    echo "[080-start-desktop] ✅ KasmVNC started on port ${KASM_PORT} (HTTP ${KASM_CODE})"
else
    echo "[080-start-desktop] ⚠️  KasmVNC may not have started. Check ${HOME_DIR}/.vnc/*.log"
    cat "${HOME_DIR}/.vnc/"*.log 2>/dev/null | tail -10
fi

# ── Start nginx reverse proxy (port 80 → KasmVNC port 6901) ──
# Nginx handles HEAD requests (KasmVNC returns 404 on HEAD, breaking
# the Cloud Workstations console launcher health check).
echo "[080-start-desktop] Starting nginx reverse proxy on port ${NGINX_PORT}..."
nginx 2>&1 || echo "[080-start-desktop] ⚠️  nginx failed to start"

# Verify the full chain: nginx (80) → KasmVNC (6901)
sleep 1
NGINX_CODE=$(curl -s -o /dev/null -w '%{http_code}' http://localhost:${NGINX_PORT} 2>/dev/null || echo "000")
HEAD_CODE=$(curl -sI -o /dev/null -w '%{http_code}' http://localhost:${NGINX_PORT} 2>/dev/null || echo "000")
echo "[080-start-desktop] ✅ nginx proxy on port ${NGINX_PORT}: GET=${NGINX_CODE} HEAD=${HEAD_CODE}"

# ── Apply desktop customisations (first boot only) ──
XFCE_CONFIG="${HOME_DIR}/.config/xfce4"
PANEL_MARKER="${XFCE_CONFIG}/.panel-configured"

if [ ! -f "${PANEL_MARKER}" ]; then
    echo "[080-start-desktop] First boot detected — applying desktop customisations..."

    # Wait for XFCE to initialise its default config
    sleep 5

    # -- Wallpaper --
    if [ -f /usr/share/backgrounds/antigravity_background.jpg ]; then
        runuser -u "${WS_USER}" -- bash -c "
            export DISPLAY=:${DISPLAY_NUM}
            xfconf-query -c xfce4-desktop -p /backdrop/screen0/monitorVNC-0/workspace0/last-image \
                -s /usr/share/backgrounds/antigravity_background.jpg --create -t string 2>/dev/null
            xfconf-query -c xfce4-desktop -p /backdrop/screen0/monitorVNC-0/workspace0/image-style \
                -s 5 --create -t int 2>/dev/null
        " && echo "[080-start-desktop] 🖼️  Wallpaper set" || true
    fi

    # -- Bottom dock panel with app launchers --
    PANEL_DIR="${XFCE_CONFIG}/panel"
    PANEL_XML="${XFCE_CONFIG}/xfconf/xfce-perchannel-xml/xfce4-panel.xml"

    # Create launcher directories
    mkdir -p "${PANEL_DIR}/launcher-17" "${PANEL_DIR}/launcher-18" \
             "${PANEL_DIR}/launcher-19" "${PANEL_DIR}/launcher-20" \
             "${PANEL_DIR}/launcher-21"

    # Launcher 17: Chrome
    cp /usr/share/applications/google-chrome.desktop "${PANEL_DIR}/launcher-17/" 2>/dev/null || true
    # Launcher 18: Antigravity
    cp /usr/share/applications/antigravity.desktop "${PANEL_DIR}/launcher-18/" 2>/dev/null || true
    # Launcher 19: VS Code
    cp /usr/share/applications/code.desktop "${PANEL_DIR}/launcher-19/" 2>/dev/null || true
    # Launcher 20: Terminal
    cp /usr/share/applications/xfce4-terminal.desktop "${PANEL_DIR}/launcher-20/" 2>/dev/null || true
    # Launcher 21: File Manager
    cp /usr/share/applications/thunar.desktop "${PANEL_DIR}/launcher-21/" 2>/dev/null || true

    # Fix icon paths: XFCE icon theme resolution is unreliable inside KasmVNC,
    # so we replace symbolic icon names with absolute paths to the actual PNGs.
    sed -i 's|^Icon=google-chrome$|Icon=/usr/share/icons/hicolor/128x128/apps/google-chrome.png|' \
        "${PANEL_DIR}/launcher-17/google-chrome.desktop" 2>/dev/null || true
    sed -i 's|^Icon=vscode$|Icon=/usr/share/pixmaps/vscode.png|g' \
        "${PANEL_DIR}/launcher-19/code.desktop" 2>/dev/null || true
    sed -i 's|^Icon=org.xfce.terminal$|Icon=/usr/share/icons/hicolor/128x128/apps/org.xfce.terminal.png|' \
        "${PANEL_DIR}/launcher-20/xfce4-terminal.desktop" 2>/dev/null || true
    sed -i 's|^Icon=org.xfce.thunar$|Icon=/usr/share/icons/hicolor/128x128/apps/org.xfce.thunar.png|' \
        "${PANEL_DIR}/launcher-21/thunar.desktop" 2>/dev/null || true

    # Write panel XML config — top bar + bottom dock
    mkdir -p "$(dirname "${PANEL_XML}")"
    cat > "${PANEL_XML}" <<'PANEL_EOF'
<?xml version="1.0" encoding="UTF-8"?>

<channel name="xfce4-panel" version="1.0">
  <property name="configver" type="int" value="2"/>
  <property name="panels" type="array">
    <value type="int" value="1"/>
    <value type="int" value="2"/>
    <property name="dark-mode" type="bool" value="true"/>
    <!-- Panel 1: Top bar -->
    <property name="panel-1" type="empty">
      <property name="position" type="string" value="p=6;x=0;y=0"/>
      <property name="length" type="uint" value="100"/>
      <property name="position-locked" type="bool" value="true"/>
      <property name="icon-size" type="uint" value="16"/>
      <property name="size" type="uint" value="26"/>
      <property name="plugin-ids" type="array">
        <value type="int" value="1"/>
        <value type="int" value="2"/>
        <value type="int" value="3"/>
        <value type="int" value="4"/>
        <value type="int" value="5"/>
        <value type="int" value="6"/>
        <value type="int" value="8"/>
        <value type="int" value="11"/>
        <value type="int" value="12"/>
        <value type="int" value="13"/>
        <value type="int" value="14"/>
      </property>
    </property>
    <!-- Panel 2: Bottom dock -->
    <property name="panel-2" type="empty">
      <property name="autohide-behavior" type="uint" value="0"/>
      <property name="position" type="string" value="p=10;x=0;y=0"/>
      <property name="length" type="uint" value="1"/>
      <property name="position-locked" type="bool" value="true"/>
      <property name="size" type="uint" value="48"/>
      <property name="plugin-ids" type="array">
        <value type="int" value="15"/>
        <value type="int" value="16"/>
        <value type="int" value="17"/>
        <value type="int" value="18"/>
        <value type="int" value="19"/>
        <value type="int" value="20"/>
        <value type="int" value="21"/>
        <value type="int" value="22"/>
        <value type="int" value="23"/>
      </property>
    </property>
  </property>
  <property name="plugins" type="empty">
    <!-- Top bar plugins -->
    <property name="plugin-1" type="string" value="applicationsmenu"/>
    <property name="plugin-2" type="string" value="tasklist">
      <property name="grouping" type="uint" value="1"/>
    </property>
    <property name="plugin-3" type="string" value="separator">
      <property name="expand" type="bool" value="true"/>
      <property name="style" type="uint" value="0"/>
    </property>
    <property name="plugin-4" type="string" value="pager"/>
    <property name="plugin-5" type="string" value="separator">
      <property name="style" type="uint" value="0"/>
    </property>
    <property name="plugin-6" type="string" value="systray">
      <property name="square-icons" type="bool" value="true"/>
    </property>
    <property name="plugin-8" type="string" value="pulseaudio">
      <property name="enable-keyboard-shortcuts" type="bool" value="true"/>
      <property name="show-notifications" type="bool" value="true"/>
    </property>
    <property name="plugin-11" type="string" value="separator">
      <property name="style" type="uint" value="0"/>
    </property>
    <property name="plugin-12" type="string" value="clock"/>
    <property name="plugin-13" type="string" value="separator">
      <property name="style" type="uint" value="0"/>
    </property>
    <property name="plugin-14" type="string" value="actions"/>
    <!-- Bottom dock plugins -->
    <property name="plugin-15" type="string" value="showdesktop"/>
    <property name="plugin-16" type="string" value="separator"/>
    <property name="plugin-17" type="string" value="launcher">
      <property name="items" type="array">
        <value type="string" value="google-chrome.desktop"/>
      </property>
    </property>
    <property name="plugin-18" type="string" value="launcher">
      <property name="items" type="array">
        <value type="string" value="antigravity.desktop"/>
      </property>
    </property>
    <property name="plugin-19" type="string" value="launcher">
      <property name="items" type="array">
        <value type="string" value="code.desktop"/>
      </property>
    </property>
    <property name="plugin-20" type="string" value="launcher">
      <property name="items" type="array">
        <value type="string" value="xfce4-terminal.desktop"/>
      </property>
    </property>
    <property name="plugin-21" type="string" value="launcher">
      <property name="items" type="array">
        <value type="string" value="thunar.desktop"/>
      </property>
    </property>
    <property name="plugin-22" type="string" value="separator"/>
    <property name="plugin-23" type="string" value="directorymenu">
      <property name="base-directory" type="string" value="/home/user"/>
    </property>
  </property>
</channel>
PANEL_EOF

    # Fix ownership
    chown -R "${WS_USER}:${WS_USER}" "${XFCE_CONFIG}"

    # Restart XFCE panel to pick up changes
    runuser -u "${WS_USER}" -- bash -c "
        export DISPLAY=:${DISPLAY_NUM}
        xfce4-panel --restart 2>/dev/null
    " &

    # Mark as configured so we don't overwrite user customisations on next boot
    touch "${PANEL_MARKER}"
    chown "${WS_USER}:${WS_USER}" "${PANEL_MARKER}"

    echo "[080-start-desktop] 🖥️  Panel configured: Chrome | Antigravity | VS Code | Terminal | Files"
else
    echo "[080-start-desktop] Panel already configured (skipping first-boot setup)"

    # Still set wallpaper every boot (it doesn't persist via xfconf on container restart)
    if [ -f /usr/share/backgrounds/antigravity_background.jpg ]; then
        sleep 3
        runuser -u "${WS_USER}" -- bash -c "
            export DISPLAY=:${DISPLAY_NUM}
            xfconf-query -c xfce4-desktop -p /backdrop/screen0/monitorVNC-0/workspace0/last-image \
                -s /usr/share/backgrounds/antigravity_background.jpg --create -t string 2>/dev/null
            xfconf-query -c xfce4-desktop -p /backdrop/screen0/monitorVNC-0/workspace0/image-style \
                -s 5 --create -t int 2>/dev/null
        " && echo "[080-start-desktop] 🖼️  Wallpaper set" || true
    fi
fi
