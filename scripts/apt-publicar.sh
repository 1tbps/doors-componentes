#!/usr/bin/env bash
# Publica pacotes .deb no repositório APT de uma distribuição do Doors OS (GitHub Pages).
# Usado pelos componentes (este repositório) e pelo doors-release de cada distribuição.
# Só usa dpkg-scanpackages, gzip, sha256sum e gpg (sem reprepro/apt-ftparchive).
#   scripts/apt-publicar.sh <destinos/X.env> <pasta-com-debs> [--sem-enviar]
# Variáveis: DOORS_APT_CLONE (clone do repositório APT, padrão ~/Projects/<nome do repositório>)
#            DOORS_APT_GIT   (endereço para clonar e enviar; padrão: APT_GIT_HTTPS do destino)
#            DOORS_CHAVES    (chave de assinatura, padrão ~/.local/share/doors-chaves; NUNCA no git):
#                            gnupg/, impressao-digital e doors-archive-keyring.asc
# Versão já publicada não é trocada: um pacote só chega às máquinas se a versão for MAIOR.
set -euo pipefail
. "${1:?uso: apt-publicar.sh <destinos/X.env> <pasta-com-debs> [--sem-enviar]}"
DEBS=${2:?pasta com os .deb}; ENVIAR=${3:-}
A=${DOORS_APT_CLONE:-$HOME/Projects/$(basename "$APT_GIT_HTTPS")}
K=${DOORS_CHAVES:-$HOME/.local/share/doors-chaves}
export GNUPGHOME=$K/gnupg; FPR=$(cat "$K/impressao-digital")
COMP=main; ARCH=amd64

[ -d "$A/.git" ] || git clone "${DOORS_APT_GIT:-$APT_GIT_HTTPS}" "$A"
git -C "$A" pull -q --ff-only 2>/dev/null || true   # repositório vazio na primeira vez

# 1. pool: pool/main/<inicial>/<pacote>/<arquivo>.deb (versões antigas ficam: dá para voltar)
novos=0
for d in "$DEBS"/*.deb; do
  p=$(dpkg-deb -f "$d" Package); dir=$A/pool/$COMP/${p:0:1}/$p
  if [ -e "$dir/$(basename "$d")" ]; then
    echo "  = $(basename "$d") (já publicado; para mandar uma mudança, suba a versão)"; continue
  fi
  mkdir -p "$dir"; cp "$d" "$dir/"; echo "  + $(basename "$d")"; novos=$((novos + 1))
done
[ "$novos" -gt 0 ] || { echo "Nenhum pacote novo."; exit 0; }

# 2. índice dos pacotes
D=$A/dists/$SUITE; B=$D/$COMP/binary-$ARCH; mkdir -p "$B"
( cd "$A" && dpkg-scanpackages --multiversion --arch "$ARCH" pool/ /dev/null 2>/dev/null ) > "$B/Packages"
gzip -9nkf "$B/Packages"
cat > "$B/Release" <<E
Archive: $SUITE
Component: $COMP
Origin: Doors OS
Label: Doors OS
Architecture: $ARCH
E

# 3. Release assinado (InRelease e Release.gpg)
{
  echo "Origin: Doors OS"
  echo "Label: Doors OS"
  echo "Suite: $SUITE"
  echo "Codename: $SUITE"
  echo "Version: $VERSAO"
  echo "Date: $(LC_ALL=C date -Ru)"
  echo "Architectures: $ARCH all"
  echo "Components: $COMP"
  echo "Description: $DESTINO_NOME: pacotes próprios"
  for h in MD5Sum:md5sum SHA256:sha256sum; do
    echo "${h%%:*}:"
    ( cd "$D" && for f in $COMP/binary-$ARCH/Packages $COMP/binary-$ARCH/Packages.gz $COMP/binary-$ARCH/Release; do
        printf ' %s %16d %s\n' "$(${h##*:} "$f" | cut -d' ' -f1)" "$(stat -c %s "$f")" "$f"
      done )
  done
} > "$D/Release"
rm -f "$D/InRelease" "$D/Release.gpg"
gpg --batch --yes --local-user "$FPR" --digest-algo SHA512 --clearsign -o "$D/InRelease" "$D/Release"
gpg --batch --yes --local-user "$FPR" --digest-algo SHA512 -abs -o "$D/Release.gpg" "$D/Release"

# 4. chave pública, página e README
cp "$K/doors-archive-keyring.asc" "$A/doors-archive-keyring.asc"
touch "$A/.nojekyll"
cat > "$A/README.md" <<E
# $DESTINO_NOME: repositório APT

Árvore pública do repositório de atualizações do $DESTINO_NOME, servida em $APT_URL

Gerada pelo \`scripts/apt-publicar.sh\` do [doors-componentes](https://github.com/1tbps/doors-componentes)
(componentes e doors-release): não editar à mão.
Impressão digital da chave: \`$FPR\`
E
{
  echo "<!DOCTYPE html><meta charset=utf-8><title>Doors OS: repositório APT</title>"
  echo "<h1>$DESTINO_NOME: repositório APT</h1>"
  echo "<p>Chave: <a href=doors-archive-keyring.asc>doors-archive-keyring.asc</a> (<code>$FPR</code>)</p><ul>"
  awk '/^Package:/{p=$2} /^Version:/{print "<li>" p " " $2 "</li>"}' "$B/Packages" | sort -u
  echo "</ul>"
} > "$A/index.html"

# 5. enviar
git -C "$A" add -A
if git -C "$A" diff --cached --quiet; then echo "Nada mudou."; exit 0; fi
git -C "$A" commit -q -m "Pacotes publicados em $(date -u +%Y-%m-%d\ %H:%M) UTC"
if [ "$ENVIAR" != --sem-enviar ]; then
  git -C "$A" push -q -u origin HEAD:main
  echo "Publicado: $APT_URL (o Pages leva cerca de 1 minuto para atualizar)"
fi
