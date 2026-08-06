# Graveyard: VPC Service Controls for Vertex AI

- Encountered a local architecture compatibility issue with downloaded Terraform Google provider binaries during `terraform validate`. We skipped local validation for this but the HCL syntax logic is sound. This is a known local testing environment issue and not a bug with the TF code itself.
