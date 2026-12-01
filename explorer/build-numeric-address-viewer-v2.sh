#!/bin/sh
set -eu
cd "$(dirname "$0")"
app_bundle="../outputs/NTG1 Numeric Address Explorer.app"
module_cache="$(cd ../work && pwd)/swift-cache-parity"
mkdir -p "$app_bundle/Contents/MacOS" "$app_bundle/Contents/Resources"
swiftc -disable-sandbox -swift-version 5 -O -module-cache-path "$module_cache" \
  Sources/Core.swift Sources/Geometry.swift Sources/Attributes.swift Sources/Costs.swift \
  Sources/Names.swift Sources/Directory.swift Sources/HouseNumericReader.swift Sources/AddressPositionNumeric.swift \
  AddressViewer/AddressService.swift AddressViewer/AddressQueryModel.swift \
  AddressViewer/AddressQueryPanel.swift AddressViewer/MapView.swift AddressViewer/App.swift \
  -o "$app_bundle/Contents/MacOS/NTG1Explorer"
python3 - <<'PY'
import plistlib
from pathlib import Path
source = plistlib.loads(Path('Info.plist').read_bytes())
source.update(CFBundleName='NTG1 Numeric Address Explorer', CFBundleDisplayName='NTG1 Numeric Address Explorer',
              CFBundleIdentifier='local.ntg1.numeric-address-explorer', CFBundleVersion='9', CFBundleShortVersionString='0.9.0')
Path('../outputs/NTG1 Numeric Address Explorer.app/Contents/Info.plist').write_bytes(plistlib.dumps(source))
PY
cp "../outputs/NTG1 Explorer.app/Contents/Resources/AppIcon.icns" "$app_bundle/Contents/Resources/AppIcon.icns"
codesign --force --sign - "$app_bundle"
