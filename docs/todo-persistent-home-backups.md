# TODO: Persistent Home Directory Backups via GCS

## Problem

Workstation clusters cost ~$72/mo idle. Users need to destroy clusters between sessions,
but `reclaim_policy = RETAIN` only preserves the PD while the cluster exists — destroying
the cluster orphans the disk and recreating a cluster won't reattach it.

Users lose their home directory (dotfiles, SSH keys, VS Code settings, local configs)
every time they tear down and rebuild.

## Solution: GCS Home Sync

Bake a lightweight backup/restore script into each custom image. On startup, restore
from GCS. Periodically while running, sync changes back. On shutdown, do a final sync.

**Cost:** Pennies/month (GCS storage only — a typical home dir is <1GB).

## Design

### Bucket Naming Convention

```
gs://${project_id}-ws-${workstation_name}-home
```

Sits alongside the existing state bucket pattern:
```
gs://${project_id}-ws-${workstation_name}-tfstate
```

### Sync Script: `/usr/local/bin/ws-home-sync.sh`

Added to the custom image. Supports three modes:

```bash
ws-home-sync.sh restore   # Pull from GCS → /home/user
ws-home-sync.sh backup    # Push /home/user → GCS
ws-home-sync.sh status    # Show last sync time + bucket size
```

Uses `gcloud storage rsync` with an exclude list:

```bash
EXCLUDES=(
  ".cache/"
  ".npm/"
  "node_modules/"
  ".terraform/"
  ".terraform.d/"
  "__pycache__/"
  "*.pyc"
  ".local/share/Trash/"
  ".vscode-server/extensions/"    # large, re-downloadable
  "go/pkg/"
)
```

### Lifecycle Integration

| Event | Action | Mechanism |
|-------|--------|-----------|
| Workstation starts | `ws-home-sync.sh restore` | Entrypoint / systemd unit (Type=oneshot, Before=code-server) |
| Every 15 minutes | `ws-home-sync.sh backup` | Cron job or systemd timer |
| Workstation stops | `ws-home-sync.sh backup` | systemd ExecStop or shutdown hook |

### Script Changes

#### `user-create-workstation.sh`
- Create home bucket `gs://${project_id}-ws-${workstation_name}-home` alongside the state bucket
- Pass bucket name as env var to the workstation container:
  ```hcl
  container {
    image = var.workstation_image
    env = {
      WS_HOME_BUCKET = "gs://${project_id}-ws-${workstation_name}-home"
    }
  }
  ```

#### `user-destroy-workstation.sh`
- `--delete-state` deletes the tfstate bucket (existing behaviour)
- Add `--delete-home` flag to explicitly delete the home bucket
- Default: **keep the home bucket** (it's cheap and precious)
- Show a message: "Home directory backup preserved at gs://..."

#### `nuke-all.sh`
- Forward `--delete-home` to child scripts
- Default: keep home buckets even on nuke

### Custom Image Changes

#### Dockerfile (all images)
```dockerfile
COPY scripts/ws-home-sync.sh /usr/local/bin/ws-home-sync.sh
COPY systemd/ws-home-sync-restore.service /etc/systemd/system/
COPY systemd/ws-home-sync-backup.timer /etc/systemd/system/
COPY systemd/ws-home-sync-backup.service /etc/systemd/system/
```

#### Systemd Units

**ws-home-sync-restore.service** (runs on boot, before IDE):
```ini
[Unit]
Description=Restore home directory from GCS
Before=code-oss-server.service

[Service]
Type=oneshot
ExecStart=/usr/local/bin/ws-home-sync.sh restore
Environment=WS_HOME_BUCKET=%E{WS_HOME_BUCKET}

[Install]
WantedBy=multi-user.target
```

**ws-home-sync-backup.timer** (periodic sync):
```ini
[Unit]
Description=Periodic home directory backup

[Timer]
OnBootSec=15min
OnUnitActiveSec=15min

[Install]
WantedBy=timers.target
```

### Terraform Changes

#### `terraform/workstation/variables.tf`
```hcl
variable "home_bucket" {
  description = "GCS bucket for home directory backup"
  type        = string
  default     = ""
}
```

#### `terraform/workstation/workstation.tf`
Add env var to container block:
```hcl
container {
  image = var.workstation_image
  env = merge(
    { WS_HOME_BUCKET = var.home_bucket },
    {}
  )
}
```

## Edge Cases

- **First-time setup:** No bucket exists yet → restore is a no-op, first backup creates initial snapshot
- **Multiple workstations:** Each has its own home bucket — no collisions
- **Concurrent edits:** Not supported (one workstation per home bucket). Could add locking later
- **Large repos:** Excluded from sync. Users should `git push` — that's the source of truth
- **SSH keys:** Synced. Consider encrypting the bucket with CMEK for sensitive data
- **Interrupted sync:** `gcloud storage rsync` is resumable and idempotent

## Not In Scope (Future)

- [ ] Encrypted backups (CMEK on the GCS bucket)
- [ ] Cross-project home directory portability
- [ ] Shared home directories across workstations (use Filestore if needed)
- [ ] Selective restore (only dotfiles, only configs, etc.)
- [ ] Web UI for browsing home backups

## Effort Estimate

- Sync script: ~1 hour
- Systemd units: ~30 min
- Script changes (create/destroy/nuke): ~1 hour
- Terraform env var: ~15 min
- Testing: ~2 hours
- **Total: ~5 hours**
