#!/bin/sh
# Runs the parser against the yaml-test-suite data (https://github.com/yaml/yaml-test-suite,
# a data-* branch checked out in DATA). Prints one line per failing case, then a summary.
# usage: tools/yts/run.sh EVENTS_BIN DATA [-v]
bin=$1 data=$2 verbose=$3
pass=0 fail=0
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for dir in $(find "$data" -name in.yaml | sed 's|/in.yaml$||' | sort); do
    id=${dir#"$data"/}
    if [ -f "$dir/error" ]; then
        if "$bin" < "$dir/in.yaml" > "$tmp/out" 2> "$tmp/err"; then
            fail=$((fail + 1)); echo "FAIL $id: accepted invalid YAML"
        else
            pass=$((pass + 1))
        fi
    else
        if "$bin" < "$dir/in.yaml" > "$tmp/out" 2> "$tmp/err" && cmp -s "$tmp/out" "$dir/test.event"; then
            pass=$((pass + 1))
        else
            fail=$((fail + 1)); echo "FAIL $id: $(head -1 "$tmp/err")"
            [ -n "$verbose" ] && diff "$dir/test.event" "$tmp/out" | head -10
        fi
    fi
done
echo "passed $pass, failed $fail"
