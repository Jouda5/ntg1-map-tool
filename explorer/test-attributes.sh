#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p work/swift-cache
swiftc -swift-version 5 -O -module-cache-path work/swift-cache explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Names.swift explorer/Sources/Attributes.swift explorer/Sources/AttributeAudit.swift -o work/ntg-attribute-audit
case "${1:-}" in
  --sample) work/ntg-attribute-audit ntg1.iso ntg1.map outputs/attribute-encoding-sample-v07.json --sample ;;
  "") work/ntg-attribute-audit ntg1.iso ntg1.map outputs/attribute-validation-v07.json ;;
  *) echo "Usage: test-attributes.sh [--sample]" >&2; exit 2 ;;
esac
