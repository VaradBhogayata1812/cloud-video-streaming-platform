output "streaming_public_ip" {
  description = "Open http://<this-ip>/ in a browser"
  value       = google_compute_address.streaming.address
}

output "catalogue_internal_ip" {
  description = "Use as FLASK_UPSTREAM=<ip>:5000 on the streaming node"
  value       = google_compute_instance.node["catalogue"].network_interface[0].network_ip
}
