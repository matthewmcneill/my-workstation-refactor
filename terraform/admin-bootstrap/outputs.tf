output "workstation_cluster_id" {
  description = "The ID of the Cloud Workstation Cluster."
  value       = google_workstations_workstation_cluster.default.workstation_cluster_id
}

output "vpc_id" {
  description = "The ID of the VPC."
  value       = google_compute_network.workstation_vpc.id
}

output "subnet_id" {
  description = "The ID of the Subnet."
  value       = google_compute_subnetwork.workstation_subnet.id
}
