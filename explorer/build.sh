#!/bin/sh
set -eu
cd "$(dirname "$0")"
app_bundle="../outputs/NTG1 Explorer.app"
resources_dir="$app_bundle/Contents/Resources"
icon_tiff_dir="../work/NTG1Explorer-icons"
mkdir -p "$app_bundle/Contents/MacOS" "$resources_dir" ../work/swift-cache
module_cache="${SWIFT_MODULE_CACHE_PATH:-$(cd ../work && pwd)/swift-cache-parity}"

# Build the complete macOS icon family from the 1024px RGBA source.
rm -rf "$icon_tiff_dir"
mkdir -p "$icon_tiff_dir"
tiff_inputs=""
for size in 16 32 48 128 256 512 1024; do
  tiff_path="$icon_tiff_dir/$size.tiff"
  sips -z "$size" "$size" AppIcon.png --setProperty format tiff --out "$tiff_path" >/dev/null
  tiff_inputs="$tiff_inputs $tiff_path"
done
tiffutil -catnosizecheck $tiff_inputs -out "$icon_tiff_dir/combined.tiff" >/dev/null
tiff2icns "$icon_tiff_dir/combined.tiff" "$resources_dir/AppIcon.icns"

swiftc -swift-version 5 -O -module-cache-path "$module_cache" Sources/Core.swift Sources/Geometry.swift Sources/Attributes.swift Sources/Costs.swift Sources/Names.swift Sources/Directory.swift Sources/MapView.swift Sources/App.swift -o "../outputs/NTG1 Explorer.app/Contents/MacOS/NTG1Explorer"
swiftc -swift-version 5 -O -module-cache-path "$module_cache" Sources/Core.swift Sources/Geometry.swift Sources/Attributes.swift Sources/Names.swift Sources/Audit.swift -o ../outputs/ntg-audit
swiftc -swift-version 5 -O -module-cache-path "$module_cache" Sources/Core.swift Sources/Geometry.swift Sources/Attributes.swift Sources/Names.swift Sources/Directory.swift Sources/GeometryAudit.swift -o ../outputs/ntg-geometry-audit
cp Info.plist "../outputs/NTG1 Explorer.app/Contents/Info.plist"
codesign --force --sign - "$app_bundle"
