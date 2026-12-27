#!/bin/bash
# 精准时图 WFF4 build (macOS): aapt2 -> zipalign -> apksigner
set -e
cd "$(dirname "$0")"
SDK="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
BT="$SDK/build-tools/36.1.0"
JAR="$SDK/platforms/android-36/android.jar"
if [ -d "/Applications/Android Studio.app/Contents/jbr/Contents/Home" ]; then
  export JAVA_HOME="${JAVA_HOME_OVERRIDE:-/Applications/Android Studio.app/Contents/jbr/Contents/Home}"
fi
export PATH="$JAVA_HOME/bin:$BT:$PATH"

if [ -z "${KS_FILE:-}" ]; then
  if [ -f "$PWD/signing/pw4-port.jks" ]; then
    KS_FILE="$PWD/signing/pw4-port.jks"
  else
    KS_FILE="$PWD/signing/local.jks"
  fi
fi
KS_PASS="${KS_PASS:-watchface}"
KEY_PASS="${KEY_PASS:-watchface}"
KEY_ALIAS="${KEY_ALIAS:-pw4}"
if [ ! -f "$KS_FILE" ]; then
  mkdir -p "$(dirname "$KS_FILE")"
  keytool -genkeypair -keystore "$KS_FILE" -storepass "$KS_PASS" -keypass "$KEY_PASS" \
    -alias "$KEY_ALIAS" -keyalg RSA -keysize 2048 -validity 10000 \
    -dname "CN=Exactograph Local,O=Local,C=CN"
fi

mkdir -p build /tmp/exactograph_build
rm -f /tmp/exactograph_build/compiled.flata /tmp/exactograph_build/base.apk /tmp/exactograph_build/aligned.apk

"$BT/aapt2" compile --dir res -o /tmp/exactograph_build/compiled.flata
"$BT/aapt2" link -o /tmp/exactograph_build/base.apk -I "$JAR" \
  --manifest AndroidManifest.xml \
  --min-sdk-version 36 --target-sdk-version 36 \
  /tmp/exactograph_build/compiled.flata
zipalign -f -p 4 /tmp/exactograph_build/base.apk /tmp/exactograph_build/aligned.apk
rm -f build/Exactograph-1.0.apk
apksigner sign --ks "$KS_FILE" --ks-pass pass:"$KS_PASS" --key-pass pass:"$KEY_PASS" \
  --ks-key-alias "$KEY_ALIAS" --v1-signing-enabled false --v2-signing-enabled true \
  --v3-signing-enabled true --out build/Exactograph-1.0.apk /tmp/exactograph_build/aligned.apk
apksigner verify --verbose build/Exactograph-1.0.apk && echo "verify OK"
ls -lh build/Exactograph-1.0.apk
