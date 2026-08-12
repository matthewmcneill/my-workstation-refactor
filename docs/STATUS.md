# Project Status — 2026-08-07

> Last updated after debugging session. Infrastructure to be nuked before
> week-long break. This document captures everything needed to resume.

## What Works ✅

### Infrastructure & IaC
- **Admin bootstrap** (`admin-install.sh`): Creates VPC, workstation cluster,
  service accounts, IAM roles, secrets, Cloud Build triggers
- **User foundation** (`user-foundation-install.sh`): Sets up networking,
  NAT, Artifact Registry
- **User workstation creation** (`user-create-workstation.sh`): Interactive
  workstation provisioning with image selection menu
- **Resilient teardown**: `user-foundation-uninstall.sh` with `gcloud` fallback
  for orphaned resources when Terraform state is lost
- **Cloud Shell compatibility**: `terraform-prereq.sh` handles shim detection
  and official Terraform install

### CI/CD
- **CE Workstation**: Trigger `ce-workstation-build` exists and works
- **Antigravity Workstation**: Trigger needs to be recreated (was not
  persisted — see open issues)
- **CI/CD-first flow**: `install.sh` scripts configure trigger + scheduler
  BEFORE first build

### Antigravity 2.0 / Gemini Code Assist IAM
- **APIs enabled**: `cloudaicompanion.googleapis.com`, `aiplatform.googleapis.com`, `discoveryengine.googleapis.com`, `storage.googleapis.com`, `iam.googleapis.com`
- **IAM roles granted** (via Terraform):
  - `roles/cloudaicompanion.user`
  - `roles/cloudaicompanion.codeToolsUser`
  - `roles/aiplatform.user` (granted to workstation SA `my-workstation-sa`)
  - `roles/discoveryengine.admin`
  - `roles/mcp.toolUser`
- **Gemini Enterprise licences provisioned** (20 unlimited). APIs and IAM roles added via Terraform. Manual console steps still required: create Gemini Enterprise App, assign licences. See activation checklist below.

### Antigravity Workstation Image
- **Desktop**: XFCE4 via KasmVNC on port 80
- **Apps installed**: Chrome, VS Code (Code OSS), Antigravity, Terminal,
  File Manager (Thunar)
- **Wallpaper**: Custom antigravity background
- **Panel config**: First-boot XFCE panel customisation baked into startup
  script (Chrome | Antigravity | VS Code | Terminal | Files)
- **Fixed VNC password**: `user` / `workstation` (committed, not yet built
  into an image)

---

## Known Issues 🐛

### 1. Console Launcher "Port 80 Not Responding" — RESOLVED ✅

**Symptom**: Cloud Workstations console launcher shows "Port 80 is not
responding yet. We'll keep trying…" but "Connect anyway" works, and the
direct URL `https://antigravity-desktop.cluster-…cloudworkstations.dev`
works immediately.

**Root cause chain** (3 linked issues discovered 2026-08-11/12):

#### 1a. `-sslOnly 0` Is a Boolean Flag (Port 980 Instead of 80)

KasmVNC v1.4.0's `kasmvncserver` Perl wrapper treats `-sslOnly` as a
boolean flag that takes NO argument. Passing `-sslOnly 0`:
- Enables SSL (the flag is present → true)
- Orphans `0` as a positional argument
- Causes the Perl wrapper to calculate port 980 (900 + display×80)
  instead of using `-websocketPort 80`

**Fix**: Remove `-sslOnly 0` from kasmvncserver flags. SSL is disabled
via `kasmvnc.yaml` (`require_ssl: false`) instead.

#### 1b. Missing VNC User → Interactive Prompt Hang

KasmVNC v1.4.0's Perl wrapper requires a VNC user record to exist (via
`kasmvncpasswd`), even when `-disableBasicAuth` is used. Without it,
the wrapper blocks on an interactive "Create user?" prompt, preventing
startup entirely.

**Fix**: Pre-create VNC user via `kasmvncpasswd` before launch. The
password is irrelevant since `-disableBasicAuth` bypasses the login.

#### 1c. HEAD Returns 404 → Console Health Check Fails (THE KEY ISSUE)

The Cloud Workstations console launcher probes port 80 with a HEAD
request to determine readiness. KasmVNC's built-in C++ web server does
NOT implement HEAD method handlers — it returns 404 on `HEAD /` while
`GET /` returns 200. The console interprets 404 as "port not responding."

**Why it worked before**: When BasicAuth was enabled (no
`-disableBasicAuth`), KasmVNC's auth layer intercepted ALL requests
(including HEAD) and returned `401 Unauthorized`. The console treated
401 as "server is alive" → readiness passed. Disabling BasicAuth
(commit d9c49af) removed this auth layer, exposing the HEAD/404 bug.

| Request | BasicAuth ON (old) | BasicAuth OFF (current) |
|---------|--------------------|------------------------|
| GET /   | 401                | 200                    |
| HEAD /  | **401** ✅ (alive)  | **404** ❌ (not found)  |

