#!/usr/bin/env bash
set -euo pipefail
project=$(dirname "$(dirname "$(realpath "$0")")")
. "$project/src/orre-sdk/campaign.sh"
if [[ -f "$project/local.env" ]]; then . "$project/local.env"; fi
phase=build
if [[ ${1:-} == --check ]]; then phase=check; fi
orre_init "$phase"
. "$sdk/xd.sh"
step() { echo "▶ $1"; shift; "$@"; }
work=$(mktemp -d "${TMPDIR:-/tmp}/orre-build.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
orre_engine "$work"
orre_python
# Apply your campaign changes to the disposable engine export in "$work" here.
orre_sources
bash -n "$work/build.sh"
# Run campaign checks here, before the full engine build.
if [[ $phase == check ]]; then exit 0; fi
mkdir -p "$game"
orre_compile
