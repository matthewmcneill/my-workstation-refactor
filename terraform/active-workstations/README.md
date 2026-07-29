# Active Workstations

This directory contains runtime-generated workstation configurations and states.

When a user provisions a new workstation using the `user-create-workstation.sh` script, a new subdirectory is created here with the workstation's name. This subdirectory houses the Terraform configuration and state backend for that specific workstation.

Do not commit the dynamically generated directories in this folder to source control. They are ignored by `.gitignore`.
