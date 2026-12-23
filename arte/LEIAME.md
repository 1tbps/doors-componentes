# Arte do Doors OS (fontes)

O que existe para gerar a arte de novo: as ilustrações originais (`fontes/papeis/`, 5120x2880),
o logo vetorial (`fontes/icone-porta.svg`, `fontes/icone-porta-arco.svg`, `fontes/face.svg`),
o logo grande (`doors-logo.png`), os logos prontos em vários tamanhos (`logos/`) e os créditos
(`CREDITOS.md`).

Veio do repositório doors-os (Doors Debian, commit ba1f0ac), que será apagado. O histórico completo
dele está guardado num git bundle fora do GitHub.

**Atenção:** `gerar-arte.py` e `renderizar.sh` são os do Doors Debian e ainda gravam nos caminhos
de lá (`packages/doors-os/artwork/...`, `config/...`). Servem de referência; para usar aqui,
precisam ser apontados para `packages/doors-papeis-de-parede`, `packages/doors-plymouth` etc.
Os papéis de parede prontos já estão em `packages/doors-papeis-de-parede`.

`gerar-ventoy.py` gera os temas do Ventoy do Doors (um por papel de parede); os ícones que faltam
no distro-grub-themes ficam em `fontes/icones-ventoy/`. Instruções no cabeçalho do script.
