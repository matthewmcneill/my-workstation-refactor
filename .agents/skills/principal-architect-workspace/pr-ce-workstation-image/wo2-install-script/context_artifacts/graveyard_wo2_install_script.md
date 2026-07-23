# Graveyard: WO2 Install Script Execution

## Failed Attempts / Pitfalls Avoided

1. **Hardcoding Project / Region Defaults**:
   - Initial naive implementations might hardcode `europe-west1` or default project names. Followed `admin-install.sh` and `user-create-workstation.sh` conventions to auto-detect active `gcloud` project/region configuration with fallbacks (`europe-west2`).

2. **Failing to Verify GitHub Secret Version**:
   - `gcloud builds connections create` requires `github-pat-secret` to have at least one active version stored. Added explicit prerequisite check step with user guidance if token is missing.

3. **Re-creating Existing Connections / Triggers**:
   - Without `describe` checks, running the install script multiple times would error on existing resources. Ensured step-by-step pre-flight check for connection, repository link, trigger, and scheduler job existence.
