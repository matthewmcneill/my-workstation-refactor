# State: VPC Service Controls for Vertex AI

The work order is complete.
The `admin-install.sh` script asks the user if they want to enable VPC-SC and accepts the `organization_id` and `project_number`.
The `user-foundation-install.sh` script automatically reads the outputs from the admin-bootstrap and sets the appropriate variables for the user-foundation TF module.
