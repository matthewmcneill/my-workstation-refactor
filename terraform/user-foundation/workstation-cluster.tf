#### Cloud Workstation Cluster #####

resource "google_workstations_workstation_cluster" "default" {
  provider               = google-beta
  project                = var.project_id
  workstation_cluster_id = var.workstation_cluster_name
  network                = google_compute_network.workstation_vpc.id
  subnetwork             = google_compute_subnetwork.workstation_subnet.id
  location               = var.region
}
