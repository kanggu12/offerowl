#!/usr/bin/env bash
# Run one command inside the Offerowl render container (Node, LibreOffice, Chromium, Tesseract and the fonts).
# Everything that typesets or measures runs in there, so the host stays clean.
#   ./run.sh node src/generic_form.js profile.json job.json
#   ./run.sh python3 src/check_generic.py output/resume.pdf
#   ./run.sh soffice --headless --convert-to pdf --outdir output output/resume.docx
#
# Settings are environment variables. Each has an OFFEROWL_ name and an older RESUME_ name, which the code had before
# it was exported from the private toolchain. The OFFEROWL_ name wins when both are set.
#   OFFEROWL_NET=1       open the network (only `npm ci` needs it; everything else runs with the network closed)
#   OFFEROWL_CPUS=6      CPU cap of the container
#   OFFEROWL_MEM=4g      memory cap of the container
#   OFFEROWL_ASSETS=DIR  mount DIR read-only at /resume-assets (private logos and screenshots); no mount when unset
#   OFFEROWL_THEME, OFFEROWL_THEME_FILE, OFFEROWL_FRESH, OFFEROWL_NOLOGOS, OFFEROWL_PROFILE, OFFEROWL_LANG,
#   OFFEROWL_RENDERER    handed on to the scripts inside the container (see docs/USAGE.md and docs/RENDER.md)
# The container is the `container` renderer. The `html` renderer (OFFEROWL_RENDERER=html) typesets on the host with the
# PC's own Chrome or Edge and does not use this script; inside the container the same setting makes src/resume.py print
# with the container's Chromium instead of LibreOffice.
#   OFFEROWL_DRY_RUN=1   print the docker command, one word per line, and stop (the tests use it; Docker is not needed)
set -euo pipefail

# The repository root, wherever this script is called from.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# setting NAME prints OFFEROWL_<NAME> if that variable is set, else RESUME_<NAME>, else nothing.
# `${!var+x}` tells "set, even if empty" from "unset", so OFFEROWL_X= (empty) can switch an old RESUME_X off.
setting() {
    local new="OFFEROWL_$1" old="RESUME_$1"
    if [ -n "${!new+x}" ]; then
        printf '%s' "${!new}"
    else
        printf '%s' "${!old-}"
    fi
}

# Tag the image by the content of the Dockerfile, so an edited Dockerfile builds a new image instead of silently
# reusing a stale one.
TAG="$(md5sum "$ROOT/Dockerfile" | cut -c1-12)"
IMAGE="offerowl-render:$TAG"

# Build the image when it is missing. The tag stays the same when LibreOffice or Chromium are updated by a rebuild, so the
# image id (below) is what tells two builds of one Dockerfile apart. A dry run never touches Docker.
if [ "${OFFEROWL_DRY_RUN:-0}" = "1" ]; then
    IMAGE_ID="dry-run"
else
    if ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
        echo "building $IMAGE" >&2
        docker build -q -t "$IMAGE" "$ROOT" >&2
    fi
    IMAGE_ID="$(docker image inspect -f '{{.Id}}' "$IMAGE")"
fi

# The network stays closed unless asked: typesetting needs none, and a closed network keeps a bad script from calling out.
NET=none
[ "$(setting NET)" = "1" ] && NET=bridge

# Private assets (logos, screenshots) are trademarks or screenshots that do not belong in git. They come in read-only,
# from the folder named by OFFEROWL_ASSETS, at /resume-assets (the path the deck script looks at). Without the setting
# nothing is mounted. A path that is not a folder is an error: Docker would quietly create it as an empty folder.
ASSETS=()
if [ -n "${OFFEROWL_ASSETS:-}" ]; then
    if [ ! -d "$OFFEROWL_ASSETS" ]; then
        echo "OFFEROWL_ASSETS=$OFFEROWL_ASSETS is not a folder" >&2
        exit 2
    fi
    ASSETS=(-v "$(cd "$OFFEROWL_ASSETS" && pwd):/resume-assets:ro")
fi

# Resource caps. Heavy work does not run without a cap: with the old default of 2 CPUs a third of a full check was spent
# printing the deck (six Chromium runs). The host has 32 threads. Change the caps with OFFEROWL_CPUS and OFFEROWL_MEM.
CPUS="$(setting CPUS)"
CPUS="${CPUS:-6}"
MEM="$(setting MEM)"
MEM="${MEM:-4g}"

# Settings the scripts inside the container read. `docker run` only hands over the names it is given, so they are listed
# here. Each is handed over under both names with the same value, so code that still reads the old RESUME_ name and
# code that reads the new OFFEROWL_ name see the same thing. LANG has no old name.
PASS=()
for v in THEME THEME_FILE FRESH NOLOGOS PROFILE LANG RENDERER; do
    new="OFFEROWL_$v"
    old="RESUME_$v"
    if [ -n "${!new+x}" ]; then
        value="${!new}"
    elif [ -n "${!old+x}" ]; then
        value="${!old}"
    else
        continue
    fi
    PASS+=(-e "OFFEROWL_$v=$value")
    [ "$v" = LANG ] || PASS+=(-e "RESUME_$v=$value")
done
# This one never had a RESUME_ prefix.
[ -z "${DECK_ALLOW_MISSING+x}" ] || PASS+=(-e "DECK_ALLOW_MISSING=$DECK_ALLOW_MISSING")

# The command. PYTHONDONTWRITEBYTECODE keeps .pyc files out of the repository: a file restored by git within the same
# second and byte size makes Python load the stale .pyc, and a checker that had been broken on purpose kept running
# broken after the restore. The container name carries the PID, so concurrent runs never collide and `docker ps` shows
# whose it is.
CMD=(docker run --rm
    --name "offerowl-render-$$"
    --network "$NET"
    --memory "$MEM" --cpus "$CPUS"
    -v "$ROOT:/work"
    ${ASSETS[@]+"${ASSETS[@]}"}
    -w /work
    -u "$(id -u):$(id -g)"
    -e HOME=/tmp
    -e PYTHONDONTWRITEBYTECODE=1
    -e "OFFEROWL_IMAGE_ID=$IMAGE_ID" -e "RESUME_IMAGE_ID=$IMAGE_ID"
    ${PASS[@]+"${PASS[@]}"}
    "$IMAGE" "$@")

if [ "${OFFEROWL_DRY_RUN:-0}" = "1" ]; then
    printf '%s\n' "${CMD[@]}"
    exit 0
fi
exec "${CMD[@]}"
