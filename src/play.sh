#!/usr/bin/env bash
set -euo pipefail
project=$(dirname "$(dirname "$(realpath "$0")")")
. "$project/src/orre-sdk/campaign.sh"
if [[ -f "$project/local.env" ]]; then . "$project/local.env"; fi
orre_init play
orre_profile
disc=$(realpath "$ORRE_XD")
if [[ -n $ORRE_WINDOWS ]]; then disc=$(cygpath -m "$disc"); fi
cd "$game"
exec "./$exe" "$disc"
