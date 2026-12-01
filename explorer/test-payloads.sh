#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p work/swift-cache
swiftc -swift-version 5 -O -module-cache-path work/swift-cache explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Names.swift explorer/Sources/PayloadAudit.swift -o work/ntg-payload-audit
work/ntg-payload-audit ntg1.iso ntg1.map outputs/payload-validation-v06.json
