#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
export HOST_UID="$(id -u)" HOST_GID="$(id -g)"
compose=(docker compose -p syna-exo-mathes -f docker/mathes/compose.yaml -f docker/qwen/compose.yaml)
case "${1:-}" in
    build)
        docker build --build-arg HTTPS_PROXY --build-arg https_proxy --build-arg NO_PROXY \
            --build-arg no_proxy -t syna-exo-recon:qwen docker/qwen ;;
    start)
        envfile=docker/mathes/.env
        umask 077
        if ! grep -q '^QWEN_LOCAL_KEY=' "$envfile" 2>/dev/null; then
            python3 -c 'import secrets; print("\nQWEN_LOCAL_KEY=" + secrets.token_hex(32))' >> "$envfile"
        fi
        "${compose[@]}" up -d --no-build --pull never qwen ;;
    stop) "${compose[@]}" stop qwen ;;
    status) "${compose[@]}" ps -a qwen ;;
    logs) "${compose[@]}" logs --tail 40 qwen ;;
    *) echo "Usage: $0 build|start|stop|status|logs" >&2; exit 2 ;;
esac
