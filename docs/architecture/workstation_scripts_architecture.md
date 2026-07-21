# Antigravity Workstation Architecture

To align with the principle of least privilege, strict separation of concerns, and Argolis Cloud Environments policies, the installation and lifecycle of the workstation environments are split into three distinct scopes and a separate image pipeline.

## Core Principles: Division of Responsibility
1. **Admin Scope (Bootstrap):** The absolute minimum surface area. The Admin only provides the necessary IAM permissions and core APIs so the User can self-serve the rest of the infrastructure without ever needing to ask the Admin for more permissions. The Admin does **not** provision network or compute resources.
2. **User Scope (Foundation):** The User provisions all shared infrastructure within their project boundary (VPC, Cluster, Artifact Registry) once.
3. **User Scope (Workstations):** The User deploys lightweight Workstation instances into their foundational cluster as many times as needed, selecting from available images.
4. **Image Authoring Scope (CI/CD):** Completely disjoint. Image pipelines push artifacts into the User's registry, but they manage their own GitHub/Cloud Build lifecycle.

---

## 1. `admin-bootstrap` (The Minimum Bootstrap)
**Persona:** Project Administrator / Owner
**Scope:** Project-level IAM and minimal APIs.

This terraform module executes the absolute minimum surface area required to bootstrap the environment and hand control to the tenant user without violating Argolis policies (e.g., avoiding `roles/owner`).

**Explicit IAM Roles Granted to Tenant User:**
To allow the tenant to provision their Foundation and Workstations autonomously, the following specific roles are granted:
- `roles/compute.networkAdmin` (for VPC, Subnets, Router, NAT)
- `roles/workstations.admin` (for Workstation Cluster and Configs)
- `roles/artifactregistry.admin` (for the custom image registry)
- `roles/cloudbuild.connectionAdmin` & `roles/cloudbuild.builds.editor` (for CI/CD triggers and connections)
- `roles/cloudscheduler.admin` (for scheduled builds)
- `roles/secretmanager.admin` (for GitHub PAT access)
- `roles/iam.serviceAccountAdmin` & `roles/iam.serviceAccountUser` (for creating and attaching the builder and workstation service accounts)

## 2. `user-foundation` (The Infrastructure Foundation)
**Persona:** Tenant User
**Scope:** Network, Registry, and Workstation Cluster.

This module establishes the foundational infrastructure required to host workstations within the user's project. The user runs this module **once**.
- Sets up the VPC, Subnets, Cloud Router, and Cloud NAT.
- Provisions the Google Cloud Workstations Cluster.
- Provisions the central Artifact Registry to hold compiled custom images.
- Sets up Cloud Build triggers and Scheduler for the CI/CD pipeline.

## 3. `user-workspace` (The Workstation Provisioner)
**Persona:** Tenant User
**Scope:** Individual Workstation Configurations and Instances.

This module is used to deploy individual workstations into the established cluster.
