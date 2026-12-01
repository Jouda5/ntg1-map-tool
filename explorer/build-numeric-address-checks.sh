#!/bin/sh
set -eu
if [ "$#" -ne 1 ]; then
  echo "Usage: sh explorer/build-address-checks.sh OUTPUT_DIRECTORY" >&2
  exit 2
fi
mkdir -p "$1"
target_dir=$(CDPATH= cd -- "$1" && pwd)
cd "$(dirname "$0")"
module_cache="$(cd ../work && pwd)/swift-cache-parity"
swiftc -swift-version 5 -O -module-cache-path "$module_cache" \
  Sources/Core.swift Sources/HouseNumericReader.swift Sources/AddressPositionNumeric.swift AddressViewer/AddressService.swift \
  AddressViewer/AddressQueryModel.swift AddressViewer/AddressServiceTests.swift -o "$target_dir/service-tests"
swiftc -swift-version 5 -O -module-cache-path "$module_cache" \
  Sources/Core.swift Sources/HouseNumericReader.swift Sources/AddressPositionNumeric.swift AddressViewer/AddressService.swift \
  AddressViewer/AddressDiscAudit.swift -o "$target_dir/disc-audit"
