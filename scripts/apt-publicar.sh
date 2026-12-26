#!/usr/bin/env bash
# Publica pacotes .deb no repositório APT único do Alpendre OS (1tbps/alpendre-os-apt, GitHub Pages),
# com uma pasta por distribuição:
#   pool/comum/<inicial>/<pacote>/   pacotes que servem a todas (Architecture: all), uma vez só
#   pool/<suíte>/<inicial>/<pacote>/ só de uma distribuição (alpendre-release, alpendre-kwin-*)
#   dists/<suíte>/                   índice assinado de cada distribuição = comum + a pasta dela
# Usado pelos componentes (este repositório) e pelo alpendre-release de cada distribuição.
# Só usa dpkg-scanpackages, gzip, sha256sum e gpg (sem reprepro/apt-ftparchive).
#   scripts/apt-publicar.sh <destinos/X.env> <pasta-com-debs> [--da-distribuicao] [--sem-enviar]
#     --da-distribuicao  põe tudo na pasta da distribuição, mesmo os "all" (é o caso do alpendre-release)
# Variáveis: ALPENDRE_APT_CLONE (clone do repositório APT, padrão <pasta Projetos>/alpendre-os-apt:
#                            a do xdg-user-dir PROJECTS, ou ~/Projetos se ela não existir)
#            ALPENDRE_APT_GIT   (endereço para clonar e enviar; padrão: APT_GIT_HTTPS do destino)
#            ALPENDRE_CHAVES    (chave de assinatura, padrão ~/.local/share/alpendre-chaves; NUNCA no git):
#                            gnupg/, impressao-digital e alpendre-archive-keyring.asc
# Versão já publicada não é trocada: um pacote só chega às máquinas se a versão for MAIOR.
set -euo pipefail
DESTINO=${1:?uso: apt-publicar.sh <destinos/X.env> <pasta-com-debs> [--da-distribuicao] [--sem-enviar]}
DEBS=${2:?pasta com os .deb}; shift 2
DA_DISTRIBUICAO=; ENVIAR=1
for o in "$@"; do
  case "$o" in --da-distribuicao) DA_DISTRIBUICAO=1 ;; --sem-enviar) ENVIAR= ;; *) echo "opção desconhecida: $o"; exit 1 ;; esac
done
DESTINOS=$(cd "$(dirname "$DESTINO")" && pwd)   # todas as distribuições conhecidas (destinos/*.env)
. "$DESTINO"
PROJETOS=$(xdg-user-dir PROJECTS 2>/dev/null || true)
[ -n "$PROJETOS" ] && [ "$PROJETOS" != "$HOME" ] || PROJETOS=$HOME/Projetos
A=${ALPENDRE_APT_CLONE:-$PROJETOS/alpendre-os-apt}
K=${ALPENDRE_CHAVES:-$HOME/.local/share/alpendre-chaves}
export GNUPGHOME=$K/gnupg; FPR=$(cat "$K/impressao-digital")
COMP=main; ARCH=amd64

[ -d "$A/.git" ] || git clone "${ALPENDRE_APT_GIT:-$APT_GIT_HTTPS}" "$A"
git -C "$A" pull -q --ff-only 2>/dev/null || true   # repositório vazio na primeira vez
# trava: o alpendre-os-apt antigo (Alpendre Debian, reprepro, outra chave) usava pool/main
if [ -d "$A/pool/main" ]; then
  echo "ERRO: $A tem o conteúdo do alpendre-os-apt antigo (pool/main). Apague o repositório no GitHub,"
  echo "crie de novo vazio com o mesmo nome e apague este clone antes de publicar."; exit 1
fi

