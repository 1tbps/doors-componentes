#!/bin/sh
# Monta o instalador da etiqueta do computador para Windows: um .ps1 só, sem acentos
# (para funcionar com "irm ... | iex" e em qualquer PowerShell), com o programa, a
# configuração e o ícone dentro em base64.
#   sh packages/etiqueta-windows/build.sh
# Gera packages/etiqueta-windows/instalar-etiqueta-windows.ps1 (vai no repositório,
# para dar para baixar direto do GitHub). Precisa de python3 com PIL (para o ícone).
set -e
AQUI=$(cd "$(dirname "$0")" && pwd)
VERSAO=1.0.0
LOGO=$AQUI/../doors-os/artwork/doors-logos/logo-256.png
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT

python3 -c "
from PIL import Image
Image.open('$LOGO').convert('RGBA').save('$T/doors.ico', sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])"

AQUI="$AQUI" T="$T" VERSAO="$VERSAO" python3 - <<'PY'
import base64, os
aqui, t = os.environ['AQUI'], os.environ['T']
b = lambda p: base64.b64encode(open(p, 'rb').read()).decode()
s = open(os.path.join(aqui, 'instalar.ps1.in'), encoding='utf-8').read()
s = (s.replace('@VERSAO@', os.environ['VERSAO'])
      .replace('@CODIGO@', b(os.path.join(aqui, 'DoorsEtiqueta.cs')))
      .replace('@CONF@', b(os.path.join(aqui, 'info-maquina.conf')))
      .replace('@ICONE@', b(os.path.join(t, 'doors.ico'))))
s.encode('ascii')  # o .ps1 tem que ser só ASCII
s = s.replace('\r\n', '\n').replace('\n', '\r\n')
open(os.path.join(aqui, 'instalar-etiqueta-windows.ps1'), 'w', encoding='ascii', newline='').write(s)
PY
echo "$AQUI/instalar-etiqueta-windows.ps1"
