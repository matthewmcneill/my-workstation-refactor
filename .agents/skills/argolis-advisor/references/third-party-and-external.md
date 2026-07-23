# Argolis Third-Party, External Tools, and Source Control

This document dictates how Argolis integrates with third-party environments (AWS/Azure), mitigates software supply chain risks, and handles source code repositories.

## 1. Third-Party Clouds (AWS/Azure)
Argolis supports extending demos into AWS and Azure environments.
*   **Approval Workflow:** Usage of AWS/Azure is not granted by default. Users must submit an explicit request outlining their business justification and a detailed cost estimation for the architecture they plan to deploy.
*   **Documentation:** Specific user guides for AWS/Azure configuration within Argolis are restricted and must be accessed via specific internal Google Docs.

## 2. Source Code Repositories: Cloud GTM GitHub Migration
In October 2026, **CE GitLab is deprecated**. All users must migrate to the new inner-sourcing model on **Cloud GTM GitHub**.

**Migration and Setup Workflow:**
1.  **Public GitHub Account:** Users must connect a public GitHub account to their Google account.
2.  **Sphinx Access:** Users must request access to the Cloud GTM GitHub organization via a Sphinx form (`go/gtm-github-access`).
3.  **MDB Group:** Wait for the MDB group (`mdb/github-acl-org-members-cloud-gtm`) to update, then accept the email invitation.
4.  **Read-Only Default:** All repositories in Cloud GTM GitHub are read-only by default to support inner-sourcing across the organization.

**Personal Access Token (PAT) Policy:**
*   Migration of code into GitHub does *not* require a PAT.
*   If a PAT is required (e.g., for CI/CD pipelines or migrating issues), you are strictly prohibited from generating permanent or long-lived tokens.
*   You must generate a **short-lived, fine-grained PAT with a maximum 30-day lifespan**.

**Banned Practices:**
*   Do NOT use personal GitHub repositories for Argolis work to prevent service account key leaks.
*   Do NOT create new projects in CE GitLab.

## 3. Software Supply Chain Risks
*   **Unvetted Open Source:** Open source software is not synonymous with secure software. Only use official or highly reputable repositories.
*   **Vulnerability Accumulation:** If you do not plan on applying security patches and performing maintenance upgrades, do not deploy open source software. Delete the VM or project when the demo is done.
