# Arte do Doors OS (fontes)

O que existe para gerar a arte de novo: o logo vetorial
(`fontes/icone-porta.svg`, `fontes/icone-porta-arco.svg`, `fontes/face.svg`),
o logo grande (`doors-logo.png`), os logos prontos em vários tamanhos (`logos/`) e os créditos
(`CREDITOS.md`).

Veio do repositório doors-os (Doors Debian, commit ba1f0ac), que será apagado. O histórico completo
dele está guardado num git bundle fora do GitHub.

**Atenção:** `gerar-arte.py` e `renderizar.sh` são os do Doors Debian e ainda gravam nos caminhos
de lá (`packages/doors-os/artwork/...`, `config/...`). Servem de referência; para usar aqui,
precisam ser apontados para `packages/doors-papeis-de-parede`, `packages/doors-plymouth` etc.
**Papéis de parede: a fonte única é o pacote** `packages/doors-papeis-de-parede`
(`raiz/usr/share/wallpapers/Doors<Nome>/contents/images/2560x1440.jpg`). Não há outra cópia aqui:
um papel novo entra só no pacote (e em `CREDITOS.md`), e o gerador e o tema do GRUB leem de lá.
