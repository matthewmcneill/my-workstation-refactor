# Argolis Identity and Access Policies

This file outlines the rules governing user identities, collaboration limits, and IAM role assignments within Argolis.

## 1. Collaboration Rules and Limits
Collaboration in Argolis is designed for temporary engagement, not for establishing permanent multi-user tools or shared environments.

*   **Allowed Identities:** Collaborators MUST use a single collaboration identity in the format `@gcp.altostrat.com` (for FTEs/TVCs) or `@googlecloud.corp-partner.google.com` (for external partners subcontracted to Google).
*   **Deprecation of Local Identities:** The legacy approach of creating local identities (e.g., `collaborator@username.altostrat.com`) is strictly deprecated to prevent identity proliferation.
*   **User Limits:** There is a strict limit of **10 active collaborators** per Argolis environment. The only exception is for temporary internal training sessions, which may scale up to 50 read-only viewers, but must be revoked immediately after.
*   **Least Privilege:** Never grant excessive roles.
    *   Do **NOT** grant `roles/owner`, `roles/resourcemanager.organizationAdmin`, or Workspace Super Admin to collaborators.
    *   If a collaborator needs to manage IAM independently, grant `roles/resourcemanager.projectIamAdmin` instead of `roles/owner`.
    *   If a collaborator is stuck with a "Pending acceptance" invitation when granted Owner, it is because `@gcp.altostrat.com` accounts cannot receive the email invite. Do not use the Owner role.

## 2. Automated 3rd Party Identity Removal
Argolis environments are strictly prohibited from adding identities outside the approved domains.

*   **Banned Domains:** You may not add `@gmail.com`, external partner emails, or even other `@google.com` users directly to Argolis projects.
*   **Enforcement:** Any user from an unapproved domain granted an IAM role will be automatically removed by the Automated 3rd Party Identity Removal system.
*   **TVC Access Now Prerequisite:** TVCs (Temporary, Vendor, Contractor) must first be granted access via an "Access Now" request. The vendor manager must search for "Argolis Cloud Environment" and select the underlying resources `cloud-environments.googleplex.com` and `*-dot-cloud-environments.googleplex.com`.

## 3. Protecting the admin@ Account
The `admin@<username>.altostrat.com` account is the sole primary Super Admin for an SMO.

*   Argolis Support cannot directly "fix" lockouts of this account.
*   If locked out due to "Your sign-in settings don't meet your organization’s 2-Step Verification policy", the user must use the Google Account Recovery form and explicitly select *"I want to extend the 2-step verification (2SV) enforcement date for my organization."* They must ignore the suggestion to try automated recovery.

## 4. Workforce Identity Federation
Workforce Identity Federation is available for connecting external identity providers (like Azure AD or Okta) to Argolis for testing and demo purposes, provided they adhere to the temporary, non-production nature of the environment. Exporting Service Account keys is still prohibited; always use workload identity federation instead.
