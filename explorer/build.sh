#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p ../outputs/NTG1\ Explorer.app/Contents/MacOS ../work/swift-cache
swiftc -swift-version 5 -O -module-cache-path ../work/swift-cache Sources/Core.swift Sources/Geometry.swift Sources/Attributes.swift Sources/Names.swift Sources/Directory.swift Sources/MapView.swift Sources/App.swift -o "../outputs/NTG1 Explorer.app/Contents/MacOS/NTG1Explorer"
swiftc -swift-version 5 -O -module-cache-path ../work/swift-cache Sources/Core.swift Sources/Geometry.swift Sources/Attributes.swift Sources/Names.swift Sources/Audit.swift -o ../outputs/ntg-audit
swiftc -swift-version 5 -O -module-cache-path ../work/swift-cache Sources/Core.swift Sources/Geometry.swift Sources/Attributes.swift Sources/Names.swift Sources/Directory.swift Sources/GeometryAudit.swift -o ../outputs/ntg-geometry-audit
cp Info.plist "../outputs/NTG1 Explorer.app/Contents/Info.plist"
codesign --force --sign - "../outputs/NTG1 Explorer.app"
