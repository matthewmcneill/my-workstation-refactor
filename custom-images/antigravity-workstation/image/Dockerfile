FROM ghcr.io/astral-sh/uv:latest AS uv-source
FROM oven/bun:latest AS bun-source

FROM us-central1-docker.pkg.dev/cloud-workstations-images/predefined/base:latest

# ── Docker LABEL taxonomy for auto-discovery by user-create-workstation.sh ──
LABEL com.google.cloud.workstations.port="80"
LABEL com.google.cloud.workstations.machine_type="e2-standard-4"
LABEL com.google.cloud.workstations.idle_timeout="21600"
LABEL com.google.cloud.workstations.disk_size="100"

ENV DEBIAN_FRONTEND=noninteractive

# ── 1. Desktop environment: XFCE4 (lightweight) + nginx reverse proxy ──
# Nginx sits on port 80 (Cloud Workstations facing) and proxies to KasmVNC
# on its default port 6901. This fixes the console launcher HEAD/404 issue
# (see docs/STATUS.md Issue #1c).
RUN apt-get update && apt-get install -y --no-install-recommends \
        xfce4 \
        xfce4-terminal \
        xfce4-whiskermenu-plugin \
        dbus-x11 \
        x11-xserver-utils \
        xdg-utils \
        libnotify4 \
        at-spi2-core \
        nginx \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

# ── 2. KasmVNC (open-source VNC server with built-in web client) ──
RUN apt-get update && apt-get install -y --no-install-recommends \
        libnss3 \
        libxrandr2 \
        libxdamage1 \
        libxfixes3 \
        libxtst6 \
        libgbm1 \
        libdrm2 \
        libasound2t64 \
        libatk-bridge2.0-0 \
        libcups2 \
        libpango-1.0-0 \
        libpangocairo-1.0-0 \
        libgtk-3-0t64 \
    && wget -qO /tmp/kasmvnc.deb \
        "https://github.com/kasmtech/KasmVNC/releases/download/v1.4.0/kasmvncserver_noble_1.4.0_amd64.deb" \
    && (dpkg -i /tmp/kasmvnc.deb || apt-get install -f -y) \
    && rm -f /tmp/kasmvnc.deb \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

# ── 3. Node.js LTS (base-editor does NOT include Node.js, unlike code-oss) ──
RUN curl -fsSL https://deb.nodesource.com/setup_lts.x | bash - \
    && apt-get install -y nodejs \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

# ── 4. Terraform + Packer via HashiCorp apt repo ──
RUN wget -qO- https://apt.releases.hashicorp.com/gpg | gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg \
    && echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(grep -oP '(?<=UBUNTU_CODENAME=).*' /etc/os-release || lsb_release -cs) main" | tee /etc/apt/sources.list.d/hashicorp.list \
    && apt-get update && apt-get install -y packer terraform \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

