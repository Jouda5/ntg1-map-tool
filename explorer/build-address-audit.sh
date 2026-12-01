#!/bin/sh
set -eu
if [ "$#" -ne 1 ]; then
  echo "Usage: sh explorer/build-address-audit.sh OUTPUT_BINARY" >&2
  exit 2
fi
repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
swiftc -swift-version 5 -O -module-cache-path "$repo_root/work/swift-cache-parity" \
  "$repo_root/explorer/Sources/AddressPosition.swift" \
  "$repo_root/explorer/Sources/AddressAudit.swift" -o "$1"
