# ADR: IAM Role Grant Rationale & Security Assessment

* **Status:** Accepted
* **Date:** 2026-07-23
* **Context:** Argolis Cloud Environments Security & Least-Privilege Compliance

---

## Context & Problem Statement

Under Argolis Cloud Environments policies, developer environments must operate under strict Principle of Least Privilege. Traditional GCP workstation setups frequently require project-level administrative roles (`roles/owner` or `roles/editor`), which violate security governance.

To allow tenant developers to self-serve their workstation infrastructure, build pipelines, and custom container images without requiring ongoing intervention from project administrators, `admin-bootstrap` pre-paves 10 specific project-level IAM roles for the tenant user.

This Architectural Decision Record (ADR) documents the explicit rationale for each of the 10 IAM roles, evaluates the aggregate surface area, and addresses security boundary considerations.

---

## Granted IAM Roles Rationale

| # | IAM Role Name | Purpose & Functional Requirement | Principle of Least Privilege Review |
| --- | --- | --- | --- |
| 1 | `roles/workstations.admin` | Allows tenant to create, update, configure, and delete Cloud Workstation Clusters, Configs, and Instances. | Scoped specifically to Cloud Workstations API. Required for Phase 2 (Cluster) & Phase 3 (Workstations). |
| 2 | `roles/artifactregistry.admin` | Allows tenant to manage Artifact Registry repositories, Docker image tags, and cleanup policies. | Scoped to Artifact Registry API. Required for storing custom workstation container images. |
| 3 | `roles/compute.networkAdmin` | Allows tenant to create and manage VPC networks, subnets, Cloud Routers, and Cloud NAT gateways. | Scoped to Compute Engine networking. Avoids broad compute instance admin roles. |
| 4 | `roles/cloudbuild.connectionAdmin` | Allows tenant to establish and manage 2nd-gen Cloud Build GitHub repository connections. | Scoped to Cloud Build connections. Required for linking developer repositories. |
| 5 | `roles/cloudbuild.builds.editor` | Allows tenant to create, update, and run Cloud Build triggers and build executions. | Scoped to build execution. Does not allow modifying Cloud Build security settings. |
| 6 | `roles/cloudscheduler.admin` | Allows tenant to configure scheduled cron jobs for automated container builds. | Scoped to Cloud Scheduler jobs. |
| 7 | `roles/secretmanager.admin` | Allows tenant to manage Secret Manager secrets (specifically GitHub PAT tokens). | **Broad Grant (Justified below)**. Scoped to Secret Manager. |
| 8 | `roles/iam.serviceAccountAdmin` | Allows tenant to create, configure, and manage service accounts within the project. | **Broad Grant (Justified below)**. Scoped to IAM service account administration. |
| 9 | `roles/iam.serviceAccountUser` | Allows tenant to attach service accounts to Cloud Workstations and Cloud Build jobs. | Required to impersonate/attach service accounts to compute/build resources. |
| 10 | `roles/aiplatform.user` | Allows tenant to use Vertex AI / AI Platform APIs. Required for Antigravity 2.0 desktop app to authenticate with the project for Gemini-powered features. | Scoped to AI Platform API. Without this, AGY 2.0 returns "project not supported". |

---

## Justification for Broad IAM Grants

Two of the 10 roles represent broader project-level administrative capabilities. These were explicitly evaluated and approved based on the following security justifications:

### 1. `roles/secretmanager.admin`
* **Why it is necessary:** GitHub Fine-Grained Personal Access Tokens (PATs) in Argolis have a mandatory maximum 30-day expiration period. The tenant user must rotate their PAT monthly without administrative intervention.
* **Mitigation / Scoping:** Secret Manager access is restricted to the specific project boundary. Secrets stored within the project are controlled entirely by the tenant user.

### 2. `roles/iam.serviceAccountAdmin`
* **Why it is necessary:** Custom workstation image authoring and runtime execution require dedicated service accounts with tailored roles (e.g. `my-workstation-sa`, `my-workstation-cloudbuild-sa`). Granting service account administration allows the tenant user to manage service account keys and bindings required by their custom developer workloads.
* **Mitigation / Scoping:** Limited to service account lifecycle within the designated project; cannot grant org-level privileges or modify project IAM policy definitions outside service accounts.

---

## Argolis Governance & Compliance Constraints

1. **Domain Identity Validation:** `admin-install.sh` and `user-create-workstation.sh` enforce regex domain validation, restricting workstation user assignments strictly to authorized Argolis domains (`@gcp.altostrat.com` and `@googlecloud.corp-partner.google.com`).
2. **Fine-Grained PAT Enforcement:** Documentation and setup workflows explicitly mandate fine-grained GitHub PATs with repository-level read-only scoping and maximum 30-day expiration.
3. **No `roles/owner` or `roles/editor`:** By replacing monolithic owner grants with these 9 target roles, the tenant user operates autonomously while preventing unauthorized modifications to project billing, org policy, or root admin configurations.
