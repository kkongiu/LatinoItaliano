#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
dest=build/flutter_app
if [ -e "$dest" ]; then
  echo "Remove or move build/flutter_app before rebuilding" >&2
  exit 1
fi
flutter create --platforms="${PLATFORMS:-android,ios}" --project-name latino_italiano --org org.latinoitaliano "$dest"
cp app/pubspec.yaml "$dest/pubspec.yaml"
cp -R app/lib/. "$dest/lib/"
rm -f "$dest/test/widget_test.dart"
mkdir -p "$dest/test" "$dest/assets"
cp -R app/test/. "$dest/test/"
python3 pipeline/build_b067.py --db "$dest/assets/learning-demo.sqlite"
if [ -d "$dest/web" ]; then
  cp -R app/web/. "$dest/web/"
fi
echo "Local prototype created at $dest; source data explicitly DEMONSTRATION_ONLY"
