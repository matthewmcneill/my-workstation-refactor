# Architecture Decision Record: Admin Bootstrap Isolation

## Context
The `admin-bootstrap` module originally contained all networking, IAM, and project service enablement. The principal architect determined that this module needed to be strictly an IAM and API bootstrap layer.

## Decision
- We removed `network.tf` and all associated outputs from `outputs.tf` (`workstation_cluster_id`, `vpc_id`, `subnet_id`).
- We retained `variables.tf` as the network variables (`region`) were still required for the `google` and `google-beta` providers.

## Consequences
- The `admin-bootstrap` module is now clean and focused solely on IAM and API activation.
- Any future modules relying on the networking components previously in `admin-bootstrap` must now source them from the new network module.
