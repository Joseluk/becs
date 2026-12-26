#!/bin/sh
# Link and inspect the Android shared library on a Linux host with the NDK.
set -eu
: "${ANDROID_NDK_HOME:?Set ANDROID_NDK_HOME to an installed Android NDK}"
mkdir -p target/android
blood build movement --release --emit cdylib --target android-arm64 \
    --emit-header target/android/movement.h -o target/android/libmovement.so
readelf="$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-readelf"
"$readelf" -h target/android/libmovement.so | grep -E 'Machine:.*AArch64'
"$readelf" --dyn-syms --wide target/android/libmovement.so | grep -E 'GLOBAL.*becs_motion_squared$'
