# Argolis Security and Compliance Rules

This file outlines the foundational security and compliance constraints that must be adhered to in all Argolis environments. These rules take precedence over ease-of-use or temporary demo requirements.

## 1. Immutable Organization Policy Constraints
Argolis organizations have default, immutable organization policies designed to prevent security compromises. Modifying these policies permanently is a violation of Argolis rules. If a temporary modification is necessary for a demo, it must be done at the **project level** and reverted immediately.

**Common Constraints and Scenarios:**
*   `compute.vmExternalIpAccess`: Blocks creating VM instances open to the internet. Do NOT disable this. Use IAP or Cloud Armor instead.
*   `iam.managed.preventPrivilegedBasicRolesForDefaultServiceAccounts`: Prevents the creation of the default Compute Engine service account with Editor permissions. (This is why `gcloud` might fail on a fresh VM if no SA is specified).
*   `iam.disableServiceAccountKeyCreation`: Prevents exporting Service Account keys. Use workload identity federation or impersonation instead.
*   `compute.skipDefaultNetworkCreation`: Prevents the creation of the 'default' VPC network.
*   **GKE Custom Clusters:** If spinning up a GKE cluster with a custom image that does not support shielded nodes, the following policies must be overridden at the project level:
    *   `compute.requireShieldedVm`
    *   `compute.vmCanIpForward`
    *   `compute.requireOsLogin`
    *   `compute.trustedImageProjects`

## 2. "Demo Safely" Anti-Patterns
You must actively prevent users from implementing these dangerous configurations:
*   **NO `0.0.0.0/0` Ingress:** Never configure firewall rules to allow access from any IP address to services like SSH (22), RDP (3389), or databases (5432). Use Identity-Aware Proxy (IAP) instead.
*   **NO VPC "Auto Mode":** Always use "Custom Mode" VPC networks. Auto mode violates the `compute.skipDefaultNetworkCreation` policy.
*   **NO Unvetted Third-Party Images:** Only use official images from reputable vendors. Marketplace images are not guaranteed to be secure (e.g., avoid default Kali Linux images). Change all default passwords.
*   **NO Long-Running Resources:** Do not leave resources (especially VMs) running 24/7 if they are exposed. Shut them down or pause them during nights and weekends.

## 3. Safe2POC Security Tooling Testing Rules
To safely test GCP security tooling (like SCC VM Threat Detection), you must follow specific constraints and register the demo beforehand at `go/safe2poc-demo-activity`.
*   **Coinminers:** To test VM Threat Detection, you MUST use the approved **inactivated miner** (found in GCP's official GitHub repo). Never deploy live malware.
*   **Web Scanners:** When testing Cloud Web Security Scanner with vulnerable apps (like DVWA), the VM must be strictly isolated via firewall rules allowing only the tester's IP.
*   **Leaked Credentials:** When testing SCC Anomaly Detection for leaked keys, the service account whose credentials are leaked MUST NOT have any IAM permissions granted.

## 4. Public Service Exposure (Cloud Run/Kiosk)
If a service like Cloud Run needs to be temporarily exposed to the public for a demo kiosk at an event:
*   **Action:** Modify `iam.allowedPolicyMemberDomains` at the **project level** to "Allow All".
*   **Action:** Create a service IAM binding granting access to `allUsers`.
*   **MANDATORY:** Immediately after the event, restore `iam.allowedPolicyMemberDomains` to inherit from the parent.
