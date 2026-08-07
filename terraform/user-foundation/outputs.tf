output "vpc_id" {
  description = "The ID of the VPC network"
  value       = google_compute_network.workstation_vpc.id
}

output "subnet_id" {
  description = "The ID of the subnetwork"
  value       = google_compute_subnetwork.workstation_subnet.id
}

output "workstation_cluster_id" {
  description = "The ID of the workstation cluster"
  value       = google_workstations_workstation_cluster.default.workstation_cluster_id
}

output "artifact_registry_name" {
  description = "The name of the Artifact Registry repository"
  value       = google_artifact_registry_repository.repository.repository_id
}

output "tf_sa" {
  description = "Terraform provisioning service account email (from admin-bootstrap remote state)"
  value       = local.tf_sa
}
