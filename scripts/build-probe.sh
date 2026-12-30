#!/usr/bin/env bash
# build-probe.sh TREE SOURCE.blood NAMESPACE OUT [DEP]
# Builds one probe or benchmark against the std and pkg of TREE (an upstream checkout), leaving no trace there.
set -euo pipefail
tree="$(cd "$1" && pwd)"; source="$(realpath "$2")"; name="$3"; mkdir -p "$(dirname "$4")"; out="$(realpath -m "$4")"; dep="${5:-}"
app="$tree/apps/enhanced-probe-$name"
if [ -e "$app" ]; then echo "$app is in the way" >&2; exit 1; fi
trap 'rm -rf "$app"' EXIT
mkdir -p "$app"; cp "$source" "$app/main.blood"
deps=""; [ -z "$dep" ] || deps="deps: [Dep { name: \"$dep\", caps: [] }],"
echo "Package { name: \"enhanced-probe-$name\", entry: \"$name.main\", $deps caps: [.Stdio, .Env, .Fs, .Scheduler], test_caps: [] }" > "$app/package.blood"
cd "$tree"; blood build "$name.main" -o "$out"
