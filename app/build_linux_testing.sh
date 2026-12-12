#!/usr/bin/env bash
# Build a local, original-only Linux demo; never upload automatically.
set -euo pipefail
cd "$(dirname "$0")/.."
command -v flutter >/dev/null || { echo "Install Flutter stable and add it to PATH" >&2; exit 1; }
for cmd in clang cmake ninja pkg-config python3 tar; do command -v "$cmd" >/dev/null || { echo "Missing $cmd" >&2; exit 1; }; done
pkg-config --exists gtk+-3.0 || { echo "Missing libgtk-3-dev" >&2; exit 1; }
if [ "$(uname -m)" != x86_64 ]; then echo "This testing recipe targets x86_64" >&2; exit 1; fi
if [ -e build/flutter_app ]; then echo "Move build/flutter_app before rebuilding" >&2; exit 1; fi
PLATFORMS=linux bash app/bootstrap.sh
(
 cd build/flutter_app
 flutter pub get
 flutter test
 flutter build linux --release
)
bundle=build/flutter_app/build/linux/x64/release/bundle
test -x "$bundle/latino_italiano"
mkdir -p build/linux-package
cp -a "$bundle/." build/linux-package/
cp LICENSE DATA_LICENSES.md THIRD_PARTY_NOTICES.md build/linux-package/
cp LICENSES/CC-BY-NC-SA-4.0.txt build/linux-package/
test -f build/linux-package/data/flutter_assets/NOTICES.Z
cat > build/linux-package/README-TESTING.txt <<'EOF'
LATINOITALIANO — PROTOTIPO DIDATTICO NON VALIDATO
Estrarre tutto l'archivio e lanciare ./latino_italiano dalla cartella estratta.
Richiede Linux x86-64, GTK 3 e librerie di sistema compatibili con la macchina di compilazione.
Solo database originale in bozza. Nessun dizionario esterno incorporato.
Preferenze e database locale: ~/.local/share/latinoitaliano (oppure XDG_DATA_HOME).
Non usare come unico vocabolario scolastico. Nessuna release definitiva.
EOF
tar -C build -czf build/LatinoItaliano-linux-x86_64-testing.tar.gz linux-package
sha256sum build/LatinoItaliano-linux-x86_64-testing.tar.gz
