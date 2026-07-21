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