**Fix**: Nginx reverse proxy on port 80, KasmVNC on port 8080. Nginx
handles HEAD→GET conversion, WebSocket upgrades, and health checks.
This is the standard KasmVNC deployment pattern per their docs.

**Files involved**:
- `custom-images/antigravity-workstation/image/scripts/080-start-desktop.sh`
- `custom-images/antigravity-workstation/image/Dockerfile` (add nginx)
- `custom-images/antigravity-workstation/image/nginx/kasmvnc.conf` (new)

#### 1d. `.config/Antigravity` Owned by Root → EACCES

The Antigravity Electron app needs writable `~/.config/Antigravity` and
`~/.antigravity/extensions`. The startup script created `.config` as
root before switching to the user, causing permission denied errors.

**Fix**: `mkdir -p` + `chown` in startup script (committed in 720fb7a).

### 2. Antigravity Workstation CI/CD Trigger Missing

The Cloud Build trigger `antigravity-workstation-build` was not found when
attempting to trigger a build. Only `ce-workstation-build` exists:

```
$ gcloud builds triggers list --region=europe-west2
NAME                  ID
ce-workstation-build  6627e6c2-a591-421f-8ac9-53f2c044c177
```

**Fix**: Re-run `custom-images/antigravity-workstation/install.sh` from
Cloud Shell to recreate the trigger.

### 3. Gemini Enterprise Activation — Console Steps Required

20 Gemini Enterprise "unlimited" licences have been provisioned against
project number 323820356246. Terraform now enables all required APIs
and IAM roles. The following **manual console steps** are still required:

1. Verify licences at: `https://console.cloud.google.com/gemini-enterprise/user-license?project=YOUR_PROJECT_ID`
   (check under "Global" region)
2. Create a Gemini Enterprise App:
   - Go to `https://console.cloud.google.com/gemini-enterprise/`
   - Click "Create app" → enter app name, org name, location (global)
3. Configure auto-assignment of licences
4. Test AG 2.0 auth: launch Antigravity → "Use Google Cloud project instead" → Argolis creds → Project ID + global
5. Test agy CLI: `gcloud auth login --update-adc && agy`

Note: A "free trial completed" banner may appear — this is from a previous
trial and does not impact the 20 unlimited licences.

### 4. Panel Customisations — Untested on New Image

First-boot XFCE panel config (Chrome | AGY | VS Code | Terminal | Files)
is committed but has never been deployed in a built image. The startup
script uses a `.panel-configured` marker file to apply only on first boot.

### 5. `.DS_Store` Files in Repo

macOS `.DS_Store` files were accidentally committed:
- `custom-images/.DS_Store`
- `custom-images/antigravity-workstation/.DS_Store`

Should be added to `.gitignore` and removed from tracking.

### 6. Deprecated `gemini-cli` Removed from CE Base Image

The `@google/gemini-cli` npm package (deprecated June 2026, replaced by `agy`)
has been removed from the `ce-workstation` Dockerfile. The `firebase-tools`
package remains. This change requires a CE image rebuild to take effect in
running workstations.

---

## File Changes This Session

### Modified
| File | Change |
|------|--------|
| `custom-images/antigravity-workstation/image/scripts/080-start-desktop.sh` | Fixed VNC password, panel config, credential banner |
| `custom-images/antigravity-workstation/install.sh` | CI/CD-first flow |
| `custom-images/ce-workstation/install.sh` | CI/CD-first flow |
| `scripts/user-create-workstation.sh` | Show VNC credentials at creation |
| `terraform/admin-bootstrap/iam.tf` | Added cloudaicompanion roles |
| `terraform/admin-bootstrap/services.tf` | Removed invalid gemini API |

### Created
| File | Purpose |
|------|---------|
| `scripts/gcloud-foundation-cleanup.sh` | Fallback cleanup when TF state missing |

---

## Resume Checklist

When returning from break:

1. **Re-deploy infrastructure**
   ```bash
   # Admin (Cloud Shell)
   ./scripts/admin-install.sh

   # User (Cloud Shell)
   ./scripts/user-foundation-install.sh
   ```

2. **Build antigravity image** (with VNC fixes)
   ```bash
   cd custom-images/antigravity-workstation && ./install.sh
   ```

3. **Test VNC login** — verify `user`/`workstation` works through proxy.
   If 401 persists, add `-BlacklistThreshold 0` to kasmvncserver flags.

4. **Test Antigravity 2.0 auth** — verify "project not supported" is resolved

5. **Create workstation and verify panel** — check Chrome/AGY/VS Code/Terminal/Files dock

6. **PR**: Package remaining changes for upstream `cloud-gtm/my-workstation`

---

## Git State

- **Branch**: `main`
- **Remote**: `https://github.com/matthewmcneill/my-workstation-refactor.git`
- **Upstream PRs**: PR #12, PR #13 open on `cloud-gtm/my-workstation`
- **Latest commit**: `b2ec3a8` — revert DisableBasicAuth
