"""Admin Bootstrap deployment execution screen (Step 4 of Phase 1)."""

import asyncio
from pathlib import Path
from typing import Any

from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Label, Static
from textual.worker import Worker

from installer.core.config import PhaseConfig
from installer.core.gcloud import (
    create_state_bucket,
    enable_apis,
    ensure_adc_or_token,
    gcloud,
)
from installer.core.terraform import terraform_stream
from installer.screens.admin.configure import AdminConfig
from installer.widgets.step_progress import StepProgress
from installer.widgets.terraform_log import TerraformLog


class AdminDeploy(Screen):
    """Execution screen running pre-Terraform operations and streaming Terraform apply."""

    DEFAULT_CSS = """
    AdminDeploy {
        align: center top;
        background: $background;
    }
    #deploy-container {
        width: 92;
        max-width: 98%;
        height: 1fr;
        margin: 1 1;
        padding: 1 2;
        background: $surface;
        border: solid $error;
        background: $error 8%;
    }
    #deploy-scroll {
        height: 1fr;
    }
    #deploy-title {
        text-style: bold;
        color: $primary;
        text-align: center;
        margin-bottom: 1;
    }
    #deploy-status {
        text-style: bold;
        color: $accent;
        padding: 0 1;
        margin-bottom: 1;
    }
    #deploy-summary {
        border: round $success;
        background: $panel;
        padding: 1 2;
        margin: 1 0;
        height: auto;
    }
    .summary-title {
        text-style: bold;
        color: $success;
        margin-bottom: 1;
    }
    .hidden {
        display: none;
    }
    .button-bar {
        layout: horizontal;
        align: right middle;
        height: auto;
        margin-top: 1;
        padding-top: 1;
        border-top: solid $secondary;
    }
    #admin-step-progress {
        color: $error;
    }
    """

    def __init__(self, config: AdminConfig, id: str | None = None) -> None:
        super().__init__(id=id)
        self.config = config
        self._deploy_worker: Worker | None = None

    def compose(self) -> ComposeResult:
        yield Header()
        yield StepProgress(
            steps=["Preflight", "Configure", "Review", "Deploy"],
            current_step=3,
            id="admin-step-progress",
        )
        with Vertical(id="deploy-container"):
            yield Label("🚀 Executing Admin Bootstrap Deployment", id="deploy-title")
            yield Static("Initializing deployment...", id="deploy-status")

            with VerticalScroll(id="deploy-scroll"):
                # Streaming log widget
                yield TerraformLog(id="deploy-tf-log")

                # Summary card (hidden until deployment finishes)
                with Vertical(id="deploy-summary", classes="hidden"):
                    yield Label("🎉 Admin Bootstrap Complete!", classes="summary-title")
                    yield Static("", id="summary-details")

            # Button bar
            with Horizontal(classes="button-bar"):
                yield Button("Cancel", id="btn-cancel", variant="error")
                yield Button("Next: Foundation", id="btn-next-foundation", variant="default", disabled=True)
                yield Button("Done", id="btn-done", variant="primary", disabled=True)

        yield Footer()

    def on_mount(self) -> None:
        """Trigger background deployment execution worker on mount."""
        self._deploy_worker = self.run_worker(
            self._execute_deployment(),
            exclusive=True,
            name="admin_deploy_task",
        )

    async def _execute_deployment(self) -> None:
        """Execute the phased Admin Bootstrap deployment sequence."""
        log_widget = self.query_one("#deploy-tf-log", TerraformLog)
        status_lbl = self.query_one("#deploy-status", Static)
        cfg = PhaseConfig()
        tf_dir = cfg.repo_root / "terraform" / "admin-bootstrap"
        tfvars_path = tf_dir / "terraform.tfvars"

        try:
            # ──────────────────────────────────────────────────────────────────
            # Phase 1: Pre-Terraform Preparation
            # ──────────────────────────────────────────────────────────────────
            status_lbl.update("Phase 1/3: Pre-Terraform setup in progress...")
            log_widget.write_line("[bold cyan]========================================[/bold cyan]")
            log_widget.write_line("[bold cyan]Phase 1: Pre-Terraform Setup[/bold cyan]")
            log_widget.write_line("[bold cyan]========================================[/bold cyan]")

            # 1. Write terraform.tfvars
            log_widget.write_line(f"Writing configuration to {tfvars_path}...")
            cfg.write_tfvars(tfvars_path, self.config.to_tfvars_dict())
            log_widget.write_line("[green]✓ Configuration saved to terraform.tfvars[/green]")

            # 2. Check / create project
            log_widget.write_line(f"Checking target GCP project '{self.config.project_id}'...")
            try:
                await gcloud("projects", "describe", self.config.project_id)
                log_widget.write_line(f"[green]✓ Project '{self.config.project_id}' exists and is accessible.[/green]")
            except Exception:
                log_widget.write_line(f"[yellow]Project '{self.config.project_id}' not found. Creating project...[/yellow]")
                await gcloud("projects", "create", self.config.project_id)
                log_widget.write_line(f"[green]✓ Project '{self.config.project_id}' created successfully.[/green]")

            # 3. Set gcloud active project
            log_widget.write_line(f"Setting active gcloud project to '{self.config.project_id}'...")
            await gcloud("config", "set", "project", self.config.project_id)
            log_widget.write_line("[green]✓ Active gcloud project set.[/green]")

            # 4. Enable core GCP APIs
            log_widget.write_line("Enabling core GCP APIs for Terraform...")
            apis = [
                "serviceusage.googleapis.com",
                "cloudresourcemanager.googleapis.com",
                "storage.googleapis.com",
                "secretmanager.googleapis.com",
                "cloudbuild.googleapis.com",
                "accesscontextmanager.googleapis.com",
            ]
            await enable_apis(self.config.project_id, apis)
            log_widget.write_line("[green]✓ Core GCP APIs enabled.[/green]")

            # 5. Create Terraform GCS state bucket
            state_bucket = self.config.effective_tfstate_bucket
            state_project = self.config.effective_tfstate_project
            log_widget.write_line(f"Ensuring Terraform state bucket gs://{state_bucket} exists...")
            created = await create_state_bucket(state_project, self.config.region, state_bucket)
            if created:
                log_widget.write_line(f"[green]✓ State bucket gs://{state_bucket} created in {self.config.region}.[/green]")
            else:
                log_widget.write_line(f"[green]✓ State bucket gs://{state_bucket} already exists.[/green]")

            # 6. ADC / OAuth Token Fallback
            log_widget.write_line("Configuring authentication credentials for Terraform...")
            env_vars = await ensure_adc_or_token(self.config.project_id)
            if env_vars:
                log_widget.write_line("[yellow]Using gcloud OAuth access token for Terraform authentication.[/yellow]")
                if "GOOGLE_CLOUD_QUOTA_PROJECT" not in env_vars:
                    env_vars["GOOGLE_CLOUD_QUOTA_PROJECT"] = self.config.project_id
            else:
                log_widget.write_line("[green]✓ Application Default Credentials (ADC) active.[/green]")

            # 7. VPC-SC Org-level IAM (if enabled)
            if self.config.enable_vpc_sc and self.config.organization_id:
                org_num = self.config.organization_id.replace("organizations/", "").strip()
                log_widget.write_line(f"Verifying org-level Access Context Manager permissions on org {org_num}...")
                try:
                    curr_user = await gcloud("config", "get-value", "account")
                    await gcloud(
                        "organizations",
                        "add-iam-policy-binding",
                        org_num,
                        f"--member=user:{curr_user.strip()}",
                        "--role=roles/accesscontextmanager.policyAdmin",
                        "--quiet",
                    )
                    log_widget.write_line(f"[green]✓ Granted roles/accesscontextmanager.policyAdmin to {curr_user.strip()}.[/green]")
                except Exception as org_err:
                    log_widget.write_line(f"[yellow]Warning: Could not grant org-level ACM role: {org_err}[/yellow]")

            # ──────────────────────────────────────────────────────────────────
            # Phase 2: Terraform Execution
            # ──────────────────────────────────────────────────────────────────
            status_lbl.update("Phase 2/3: Executing Terraform (init, validate, apply)...")
            log_widget.write_line("\n[bold cyan]========================================[/bold cyan]")
            log_widget.write_line("[bold cyan]Phase 2: Terraform Execution[/bold cyan]")
            log_widget.write_line("[bold cyan]========================================[/bold cyan]")

            # 1. terraform init
            log_widget.write_line("\n[bold cyan]─── Step 1: terraform init ───[/bold cyan]")
            init_code = await terraform_stream(
                "init",
                f"-backend-config=bucket={state_bucket}",
                cwd=tf_dir,
                on_output=log_widget.write_line,
                env=env_vars,
            )
            if init_code != 0:
                raise RuntimeError(f"terraform init failed with exit code {init_code}")

            # 2. terraform validate
            log_widget.write_line("\n[bold cyan]─── Step 2: terraform validate ───[/bold cyan]")
            val_code = await terraform_stream(
                "validate",
                cwd=tf_dir,
                on_output=log_widget.write_line,
                env=env_vars,
            )
            if val_code != 0:
                raise RuntimeError(f"terraform validate failed with exit code {val_code}")

            # 3. terraform apply
            log_widget.write_line("\n[bold cyan]─── Step 3: terraform apply -auto-approve ───[/bold cyan]")
            apply_code = await terraform_stream(
                "apply",
                "-auto-approve",
                cwd=tf_dir,
                on_output=log_widget.write_line,
                env=env_vars,
            )
            if apply_code != 0:
                raise RuntimeError(f"terraform apply failed with exit code {apply_code}")

            # ──────────────────────────────────────────────────────────────────
            # Phase 3: Deployment Summary
            # ──────────────────────────────────────────────────────────────────
            status_lbl.update("[green]Phase 3/3: Admin Bootstrap Complete! 🎉[/green]")
            log_widget.write_line("\n[bold green]========================================[/bold green]")
            log_widget.write_line("[bold green]✅ Admin Bootstrap Successfully Deployed![/bold green]")
            log_widget.write_line("[bold green]========================================[/bold green]")

            # Retrieve terraform provisioner SA output
            tf_sa_email = ""
            try:
                proc = await asyncio.create_subprocess_exec(
                    "terraform",
                    "output",
                    "-raw",
                    "terraform_sa_email",
                    cwd=str(tf_dir),
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    env=env_vars,
                )
                stdout_b, _ = await proc.communicate()
                if proc.returncode == 0 and stdout_b:
                    tf_sa_email = stdout_b.decode("utf-8").strip()
            except Exception:
                pass

            if not tf_sa_email:
                tf_sa_email = f"terraform-provisioner-sa@{self.config.project_id}.iam.gserviceaccount.com"

            # Populate Summary Card
            summary_text = (
                f"[bold]Target Project:[/] [cyan]{self.config.project_id}[/]\n"
                f"[bold]Provisioner SA:[/] [cyan]{tf_sa_email}[/]\n"
                f"[bold]Tenant User:[/] [cyan]{self.config.workstation_user}[/]\n"
                f"[bold]Service Accounts Created:[/] my-workstation-sa, my-workstation-cloudbuild-sa, my-workstation-scheduler-sa\n"
                f"[bold]Secret Manager:[/] github-pat-secret\n"
                f"[bold]VPC-SC Perimeter:[/] {'Enabled' if self.config.enable_vpc_sc else 'Disabled'}\n\n"
                "[bold yellow]Next Steps:[/] Proceed to [cyan]Phase 2: User Foundation[/] to configure network and clusters."
            )
            self.query_one("#summary-details", Static).update(summary_text)
            self.query_one("#deploy-summary", Vertical).remove_class("hidden")

            # Update buttons
            self.query_one("#btn-cancel", Button).disabled = True
            self.query_one("#btn-done", Button).disabled = False
            self.query_one("#btn-next-foundation", Button).disabled = False

        except Exception as exc:
            status_lbl.update(f"[bold red]Deployment Failed:[/] {exc}")
            log_widget.write_line(f"\n[bold red]❌ Deployment Error:[/] {exc}")
            self.notify(f"Deployment failed: {exc}", severity="error", timeout=10)
            self.query_one("#btn-cancel", Button).disabled = True
            self.query_one("#btn-done", Button).disabled = False

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle deploy screen button clicks."""
        if event.button.id == "btn-cancel":
            if self._deploy_worker and not self._deploy_worker.is_finished:
                self._deploy_worker.cancel()
                self.query_one("#deploy-tf-log", TerraformLog).write_line("[yellow]Deployment cancelled by user.[/yellow]")
                self.query_one("#deploy-status", Static).update("[yellow]Deployment Cancelled[/yellow]")
                self.query_one("#btn-cancel", Button).disabled = True
                self.query_one("#btn-done", Button).disabled = False
                self.notify("Deployment worker cancelled.", severity="warning")

        elif event.button.id == "btn-done":
            self._return_home()

        elif event.button.id == "btn-next-foundation":
            self.notify("Phase 2: User Foundation flow will be available in next work order.", severity="information")
            self._return_home()

    def _return_home(self) -> None:
        """Pop all wizard screens back to the root RoleSelector."""
        from installer.screens.role_selector import RoleSelector

        while len(self.app.screen_stack) > 1 and not isinstance(self.app.screen, RoleSelector):
            self.app.pop_screen()
        if not isinstance(self.app.screen, RoleSelector):
            self.app.push_screen("role_selector")
