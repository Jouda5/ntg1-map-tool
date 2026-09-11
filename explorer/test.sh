#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p ../work/swift-cache
swiftc -swift-version 5 -O -module-cache-path ../work/swift-cache Sources/Core.swift Sources/Geometry.swift Sources/Attributes.swift Sources/Costs.swift Sources/Names.swift Sources/Directory.swift Sources/References.swift Sources/Tests.swift -o ../work/ntg-tests
../work/ntg-tests
