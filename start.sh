#!/bin/sh
set -eu
cd "$(dirname "$0")"

case "${1:-verify}" in
  verify)
    python3 scripts/validate_reference_boundary.py
    python3 -m unittest discover -s reference_tests -p 'test_*.py'
    ;;
  status)
    python3 scripts/validate_reference_boundary.py
    printf '%s\n' 'Decision: retain as pinned upstream fork/reference'
    printf '%s\n' 'Runtime: not operated or supported by this local portfolio'
    printf '%s\n' 'See PROVENANCE_LOCAL.md, LOCAL_OVERLAY.md, and SECURITY_LOCAL.md'
    ;;
  run)
    printf '%s\n' 'Refusing to launch an unsupported upstream fork.' >&2
    printf '%s\n' 'Use a reviewed upstream LibreLane release in an isolated EDA environment.' >&2
    exit 64
    ;;
  *)
    printf '%s\n' 'usage: ./start.sh verify|status|run' >&2
    exit 2
    ;;
esac
