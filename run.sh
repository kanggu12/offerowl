#!/usr/bin/env bash
# Run a command inside the resume toolchain container.
#   ./run.sh node src/<빌드 스크립트>.js
#   ./run.sh python3 src/verify.py output/<문서>.pdf --kv
#   ./run.sh soffice --headless --convert-to pdf --outdir build output/이력서.docx
#
# RESUME_NET=1 opens the network; npm install needs it, nothing else does.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# Tag by Dockerfile content so an edited Dockerfile rebuilds instead of
# silently reusing a stale image.
TAG="$(md5sum "$ROOT/Dockerfile" | cut -c1-12)"
IMAGE="offerowl:$TAG"

if ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
    echo "building $IMAGE" >&2
    docker build -q -t "$IMAGE" "$ROOT" >&2
fi

NET=none
[ "${RESUME_NET:-0}" = "1" ] && NET=bridge

# 저장소 밖 자산(로고 원본, 상표라 git 에 넣지 않음)을 읽기 전용으로 붙인다. 컨테이너 안에서도
# /work 의 상위 폴더 기준 같은 상대 경로(/resume-assets)가 되게 한다. 없으면 붙이지 않는다
ASSETS=()
[ -d "$ROOT/../resume-assets" ] && ASSETS=(-v "$(cd "$ROOT/../resume-assets" && pwd):/resume-assets:ro")

# 자원 상한. 상한 없이 돌리지 않는다(무거운 일은 cgroup 아래서). 예전 기본값 CPU 2, 메모리 2g 에서는 전체 검사의
# 3분의 1 이 덱 인쇄(크롬 여섯 번)였고 동시에 돌려도 CPU 가 막아 줄지 않았다. 호스트는 32 스레드다.
# 바꾸려면 RESUME_CPUS, RESUME_MEM
CPUS="${RESUME_CPUS:-6}"
MEM="${RESUME_MEM:-4g}"

# 이미지 ID 는 입력 지문에 든다(pipeline.py). 태그는 Dockerfile 해시라 같은 태그로 다시 빌드하면 LibreOffice, Chromium 이 바뀔 수 있다
IMAGE_ID="$(docker image inspect -f '{{.Id}}' "$IMAGE")"

# 호스트에서 정해 컨테이너 안 스크립트가 읽는 변수. docker run 은 -e 로 이름을 준 것만 넘긴다(값이 없으면 넘기지 않는다).
# 2026-10-28 전에는 아무것도 넘기지 않아 RESUME_FRESH=1 ./check.sh 와 DECK_ALLOW_MISSING, RESUME_NOLOGOS 가 컨테이너에서 보이지 않았다
PASS=()
for v in RESUME_FRESH DECK_ALLOW_MISSING RESUME_NOLOGOS RESUME_THEME RESUME_PROFILE RESUME_THEME_FILE; do PASS+=(-e "$v"); done

# PYTHONDONTWRITEBYTECODE: 저장소에 .pyc 를 남기지 않는다. 결함을 심어 시험한 파일을 git checkout 으로 되돌리면 같은 초, 같은 크기라
# 파이썬이 결함이 든 옛 .pyc 를 그대로 써서 되돌린 검사기가 계속 망가진 채 돌았다(2026-10-28 회귀 시험에서 찾음)
exec docker run --rm \
    --network "$NET" \
    --memory "$MEM" --cpus "$CPUS" \
    -v "$ROOT:/work" \
    "${ASSETS[@]}" \
    -w /work \
    -u "$(id -u):$(id -g)" \
    -e HOME=/tmp \
    -e PYTHONDONTWRITEBYTECODE=1 \
    -e RESUME_IMAGE_ID="$IMAGE_ID" \
    "${PASS[@]}" \
    "$IMAGE" "$@"
