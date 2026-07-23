# Argolis Compliance Rule

This workspace is an **Argolis Cloud Environment**. All GCP deployments in this workspace are subject to Argolis policies.

## Mandatory Compliance Check

Before finalizing any **implementation plan** that involves deploying, modifying, or configuring GCP resources (including Terraform, gcloud commands, Cloud Run, GKE, BigQuery, IAM, VPCs, firewalls, or any other GCP service), you MUST:

1. Read the `argolis-advisor` skill (`/argolis-advisor`).
2. Follow the skill's "Implementation Plan Review" instructions to perform a compliance checklist.
3. Include an "Argolis Compliance Review" section in the implementation plan artifact, documenting the results of the checklist.

If any policy violations are identified, they must be flagged as **blockers** in the plan and resolved before the user is asked to approve.

This rule applies even if the user does not explicitly mention "Argolis" — this workspace IS an Argolis environment.
