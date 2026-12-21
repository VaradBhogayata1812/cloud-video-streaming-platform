terraform {
  required_version = ">= 1.5"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

# Credentials come from Application Default Credentials or GOOGLE_APPLICATION_CREDENTIALS,
# never from a key file path committed to the repo.
provider "google" {
  project = var.project
  region  = var.region
  zone    = var.zone
}

# Static external IPs so the NGINX config and DNS stay stable across rebuilds.
resource "google_compute_address" "catalogue" {
  name         = "myflix-catalogue"
  network_tier = "STANDARD"
}

resource "google_compute_address" "streaming" {
  name         = "myflix-streaming"
  network_tier = "STANDARD"
}

locals {
  nodes = {
    catalogue = { ip = google_compute_address.catalogue.address, tags = ["myflix-catalogue"] }
    streaming = { ip = google_compute_address.streaming.address, tags = ["http-server", "myflix-rtmp"] }
  }
}

# Container-Optimized OS VMs: each runs one Docker container (Flask or NGINX).
resource "google_compute_instance" "node" {
  for_each     = local.nodes
  name         = "myflix-${each.key}"
  machine_type = var.machine_type
  tags         = each.value.tags

  boot_disk {
    initialize_params {
      image = "cos-cloud/cos-stable"
    }
  }

  network_interface {
    network = "default"
    access_config {
      nat_ip       = each.value.ip
      network_tier = "STANDARD"
    }
  }

  metadata = {
    google-logging-enabled = "true"
  }
}

# Public: HTTP on the streaming node, RTMP for video players.
resource "google_compute_firewall" "streaming_public" {
  name          = "myflix-streaming-public"
  network       = "default"
  source_ranges = ["0.0.0.0/0"]
  target_tags   = ["myflix-rtmp"]
  allow {
    protocol = "tcp"
    ports    = ["80", "1935"]
  }
}

# Private: only the streaming node may reach Flask on 5000.
resource "google_compute_firewall" "catalogue_from_streaming" {
  name        = "myflix-catalogue-from-streaming"
  network     = "default"
  source_tags = ["myflix-rtmp"]
  target_tags = ["myflix-catalogue"]
  allow {
    protocol = "tcp"
    ports    = ["5000"]
  }
}