# 1. pool (versões antigas ficam: dá para voltar)
novos=0
for d in "$DEBS"/*.deb; do
  p=$(dpkg-deb -f "$d" Package)
  if [ -z "$DA_DISTRIBUICAO" ] && [ "$(dpkg-deb -f "$d" Architecture)" = all ]; then pasta=comum; else pasta=$SUITE; fi
  dir=$A/pool/$pasta/${p:0:1}/$p
  if [ -e "$dir/$(basename "$d")" ]; then
    echo "  = $pasta/$(basename "$d") (já publicado; para mandar uma mudança, suba a versão)"; continue
  fi
  mkdir -p "$dir"; cp "$d" "$dir/"; echo "  + $pasta/$(basename "$d")"; novos=$((novos + 1))
done
[ "$novos" -gt 0 ] || { echo "Nenhum pacote novo."; exit 0; }

# 2 e 3. índice assinado de cada distribuição (um pacote comum novo muda o índice de todas)
indice() {  # destinos/X.env
  local SUITE VERSAO DESTINO_NOME; . "$1"
  local D=$A/dists/$SUITE B=$A/dists/$SUITE/$COMP/binary-$ARCH; mkdir -p "$B"
  ( cd "$A" && for p in pool/comum "pool/$SUITE"; do
      if [ -d "$p" ]; then dpkg-scanpackages --multiversion --arch "$ARCH" "$p" /dev/null 2>/dev/null; fi
    done ) > "$B/Packages"
  gzip -9nkf "$B/Packages"
  printf 'Archive: %s\nComponent: %s\nOrigin: Alpendre OS\nLabel: Alpendre OS\nArchitecture: %s\n' "$SUITE" "$COMP" "$ARCH" > "$B/Release"
  {
    echo "Origin: Alpendre OS"
    echo "Label: Alpendre OS"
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
  echo "  índice: dists/$SUITE ($DESTINO_NOME)"
}
for e in "$DESTINOS"/*.env; do
  s=$(. "$e"; echo "$SUITE")
  # só as distribuições que já têm algo publicado (ou a deste envio)
  [ "$s" = "$SUITE" ] || [ -d "$A/dists/$s" ] || [ -d "$A/pool/$s" ] && indice "$e"
done

# 4. chave pública, página e README
cp "$K/alpendre-archive-keyring.asc" "$A/alpendre-archive-keyring.asc"
touch "$A/.nojekyll"
cat > "$A/README.md" <<E
# Alpendre OS: repositório APT

Árvore pública do repositório de atualizações do Alpendre OS, servida em https://1tbps.github.io/alpendre-os-apt/
Uma pasta por distribuição: \`pool/comum\` (pacotes que servem a todas), \`pool/<suíte>\` (só daquela)
e \`dists/<suíte>\` (índice assinado de cada uma).

Gerada pelo \`scripts/apt-publicar.sh\` do [alpendre-componentes](https://github.com/1tbps/alpendre-componentes):
não editar à mão. Impressão digital da chave: \`$FPR\`
E
{
  echo "<!DOCTYPE html><meta charset=utf-8><title>Alpendre OS: repositório APT</title>"
  echo "<h1>Alpendre OS: repositório APT</h1>"
  echo "<p>Chave: <a href=alpendre-archive-keyring.asc>alpendre-archive-keyring.asc</a> (<code>$FPR</code>)</p>"
  for r in "$A"/dists/*/Release; do
    s=$(basename "$(dirname "$r")")
    echo "<h2>$(sed -n 's/^Description: //p' "$r") (suíte <code>$s</code>)</h2><ul>"
    awk '/^Package:/{p=$2} /^Version:/{print "<li>" p " " $2 "</li>"}' "$A/dists/$s/$COMP/binary-$ARCH/Packages" | sort -u
    echo "</ul>"
  done
} > "$A/index.html"

# 5. enviar
git -C "$A" add -A
if git -C "$A" diff --cached --quiet; then echo "Nada mudou."; exit 0; fi
git -C "$A" commit -q -m "Pacotes publicados em $(date -u +%Y-%m-%d\ %H:%M) UTC ($DESTINO_NOME)"
if [ -n "$ENVIAR" ]; then
  git -C "$A" push -q -u origin HEAD:main
  echo "Publicado: https://1tbps.github.io/alpendre-os-apt/ (o Pages leva cerca de 1 minuto para atualizar)"
fi
