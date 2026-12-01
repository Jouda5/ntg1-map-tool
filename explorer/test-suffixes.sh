#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p work/swift-cache
swiftc -swift-version 5 -O -module-cache-path work/swift-cache explorer/Sources/Core.swift explorer/Sources/Geometry.swift explorer/Sources/Attributes.swift explorer/Sources/Costs.swift explorer/Sources/Names.swift explorer/Sources/SuffixProbe.swift -o work/ntg-suffix-probe
work/ntg-suffix-probe
python3 work/suffix_analysis.py
