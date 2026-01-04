FROM us-central1-docker.pkg.dev/cloud-workstations-images/predefined/code-oss:latest

RUN echo customising image... && \
    # install gemini-cli
    npm install -g @google/gemini-cli && \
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
    # update and upgrade any system packages
    sudo apt update && sudo apt -y upgrade && \
    # install btop
    sudo apt install btop