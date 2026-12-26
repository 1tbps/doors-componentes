#!/usr/bin/env bash
# Sobe a versão de um ou mais componentes para a data de hoje (2026.12.11; de novo no mesmo
# dia: 2026.12.11.1, .2...). Sem versão nova, as máquinas não recebem a mudança.
# O Alpendre Digitação tem versão própria: entrada nova no packages/alpendre-digitacao/debian/changelog.
#   scripts/subir-versao.sh alpendre-kde-tema [alpendre-plymouth ...]
set -euo pipefail
R=$(cd "$(dirname "$0")/.." && pwd); HOJE=$(date +%Y.%m.%d)
[ $# -gt 0 ] || { echo "uso: subir-versao.sh <pacote>..."; ls "$R/packages"; exit 1; }
for p in "$@"; do
  C=$R/packages/$p/DEBIAN/control
  [ -f "$C" ] || { echo "sem $C (o alpendre-digitacao usa o debian/changelog)"; exit 1; }
  atual=$(sed -n 's/^Version: *//p' "$C")
  case "$atual" in
    "$HOJE") nova=$HOJE.1 ;;
    "$HOJE".*) nova=$HOJE.$(( ${atual##*.} + 1 )) ;;
    *) nova=$HOJE ;;
  esac
  sed -i "s/^Version: .*/Version: $nova/" "$C"; echo "$p: $atual -> $nova"
done
