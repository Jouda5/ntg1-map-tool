#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p work/swift-cache
swiftc -swift-version 5 -O -module-cache-path work/swift-cache explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift explorer/Sources/References.swift explorer/Sources/ReferenceCommandAudit.swift -o work/ntg-reference-commands
work/ntg-reference-commands "$@"
python3 work/reference_command_probe.py
