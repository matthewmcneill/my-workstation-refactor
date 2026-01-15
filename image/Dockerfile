FROM us-central1-docker.pkg.dev/cloud-workstations-images/predefined/code-oss:latest

RUN echo customising image... && \
    # install gemini-cli
    npm install -g @google/gemini-cli firebase-tools && \
    # install hashicorp tools
    wget -O - https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg && \
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(grep -oP '(?<=UBUNTU_CODENAME=).*' /etc/os-release || lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/hashicorp.list && \
    sudo apt update && sudo apt install packer terraform && \
    # install ollama
    curl -fsSL https://ollama.com/install.sh | sh && \
    # install k9s
    wget https://github.com/derailed/k9s/releases/latest/download/k9s_linux_amd64.deb && \
    sudo dpkg -i k9s_linux_amd64.deb && \
    # install glab cli
    wget https://gitlab.com/gitlab-org/cli/-/releases/v1.80.4/downloads/glab_1.80.4_linux_amd64.deb && \
    sudo dpkg -i glab_1.80.4_linux_amd64.deb && \
    # install Azure cli
    curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash && \
    # install AWS cli
    curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip" && \
    unzip awscliv2.zip && \
    sudo ./aws/install && \
    # Install the Pulumi SDK, including the cli and language runtimes.
    curl -fsSL https://get.pulumi.com/ | bash -s -- --version $PULUMI_VERSION && \
    mv ~/.pulumi/bin/* /usr/bin && \
    # update and upgrade any system packages
    sudo apt update && sudo apt -y upgrade && \
    # install packages
    sudo apt install -y \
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
        zsh \
        python-is-python3 \
        && apt-get remove --purge --auto-remove -y \
        && rm -rf /var/lib/apt/lists/* \
        && \
    # install uv (--break-system-packages required as there is no debian package for uv yet)
    pip install --break-system-packages uv

# Install extensions
RUN wget -O terraform.vsix $(curl -q https://open-vsx.org/api/hashicorp/terraform/linux-x64 | jq -r '.files.download') \
    && unzip terraform.vsix "extension/*" \
    && mv extension /opt/code-oss/extensions/terraform

RUN wget -O vscode-icons.vsix $(curl -q https://open-vsx.org/api/vscode-icons-team/vscode-icons | jq -r '.files.download') \
    && unzip vscode-icons.vsix "extension/*" \
    && mv extension /opt/code-oss/extensions/vscode-icons

RUN wget -O vscode-yaml.vsix $(curl -q https://open-vsx.org/api/redhat/vscode-yaml | jq -r '.files.download') \
    && unzip vscode-yaml.vsix "extension/*" \
    && mv extension /opt/code-oss/extensions/vscode-yaml

RUN wget -O prettier-vscode.vsix $(curl -q https://open-vsx.org/api/esbenp/prettier-vscode | jq -r '.files.download') \
    && unzip prettier-vscode.vsix "extension/*" \
    && mv extension /opt/code-oss/extensions/prettier-vscode

RUN wget -O python.vsix $(curl -q https://open-vsx.org/api/ms-python/python | jq -r '.files.download') \
    && unzip python.vsix "extension/*" \
    && mv extension /opt/code-oss/extensions/python

RUN wget -O gemini-cli-vscode-ide-companion.vsix $(curl -q https://open-vsx.org/api/Google/gemini-cli-vscode-ide-companion | jq -r '.files.download') \
    && unzip gemini-cli-vscode-ide-companion.vsix "extension/*" \
    && mv extension /opt/code-oss/extensions/gemini-cli-vscode-ide-companion
    
RUN wget -O golang.vsix $(curl -q https://open-vsx.org/api/golang/Go | jq -r '.files.download') \
    && unzip golang.vsix "extension/*" \
    && mv extension /opt/code-oss/extensions/golang

RUN wget -O gitlab-workflow.vsix $(curl -q https://open-vsx.org/api/GitLab/gitlab-workflow | jq -r '.files.download') \
    && unzip gitlab-workflow.vsix "extension/*" \
    && mv extension /opt/code-oss/extensions/gitlab-workflow

RUN wget -O theme-dracula.vsix $(curl -q https://open-vsx.org/api/dracula-theme/theme-dracula | jq -r '.files.download') \
    && unzip theme-dracula.vsix "extension/*" \
    && mv extension /opt/code-oss/extensions/theme-dracula