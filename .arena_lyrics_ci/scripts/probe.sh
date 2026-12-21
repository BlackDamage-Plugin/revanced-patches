#!/usr/bin/env bash
set +e
mkdir -p .arena_lyrics_ci/out
OUT=".arena_lyrics_ci/out/probe.txt"
{
  echo "=== DATE ==="
  date -u
  echo "=== KVM ==="
  ls -la /dev/kvm 2>&1 || true
  echo "=== JAVA ==="
  java -version 2>&1 || true
  ls -d /usr/lib/jvm/* 2>&1 || true
  echo "=== ANDROID ==="
  echo "ANDROID_HOME=$ANDROID_HOME ANDROID_SDK_ROOT=$ANDROID_SDK_ROOT"
  SDK="${ANDROID_HOME:-$ANDROID_SDK_ROOT}"
  ls -la "$SDK" "$SDK/platforms" "$SDK/build-tools" "$SDK/cmdline-tools" 2>&1 || true
  echo "=== DOTNET ==="
  dotnet --info 2>&1 | head -30 || true
  echo "=== PYTHON ==="
  python3 --version 2>&1 || true
  echo "=== NETWORK ==="
  urls=(
    "https://api.nuget.org/v3/index.json"
    "https://maven.google.com/"
    "https://repo.maven.apache.org/maven2/"
    "https://services.gradle.org/versions/current"
    "https://plugins.gradle.org/"
    "https://repo.jellyfin.org/"
    "https://lrclib.net/api/search?q=shape+of+you"
    "https://music.163.com/api/search/get/web?s=hello&type=1&limit=1"
    "https://www.kugou.com/"
    "https://genius.com/api/search/multi?per_page=1&q=hello"
    "https://www.musixmatch.com/"
    "http://192.168.1.100:8096/System/Info/Public"
  )
  for u in "${urls[@]}"; do
    code=$(curl -sS -m 8 -o /dev/null -w "%{http_code}" "$u" 2>&1 || true)
    echo "$u -> $code"
  done
  echo "=== PROBE DONE ==="
} > "$OUT" 2>&1
cat "$OUT"
exit 0
