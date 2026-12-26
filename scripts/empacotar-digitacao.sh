#!/usr/bin/env bash
# Gera o .deb do Alpendre Digitação sem debhelper (mesmos arquivos do debian/rules).
#   scripts/empacotar-digitacao.sh <pasta-de-saída>
set -euo pipefail; umask 022
R=$(cd "$(dirname "$0")/.." && pwd); P=$R/packages/alpendre-digitacao
OUT=${1:?pasta de saída}; T=$(mktemp -d); D=$T/pkg
VER=$(sed -n '1s/.*(\(.*\)).*/\1/p' "$P/debian/changelog")
install -D -m 755 "$P/bin/alpendre-digitacao" "$D/usr/bin/alpendre-digitacao"
install -d "$D/usr/share/alpendre-digitacao"
cp -r "$P/alpendre_digitacao" "$D/usr/share/alpendre-digitacao/"
find "$D" -name __pycache__ -prune -exec rm -rf {} +
install -D -m 644 "$P/data/org.alpendre.Digitacao.desktop" "$D/usr/share/applications/org.alpendre.Digitacao.desktop"
install -D -m 644 "$P/data/org.alpendre.Digitacao.svg" "$D/usr/share/icons/hicolor/scalable/apps/org.alpendre.Digitacao.svg"
install -d "$D/usr/share/alpendre-digitacao/sons" "$D/usr/share/alpendre-digitacao/atleta"
install -m 644 "$P"/data/sons/*.wav "$P"/data/sons/*.ogg "$P/data/sons/LEIA-ME" "$D/usr/share/alpendre-digitacao/sons/"
install -m 644 "$P"/data/atleta/*.png "$P/data/atleta/ancora" "$D/usr/share/alpendre-digitacao/atleta/"
install -D -m 644 "$P/debian/copyright" "$D/usr/share/doc/alpendre-digitacao/copyright"
chmod -R go-w "$D"   # sem escrita para o grupo, venha de onde vier a cópia do git
mkdir -p "$D/DEBIAN"
cat > "$D/DEBIAN/control" <<C
Package: alpendre-digitacao
Version: $VER
Architecture: all
Maintainer: Alpendre OS Project <noreply@alpendre-os.invalid>
Section: education
Priority: optional
Depends: python3, python3-pyqt6, python3-pyqt6.qtmultimedia, fonts-noto-core, fonts-noto-mono
Recommends: breeze-icon-theme, pipewire-bin | pulseaudio-utils | alsa-utils
Installed-Size: $(du -sk "$D/usr" | cut -f1)
Description: Alpendre Digitação: curso de digitação em português
 Lições, teste de velocidade e jogos para aprender a digitar (Python + Qt 6).
C
mkdir -p "$OUT"; dpkg-deb --root-owner-group -Zxz --build "$D" "$OUT/alpendre-digitacao_${VER}_all.deb" >/dev/null
rm -rf "$T"; echo "$OUT/alpendre-digitacao_${VER}_all.deb"
