# Terraform-native variable propagation: user-foundation → workstation scripts
# Generates a defaults file that workstation create/configure scripts read from.
# Pattern: Cloud Foundation Fabric FAST (templatefile + local_file)

resource "local_file" "workstation_defaults" {
  filename        = "${path.module}/workstation-defaults.auto.tfvars"
  file_permission = "0644"
  content = templatefile("${path.module}/templates/workstation-defaults.auto.tfvars.tpl", {
    project_id               = var.project_id
    region                   = var.region
    tf_sa                    = var.tf_sa
    workstation_cluster_name = google_workstations_workstation_cluster.default.workstation_cluster_id
    artifact_registry_name   = google_artifact_registry_repository.repository.repository_id
  })
}
