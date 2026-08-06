# ADR: VPC Service Controls for Vertex AI

We added optional VPC Service Controls protecting `aiplatform.googleapis.com` behind a variable `enable_vpc_sc`.
The access policy is at the org-level provisioned in `admin-bootstrap` and the service perimeter is provisioned at the project-level in `user-foundation`.
Raw `google_*` resources were used, adhering to the repository's preference for raw resources over fabric modules.
Scripts were modified to automatically prompt for variables in admin-bootstrap and thread the variables to user-foundation's terraform.tfvars.
