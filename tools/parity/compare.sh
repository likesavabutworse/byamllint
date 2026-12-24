#!/bin/sh
# Compare byamllint's output with yamllint's on the same files under the same configuration.
#
# Usage: compare.sh BYAMLLINT CONFIG_DATA FILE...
#
# Prints a unified diff of the two outputs (parsable format) and exits 1 when they differ or
# when the exit codes differ.
set -eu
bin=$1
conf=$2
shift 2

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

set +e
yamllint -f parsable -d "$conf" "$@" > "$work/yamllint.out" 2>&1
y_rc=$?
"$bin" -f parsable -d "$conf" "$@" > "$work/byamllint.out" 2>&1
b_rc=$?
set -e

status=0
if ! diff -u "$work/yamllint.out" "$work/byamllint.out"; then status=1; fi
if [ "$y_rc" != "$b_rc" ]; then
  echo "exit codes differ: yamllint $y_rc, byamllint $b_rc"
  status=1
fi
exit $status
