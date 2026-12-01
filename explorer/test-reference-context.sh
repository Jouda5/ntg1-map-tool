#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p work/swift-cache
swiftc -swift-version 5 -O -module-cache-path work/swift-cache explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Names.swift explorer/Sources/Directory.swift explorer/Sources/References.swift explorer/Sources/ReferenceCommandAudit.swift -o work/ntg-reference-commands
work/ntg-reference-commands --context "$@"
python3 work/reference_context_probe.py
python3 work/test_reference_path_constraints.py
python3 work/reference_path_constraints.py --max-hops 63
