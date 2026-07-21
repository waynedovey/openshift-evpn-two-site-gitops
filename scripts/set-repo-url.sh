#!/usr/bin/env bash
set -euo pipefail
if [[ $# -ne 1 ]]; then
  echo "Usage: $0 https://github.com/ORG/REPO.git" >&2
  exit 2
fi
repo="$1"
find bootstrap hub -type f \( -name '*.yaml' -o -name '*.md' \) -print0 | \
  xargs -0 sed -i "s#https://github.com/YOUR-ORG/openshift-evpn-two-site-gitops.git#${repo}#g"
echo "Updated repository URL to ${repo}"
