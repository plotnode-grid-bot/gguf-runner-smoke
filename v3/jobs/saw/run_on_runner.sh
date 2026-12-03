#!/usr/bin/env bash
# Runner-only driver. Installs the pinned stand-in with sawbones-labs'
# install_to_working.sh --kit-only, runs Layer A (and Layer B if models are set),
# and writes saw-out/. The body is filled in once --kit-only and
# ci/agent-boundary.json exist on sawbones-labs main (the workflow guard refuses
# until then). Kept as a named step so the workflow and docs are complete now.
set -euo pipefail
mkdir -p saw-out
echo "not implemented until the sawbones-labs kit lands; guard should have blocked this" >&2
exit 2
