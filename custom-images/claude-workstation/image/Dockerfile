# Layered Cloud Workstation image extending ce-workstation with Claude Code
ARG BASE_IMAGE=us-central1-docker.pkg.dev/cloud-workstations-images/predefined/code-oss:latest
FROM ${BASE_IMAGE}

LABEL com.google.cloud.workstations.port="80"
LABEL com.google.cloud.workstations.machine_type="e2-standard-4"
LABEL com.google.cloud.workstations.idle_timeout="21600"
LABEL com.google.cloud.workstations.disk_size="100"
LABEL com.google.cloud.workstations.running_timeout="43200"

# Install Claude Code globally via npm
RUN npm install -g @anthropic-ai/claude-code

# Copy runtime startup scripts
COPY startup-scripts/ /etc/workstation-startup.d/
RUN chmod +x /etc/workstation-startup.d/*

# Remove Gemini Code Assist extension
RUN rm -rf /opt/code-oss/extensions/google.geminicodeassist
