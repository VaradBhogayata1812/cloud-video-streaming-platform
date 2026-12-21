# MyFlix: Cross-Cloud Video Streaming Platform

A small Netflix-style streaming service built as **containerised microservices across two clouds**:

- a **Flask** catalogue, an **NGINX + RTMP** streaming node and IaC-provisioned VMs on **Google Cloud**
- the user database on **AWS RDS (MySQL)**
- infrastructure defined in **Terraform** and deployed through a **Jenkins** pipeline

![GCP](https://img.shields.io/badge/Google%20Cloud-4285F4?logo=googlecloud&logoColor=white)
![AWS RDS](https://img.shields.io/badge/AWS%20RDS-527FFF?logo=amazonrds&logoColor=white)
![Terraform](https://img.shields.io/badge/Terraform-844FBA?logo=terraform&logoColor=white)
![Jenkins](https://img.shields.io/badge/Jenkins-D24939?logo=jenkins&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)
![NGINX](https://img.shields.io/badge/NGINX-009639?logo=nginx&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-000000?logo=flask&logoColor=white)

---

## Architecture

```mermaid
flowchart LR
    U([Viewer's browser]) -->|HTTP :80| N
    U -.->|RTMP :1935| N
    subgraph GCP [Google Cloud · europe-north1]
        N[Streaming node<br/>NGINX + RTMP<br/>Docker on COS VM]
        C[Catalogue node<br/>Flask + Gunicorn<br/>Docker on COS VM]
        N -->|reverse proxy :5000<br/>firewall: streaming → catalogue only| C
    end
    subgraph AWS [AWS]
        R[(RDS MySQL<br/>users)]
    end
    C -->|bcrypt-hashed logins| R
    C -->|popular films| T[(TMDB API)]
    J[Jenkins] -->|terraform plan / apply| GCP
```

| Service | Role |
|---|---|
| **Streaming node** (`streaming/`) | NGINX built from source with the RTMP module. It serves MP4s over HTTP with byte-range requests (seekable progressive playback) and over RTMP, and reverse-proxies every other request to the catalogue. |
| **Catalogue** (`app/`) | Flask app with registration and login (bcrypt hashes in MySQL), session-protected pages, a film list from the TMDB API, and a Video.js player limited to an allow-list of hosted titles |
| **User store** (`db/`) | MySQL `users` table on AWS RDS in production, or a MySQL container locally |
| **Infrastructure** (`infra/terraform/`) | Two Container-Optimized OS VMs with static IPs, plus firewall rules: the streaming node is public on 80/1935, and only the streaming node can reach Flask on 5000 |
| **CI/CD** (`ci/Jenkinsfile`) | `terraform init → fmt/validate → plan`, with an apply step gated behind a parameter. GCP credentials come from a Jenkins secret. |

## Run locally

```bash
cp .env.example .env        # set DB_PASSWORD, FLASK_SECRET_KEY, TMDB_API_KEY
# put bbb.mp4 / sbw.mp4 in ./media
docker compose up --build
# open http://localhost:8080, register, log in, play a video
```

`docker compose` runs the same three parts as production (NGINX → Flask → MySQL), with a local MySQL container standing in for RDS.

## Deploy to GCP

```bash
cd infra/terraform
cp terraform.tfvars.example terraform.tfvars    # your project ID
gcloud auth application-default login
terraform init && terraform apply
```

Then run `app/` on the catalogue VM and `streaming/` on the streaming VM. Set `FLASK_UPSTREAM` to the catalogue's internal IP (a Terraform output), and set `DB_HOST` to your RDS endpoint.

## Tests

```bash
pip install -r requirements-dev.txt
pytest          # route tests with DB and TMDB stubbed: auth flow, login wall, video allow-list
```

## What I changed while refactoring

This repo combines three earlier course repos (Flask app, NGINX node and Terraform) into one project.

- **Secrets out of code.** The RDS password, TMDB key and GCP key path are now environment variables or Jenkins credentials, with a `.env.example`.
- **No hard-coded IPs.** The NGINX upstream and the video URL are configured at runtime.
- **The app now runs without a database at import time.** It previously opened a global MySQL connection on import, so it crashed without a database and left connections open. It now opens one connection per request.
- **Real authentication.** Login now sets a session, and `/movies` and the player require it. Before, any visitor could open them directly.
- **Duplicate usernames.** These used to cause a 500 error. They now return a friendly 409 response.
- **Production server.** Flask's debug server was replaced with Gunicorn, the container runs as a non-root user, and there's a `/healthz` endpoint.
- **NGINX image.** It now uses a multi-stage build on a current NGINX, with seekable MP4 delivery.
- **Terraform.** The two duplicated `main.tf` files became one config using `for_each`. It adds least-privilege firewall rules and outputs, and the provider is upgraded from 3.x to 5.x.
- **Jenkins pipeline.** It now runs plan, then a gated apply, instead of an unconditional `apply -auto-approve` with debug output that printed the environment.

## Credits

The starting point was course template repositories by Andy Cobley (University of Dundee). Sample videos: *Big Buck Bunny* © Blender Foundation (CC BY 3.0) and *Steamboat Willie* (1928, public domain).

## License

MIT, © Varad Bhogayata
