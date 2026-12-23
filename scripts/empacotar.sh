#!/usr/bin/env bash
# Gera os .deb de todos os componentes que não precisam ser compilados (Architecture: all).
# Servem para qualquer distribuição. Os doors-kwin-* saem do scripts/compilar-kwin.sh.
#   scripts/empacotar.sh <pasta-de-saída>
set -euo pipefail; umask 022
R=$(cd "$(dirname "$0")/.." && pwd); OUT=${1:?pasta de saída}; mkdir -p "$OUT"
for p in doors-cinnamon-tema doors-corporativo doors-etiqueta doors-grub-tema doors-kde-tema doors-oh-my-bash doors-papeis-de-parede doors-plymouth doors-teclado; do
  "$R/scripts/empacotar-raiz.sh" "$p" "$OUT"
done
"$R/scripts/empacotar-digitacao.sh" "$OUT"
# Kora e Colloid (baixados em versão fixa); se falhar, segue sem eles
RAIZ=$(mktemp -d); chmod 755 "$RAIZ"
if "$R/scripts/icones-extras.sh" "$RAIZ"; then
  "$R/scripts/empacotar-raiz.sh" doors-icones-extras "$OUT" "$RAIZ"
else
  echo "AVISO: scripts/icones-extras.sh falhou (sem doors-icones-extras)" >&2
fi
rm -rf "$RAIZ"