# ── 5. CE tooling superset (all tools from CE workstation) ──
# NOTE: Gemini CLI removed — deprecated June 18 2026, replaced by AGY CLI
RUN npm install -g firebase-tools \
    && \
    # AGY CLI
    curl -fsSL https://antigravity.google/cli/install.sh | bash \
    && \
    # k9s
    wget -q https://github.com/derailed/k9s/releases/latest/download/k9s_linux_amd64.deb \
    && dpkg -i k9s_linux_amd64.deb && rm k9s_linux_amd64.deb \
    && \
    # glab CLI
    wget -q https://gitlab.com/gitlab-org/cli/-/releases/v1.80.4/downloads/glab_1.80.4_linux_amd64.deb \
    && dpkg -i glab_1.80.4_linux_amd64.deb && rm glab_1.80.4_linux_amd64.deb \
    && \
    # GitHub CLI apt repo
    mkdir -p -m 755 /etc/apt/keyrings \
    && out=$(mktemp) && wget -nv -O$out https://cli.github.com/packages/githubcli-archive-keyring.gpg \
    && cat $out | tee /etc/apt/keyrings/githubcli-archive-keyring.gpg > /dev/null \
    && chmod go+r /etc/apt/keyrings/githubcli-archive-keyring.gpg \
    && mkdir -p -m 755 /etc/apt/sources.list.d \
    && echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" | tee /etc/apt/sources.list.d/github-cli.list > /dev/null \
    && \
    # Azure CLI
    curl -sL https://aka.ms/InstallAzureCLIDeb | bash \
    && \
    # AWS CLI
    curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip" \
    && unzip -q awscliv2.zip && ./aws/install && rm -rf awscliv2.zip aws/ \
    && \
    # Pulumi
    curl -fsSL https://get.pulumi.com/ | bash \
    && mv ~/.pulumi/bin/* /usr/local/bin \
    && \
    # System packages + gh CLI
    apt-get update && apt-get -y upgrade && apt-get install -y --no-install-recommends \
        btop \
        curl \
        wget \
        gnupg2 \
        software-properties-common \
        unzip \
        gnupg \
        direnv \
        jq \
        yq \
        yamllint \
        keychain \
        tcpdump \
        stow \
        zstd \
        zsh \
        python-is-python3 \
        xz-utils \
        shellcheck \
        htop \
        moreutils \
        gettext-base \
        gh \
        dotnet-sdk-10.0 \
        xclip \
    && apt-get remove --purge --auto-remove -y \
    && rm -rf /var/lib/apt/lists/* \
    && \
    # Ollama (must come after zstd)
    curl -fsSL https://ollama.com/install.sh | sh \
    && \
    # Kustomize
    curl -s "https://raw.githubusercontent.com/kubernetes-sigs/kustomize/master/hack/install_kustomize.sh" | bash \
    && mv kustomize /usr/local/bin/

COPY --from=uv-source /uv /usr/local/bin/uv
COPY --from=uv-source /uvx /usr/local/bin/uvx
COPY --from=bun-source /usr/local/bin/bun /usr/local/bin/bun
COPY --from=bun-source /usr/local/bin/bunx /usr/local/bin/bunx

# ── 6. Antigravity 2.0 desktop app (Electron) ──
# Dynamically resolves the latest version from antigravity.google/download at
# build time. The apt repo (antigravity-auto-updater-dev) is stale at 1.x.
# Resolution logic ported from opensnap/antigravity-linux.
COPY scripts/resolve-antigravity-url.py /tmp/resolve-antigravity-url.py
RUN ANTIGRAVITY_URL=$(python3 /tmp/resolve-antigravity-url.py | awk '{print $2}') \
    && ANTIGRAVITY_VER=$(python3 /tmp/resolve-antigravity-url.py | awk '{print $1}') \
    && echo "Installing Antigravity ${ANTIGRAVITY_VER} from ${ANTIGRAVITY_URL}" \
    && curl -fsSL -o /tmp/antigravity.tar.gz "${ANTIGRAVITY_URL}" \
    && tar xzf /tmp/antigravity.tar.gz -C /tmp \
    && mv /tmp/Antigravity-x64 /usr/share/antigravity \
    && chmod +x /usr/share/antigravity/antigravity \
    && rm /tmp/antigravity.tar.gz /tmp/resolve-antigravity-url.py \
    # Extract 512x512 icon from app.asar (tarball has no standalone icon file)
    # Technique ported from opensnap/antigravity-linux
    && python3 -c "import json,struct;from pathlib import Path;a=Path('/usr/share/antigravity/resources/app.asar');f=a.open('rb');f.read(4);hs=struct.unpack('<I',f.read(4))[0];f.read(4);js=struct.unpack('<I',f.read(4))[0];h=json.loads(f.read(js));i=h['files']['icon.png'];f.seek(8+hs+int(i['offset']));Path('/usr/share/antigravity/icon.png').write_bytes(f.read(int(i['size'])));f.close()" \
    # Create .desktop file (tarball doesn't include one)
    && printf '[Desktop Entry]\nName=Antigravity\nExec=/usr/share/antigravity/antigravity --no-sandbox --disable-gpu %%U\nTerminal=false\nType=Application\nIcon=/usr/share/antigravity/icon.png\nStartupWMClass=Antigravity\nCategories=Development;\nMimeType=x-scheme-handler/antigravity;\n' \
        > /usr/share/applications/antigravity.desktop

# ── 7. Desktop GUI applications ──
RUN apt-get update \
    && \
    # VS Code (official .deb) — ready for the upcoming Antigravity VS Code extension
    wget -qO /tmp/vscode.deb "https://code.visualstudio.com/sha/download?build=stable&os=linux-deb-x64" \
    && dpkg -i /tmp/vscode.deb || apt-get install -f -y \
    && rm /tmp/vscode.deb \
    && \
    # Google Chrome
    wget -qO /tmp/chrome.deb "https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb" \
    && dpkg -i /tmp/chrome.deb || apt-get install -f -y \
    && rm /tmp/chrome.deb \
    && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

# ── 8. Container-safe patches for Electron/Chrome apps ──
# Chrome wrapper: inject --no-sandbox --disable-gpu into the wrapper script
# This is the ONLY reliable injection point — .desktop flags don't apply to
# programmatic launches (xdg-open, Antigravity OAuth flow, etc.)
RUN sed -i 's|exec -a "$0" "$HERE/chrome" "$@"|exec -a "$0" "$HERE/chrome" --no-sandbox --disable-gpu "$@"|' \
        /opt/google/chrome/google-chrome \
    # Chrome .desktop: add --no-sandbox to Exec lines (--disable-gpu via wrapper)
    && sed -i 's|Exec=/usr/bin/google-chrome-stable|Exec=/usr/bin/google-chrome-stable --no-sandbox|g' \
        /usr/share/applications/google-chrome.desktop \
    # Note: Antigravity .desktop already has --no-sandbox --disable-gpu (created in section 6)
    # Set Chrome as default browser
    && update-alternatives --set x-www-browser /usr/bin/google-chrome-stable 2>/dev/null || true \
    && update-alternatives --set gnome-www-browser /usr/bin/google-chrome-stable 2>/dev/null || true

# ── 9. Wallpaper + default browser MIME types ──
COPY assets/antigravity_background.jpg /usr/share/backgrounds/

# System-wide default MIME handlers (Chrome for http/https)
RUN mkdir -p /etc/xdg \
    && printf '[Default Applications]\n\
x-scheme-handler/http=google-chrome.desktop\n\
x-scheme-handler/https=google-chrome.desktop\n\
x-scheme-handler/about=google-chrome.desktop\n\
text/html=google-chrome.desktop\n' > /etc/xdg/mimeapps.list

# ── 10. Nginx config for KasmVNC reverse proxy ──
COPY nginx/kasmvnc.conf /etc/nginx/sites-available/kasmvnc
RUN rm -f /etc/nginx/sites-enabled/default \
    && ln -s /etc/nginx/sites-available/kasmvnc /etc/nginx/sites-enabled/kasmvnc

# ── 11. Startup scripts for workstation boot ──
COPY scripts/*.sh /etc/workstation-startup.d/
RUN chmod +x /etc/workstation-startup.d/*.sh
