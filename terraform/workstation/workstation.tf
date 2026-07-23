resource "google_workstations_workstation_config" "default" {
  provider               = google-beta
  workstation_config_id  = "${var.workstation_name}-config"
  workstation_cluster_id = data.google_workstations_workstation_cluster.default.workstation_cluster_id
  location               = var.region

  host {
    gce_instance {
      machine_type                = var.machine_type
      boot_disk_size_gb           = 50
      disable_public_ip_addresses = true
      shielded_instance_config {
        enable_secure_boot          = true
        enable_vtpm                 = true
        enable_integrity_monitoring = true
      }
      service_account = data.google_service_account.workstation_sa.email
    }
  }

  persistent_directories {
    mount_path = "/home"
    gce_pd {
      size_gb        = var.workstation_disk_size
      fs_type        = "ext4"
      disk_type      = "pd-balanced"
      reclaim_policy = "RETAIN"
    }
  }

  idle_timeout = "${var.idle_timeout}s"

  container {
    image = var.enable_build_trigger ? "${var.region}-docker.pkg.dev/${var.project_id}/${data.google_artifact_registry_repository.registry.name}/my-workstation" : var.workstation_image
  }
}

resource "google_workstations_workstation" "default" {
  provider               = google-beta
  workstation_id         = var.workstation_name
  display_name           = "My Workstation"
  workstation_config_id  = google_workstations_workstation_config.default.workstation_config_id
  workstation_cluster_id = data.google_workstations_workstation_cluster.default.workstation_cluster_id
  location               = var.region
}

resource "google_workstations_workstation_iam_member" "member" {
  provider               = google-beta
  project                = var.project_id
  location               = var.region
  workstation_cluster_id = google_workstations_workstation.default.workstation_cluster_id
  workstation_config_id  = google_workstations_workstation.default.workstation_config_id
  workstation_id         = google_workstations_workstation.default.workstation_id
  role                   = "roles/workstations.user"
  member                 = "user:${var.workstation_user}"
}
