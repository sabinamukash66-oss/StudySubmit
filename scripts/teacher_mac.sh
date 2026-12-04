#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="/usr/local/bin:/opt/homebrew/bin:/Applications/Docker.app/Contents/Resources/bin:$PATH"
action="${1:-}"
trap 'printf "\nӘрекет аяқталмады. Жоғарыдағы Docker хабарламасын қараңыз.\n" >&2' ERR
if ! command -v docker >/dev/null || ! docker compose version >/dev/null 2>&1; then
  printf 'Docker және Docker Compose қажет.\n' >&2
  exit 1
fi
if ! docker info >/dev/null 2>&1; then
  printf 'Docker Engine қолжетімсіз. Docker Desktop немесе OrbStack ашып, іске қосылуын күтіңіз.\n' >&2
  exit 1
fi
compose=(docker compose -f docker-compose.yml -f compose.demo.yml)
case "$action" in
  start)
    printf 'StudySubmit қызметтері іске қосылып жатыр.\n'
    "${compose[@]}" up --build -d --wait --wait-timeout 300
    "${compose[@]}" exec -T backend python -m scripts.seed --db /srv/data/studysubmit.sqlite
    port=$("${compose[@]}" port frontend 8501)
    printf 'StudySubmit дайын. http://localhost:%s\n' "${port##*:}"
    if [[ "${STUDYSUBMIT_SKIP_BROWSER:-0}" != 1 ]]; then
      open "http://localhost:${port##*:}"
    fi
    ;;
  stop) "${compose[@]}" stop; printf 'Қызметтер тоқтатылды. Деректер сақталды.\n' ;;
  test)
    "${compose[@]}" build backend
    "${compose[@]}" run --rm --no-deps backend python -m pytest -v -p no:cacheprovider
    ;;
  *) printf 'Белгісіз пәрмен. start, stop немесе test таңдаңыз.\n' >&2; exit 2 ;;
esac
