#!/usr/bin/env bash
# Ubuntu 24.04 EC2. Run on a newly created, authorized instance.
set -euo pipefail
sudo apt-get update
sudo apt-get install -y docker.io docker-compose-v2 git
sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"
echo 'Log out and back in, mount your encrypted EBS volume, clone your repository, configure .env and DNS.'
