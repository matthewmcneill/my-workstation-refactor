# Argolis Support, Help, and Service Level Objectives (SLOs)

This document details the support structure, ticketing processes, and SLA expectations for users within the Argolis ecosystem.

## 1. Duckie AI
"Duckie" is the primary AI assistant grounded in Argolis documentation. Users should always consult Duckie before filing a support ticket.
When querying Duckie, users should structure their prompt to include:
1. Primary Goal (e.g., Deploy web server)
2. Environment Type (SMO, TMO, TempOrg, AWS, Azure)
3. GCP Products Involved
4. Steps Taken
5. Exact Error Messages
6. Identity Used (e.g., `admin@<username>.altostrat.com` vs `@gcp.altostrat.com`)

## 2. Support Tickets and Queues
If Duckie cannot resolve the issue, users must file specific support tickets based on their need:

*   **Access Inquiry:** `go/argolis-access-inquiry` (For users who do not yet have access).
*   **Account Recovery (Workspace):** If locked out of the `admin@` account, use the Google Apps recovery form. If it requires DNS changes, open a case at `go/argolis-support-account`.
*   **Account Recovery (GCP Identity):** If locked out of a `@gcp.altostrat.com` account, use the "Change Password" button in the `go/argolis` portal.
*   **Billing Support:** `go/argolis-support-billing` (E.g., to understand why a billing account is closed).
*   **Argolis Feedback:** `go/argolis-feedback` (For platform bugs, org policy issues, or AWS/Azure issues).
*   **General Consultation:** `go/argolis-support-consult`

**Important Note:** Users with lapsed policy acknowledgements cannot submit support tickets. They must re-acknowledge policies at `go/argolis` to restore support access.

## 3. Service Level Objectives (SLOs)
Support tickets are subject to the following SLOs (operating on a 16x5 basis, US work days only):

*   **P1:** 24-hour response / 48-hour resolution
*   **P2:** 48-hour response / 72-hour resolution
*   **P3:** 48-hour response / 144-hour resolution
*   **P4:** No response SLO / no resolution SLO

## 4. Community Forums
*   GCP: `go/argolis-discuss` and YAQS tag `argolis`
*   AWS: `go/argolis-aws-discuss` and YAQS tag `argolis-aws`
*   Azure: `go/argolis-azure-discuss` and YAQS tag `argolis-azure`
