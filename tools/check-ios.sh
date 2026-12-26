#!/bin/sh
# Build the same C consumer for a device and a temporary, headless simulator.
set -eu
mkdir -p target/iphoneos target/iphonesimulator
for sdk in iphoneos iphonesimulator; do
    case "$sdk" in
        iphoneos) blood_target=ios-arm64 triple=arm64-apple-ios17.4 ;;
        iphonesimulator) blood_target=ios-sim-arm64 triple=arm64-apple-ios17.4-simulator ;;
    esac
    out="target/$sdk"
    blood build movement --release --emit staticlib --target "$blood_target" \
        --emit-header "$out/movement.h" -o "$out/libmovement.a"
    xcrun --sdk "$sdk" clang -std=c17 -target "$triple" \
        -isysroot "$(xcrun --sdk "$sdk" --show-sdk-path)" -I"$out" \
        tools/ios-smoke.c "$out/libmovement.a" -framework Foundation -o "$out/run-movement"
done

# Choose an installed iPhone device type and runtime from Xcode's own list.
choice=$(xcrun simctl list devices available --json | python3 -c '
import json, sys
candidates = []
for runtime, phones in json.load(sys.stdin)["devices"].items():
    if ".iOS-" not in runtime:
        continue
    version = tuple(map(int, runtime.rsplit(".iOS-", 1)[1].split("-")))
    for phone in phones:
        if version >= (17, 4) and phone["name"].startswith("iPhone"):
            candidates.append((version, runtime, phone["deviceTypeIdentifier"]))
if not candidates:
    sys.exit("Install an iPhone simulator runtime for iOS 17.4 or newer")
_, runtime, device = max(candidates)
print(runtime, device)
')
runtime=${choice% *}
device=${choice#* }
udid=$(xcrun simctl create "becs-movement-$$" "$device" "$runtime")
cleanup_becs_device() {
    xcrun simctl shutdown "$udid" >/dev/null 2>&1 || true
    xcrun simctl delete "$udid"
}
trap cleanup_becs_device EXIT
xcrun simctl bootstatus "$udid" -b
xcrun simctl spawn "$udid" "$PWD/target/iphonesimulator/run-movement"
