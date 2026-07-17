#### Networking for the Cloud Workstation ####

resource "google_compute_network" "workstation_vpc" {
  project                 = var.project_id
  name                    = "workstation-vpc"
  auto_create_subnetworks = false
}

resource "google_compute_subnetwork" "workstation_subnet" {
  project       = var.project_id
  name          = "workstation-subnet"
  ip_cidr_range = "10.0.0.0/24"
  network       = google_compute_network.workstation_vpc.self_link
  region        = var.region
}

resource "google_compute_router" "router" {
  project = var.project_id
  name    = "workstation-router"
  network = google_compute_network.workstation_vpc.id
  region  = google_compute_subnetwork.workstation_subnet.region
}

resource "google_compute_router_nat" "nat" {
  project                            = var.project_id
  name                               = "workstation-nat"
  router                             = google_compute_router.router.name
  region                             = google_compute_router.router.region
  source_subnetwork_ip_ranges_to_nat = "ALL_SUBNETWORKS_ALL_IP_RANGES"
  nat_ip_allocate_option             = "AUTO_ONLY"
  log_config {
    enable = true
    filter = "ERRORS_ONLY"
  }
}

#### Cloud Workstation Cluster #####

resource "google_workstations_workstation_cluster" "default" {
  provider               = google-beta
  project                = var.project_id
  workstation_cluster_id = "my-workstation-cluster"
  network                = google_compute_network.workstation_vpc.id
  subnetwork             = google_compute_subnetwork.workstation_subnet.id
  location               = var.region
}
