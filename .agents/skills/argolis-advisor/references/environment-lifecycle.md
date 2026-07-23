# Argolis Environment Lifecycle and Vulnerability Handling

This file covers the provisioning, lifecycle, and incident response requirements for Argolis environments.

## 1. Environment Provisioning
*   **Self-Managed Organization (SMO):** A persistent environment (`<username>.altostrat.com`) provisioned for an eligible Googler. This is the primary environment.
*   **Temporary Organization (TempOrg):** A 14-day disposable environment (`gcp.altostrat.com`) used to reduce friction, as it has minimal org policies. It cannot be extended.
*   **Team-Managed Organization (TMO):** A numerical subdomain environment on `gcp.altostrat.com` managed by a team.

## 2. Handling Vulnerabilities (AutoVM)
Argolis uses an AutoVM scanner to detect security vulnerabilities (e.g., public databases, empty passwords). Failure to remediate vulnerabilities will result in automated project suspension.

**Suspension Timelines:**
*   **Severity 0 (S0):** Suspended within **8 hours**. No temporary exemptions allowed.
*   **Severity 1 (S1):** Suspended after **14 days**. A 7-day temporary exemption can be requested via `go/argolis`.
*   **Severity 2 (S2):** Suspended after **28 days**. A 14-day temporary exemption can be requested via `go/argolis`.

**Critical Demo Exemption:** If a critical customer demo is in jeopardy due to impending suspension, the bug can be marked "Fixed" as an emergency stopgap. The bug will automatically reopen and suspend the project within 24 hours. This shifts all liability to the user.

## 3. Handling Incidents and Postmortems
When a security incident occurs (e.g., compromised VM, leaked SA key):
1.  **Digital Forensics (DF):** Google's DF team mitigates the immediate fire (e.g., disabling the VM).
2.  **Argolis Support:** Disables billing (closing the SMO billing account or detaching the TMO project) to prevent further abuse.
3.  **Blameless Postmortem:** The user is required to write a postmortem in IRM. It must include Immediate Cleanup actions (deleting the compromised project) and long-term actions (e.g., using IAP).
4.  **Reinstatement:** Billing is reinstated for 7 days to allow cleanup. If the compromised project is not deleted within 7 days, billing is permanently disabled again.

## 4. Unattended Project Auto-Deletion
Do not create monolithic, long-lived projects. Argolis is not for production workloads. Create new projects for a single purpose and delete them when the demo is complete. Use Infrastructure-as-Code (IaC) to recreate them. Projects left running unnecessarily are the primary vector for attack.
