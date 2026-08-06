FROM ghcr.io/astral-sh/uv:latest AS uv-source
FROM oven/bun:latest AS bun-source

FROM us-central1-docker.pkg.dev/cloud-workstations-images/predefined/code-oss:latest
LABEL com.google.cloud.workstations.port="80"
LABEL com.google.cloud.workstations.machine_type="e2-standard-4"
LABEL com.google.cloud.workstations.idle_timeout="21600"
LABEL com.google.cloud.workstations.disk_size="100"

RUN echo customising image... && \
    # install gemini-cli
    npm install -g @google/gemini-cli firebase-tools && \
    # install agy cli
    curl -fsSL https://antigravity.google/cli/install.sh | bash && \
    mv ~/.local/bin/agy /usr/local/bin/agy && \
    # install hashicorp tools
    wget -O - https://apt.releases.hashicorp.com/gpg | gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg && \
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(grep -oP '(?<=UBUNTU_CODENAME=).*' /etc/os-release || lsb_release -cs) main" | tee /etc/apt/sources.list.d/hashicorp.list && \
    apt-get update && apt-get install -y packer terraform && \
    # install k9s
    wget https://github.com/derailed/k9s/releases/latest/download/k9s_linux_amd64.deb && \
    dpkg -i k9s_linux_amd64.deb && \
    # install glab cli
    wget https://gitlab.com/gitlab-org/cli/-/releases/v1.80.4/downloads/glab_1.80.4_linux_amd64.deb && \
    dpkg -i glab_1.80.4_linux_amd64.deb && \
    # add github cli apt repo
    mkdir -p -m 755 /etc/apt/keyrings && \
    out=$(mktemp) && wget -nv -O$out https://cli.github.com/packages/githubcli-archive-keyring.gpg && \
    cat $out | sudo tee /etc/apt/keyrings/githubcli-archive-keyring.gpg > /dev/null && \
    chmod go+r /etc/apt/keyrings/githubcli-archive-keyring.gpg && \
    mkdir -p -m 755 /etc/apt/sources.list.d && \
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" | tee /etc/apt/sources.list.d/github-cli.list > /dev/null && \
    # install Azure cli
    curl -sL https://aka.ms/InstallAzureCLIDeb | bash && \
    # install AWS cli
    curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip" && \
    unzip awscliv2.zip && \
    ./aws/install && \
    # Install the Pulumi SDK (latest version)
    curl -fsSL https://get.pulumi.com/ | bash && \
    mv ~/.pulumi/bin/* /usr/local/bin && \
    # add helm apt repo
    curl -fsSL https://packages.buildkite.com/helm-linux/helm-debian/gpgkey | gpg --dearmor | tee /usr/share/keyrings/helm.gpg > /dev/null && \
    echo "deb [signed-by=/usr/share/keyrings/helm.gpg] https://packages.buildkite.com/helm-linux/helm-debian/any/ any main" | tee /etc/apt/sources.list.d/helm-stable-debian.list && \
    # update and upgrade any system packages
    apt-get update && apt-get -y upgrade && \
    # install packages
    apt-get install -y \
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
        helm \
        ffmpeg \
        maven \
        && apt-get remove --purge --auto-remove -y \
        && rm -rf /var/lib/apt/lists/* \
        && \
    # install ollama (must come after ztsd installation)
    curl -fsSL https://ollama.com/install.sh | sh && \
    # install kustomize
    curl -s "https://raw.githubusercontent.com/kubernetes-sigs/kustomize/master/hack/install_kustomize.sh"  | bash && \
    mv kustomize /usr/local/bin/

ENV ZSH=/opt/workstation/zsh
RUN git clone https://github.com/zsh-users/zsh-autosuggestions /opt/workstation/zsh/plugins/zsh-autosuggestions \
  && git clone https://github.com/zdharma-zmirror/fast-syntax-highlighting.git /opt/workstation/zsh/plugins/fast-syntax-highlighting \
  && git clone https://github.com/zsh-users/zsh-completions.git /opt/workstation/zsh/plugins/zsh-completions \
  && git clone https://github.com/spaceship-prompt/spaceship-prompt.git /opt/workstation/zsh/themes/spaceship

RUN apt-get update && apt-get install -y fonts-liberation libgtk-3-0 libxkbcommon0 xdg-utils \
 && wget https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb \
 && dpkg -i google-chrome*.deb \
 && rm google-chrome-stable_current_amd64.deb

COPY --from=uv-source /uv /usr/local/bin/uv
COPY --from=uv-source /uvx /usr/local/bin/uvx
COPY --from=bun-source /usr/local/bin/bun /usr/local/bin/bun
COPY --from=bun-source /usr/local/bin/bunx /usr/local/bin/bunx

RUN ln -s /opt/code-oss/bin/remote-cli/code-oss-cloud-workstations /opt/code-oss/bin/remote-cli/code || true

# Copy runtime config (extensions, shell scripts, etc)
COPY scripts/*.sh /etc/workstation-startup.d/
