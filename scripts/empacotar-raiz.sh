#!/usr/bin/env bash
# Gera um .deb a partir de packages/<nome>/raiz (arquivos) e packages/<nome>/DEBIAN.
# A versão é a do campo Version: do packages/<nome>/DEBIAN/control (scripts/subir-versao.sh).
#   scripts/empacotar-raiz.sh <nome> <pasta-de-saída> [raiz]   (raiz: em vez de packages/<nome>/raiz)
set -euo pipefail; umask 022
R=$(cd "$(dirname "$0")/.." && pwd); P=$R/packages/$1; OUT=$2
RAIZ=${3:-$P/raiz}
VER=$(sed -n 's/^Version: *//p' "$P/DEBIAN/control")
T=$(mktemp -d); cp -a "$RAIZ" "$T/pkg"; cp -r "$P/DEBIAN" "$T/pkg/DEBIAN"
chmod -R go-w "$T/pkg"   # sem escrita para o grupo, venha de onde vier a cópia do git
echo "Installed-Size: $(du -sk "$T/pkg" --exclude=DEBIAN | cut -f1)" >> "$T/pkg/DEBIAN/control"
mkdir -p "$OUT"; dpkg-deb --root-owner-group -Zxz --build "$T/pkg" "$OUT/${1}_${VER}_all.deb" >/dev/null
rm -rf "$T"; echo "$OUT/${1}_${VER}_all.deb"
