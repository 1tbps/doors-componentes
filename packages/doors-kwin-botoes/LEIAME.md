# doors-kwin-botoes

Decoração de janelas "Sierra Breeze Enhanced" (de kupiqu e colaboradores, GPL-2.0+, baseada
no Breeze): botões redondos no estilo do macOS (fechar, minimizar, maximizar) e segue o
esquema de cores (Doors Claro / Doors Escuro).

- `fonte/`: cópia do projeto original, commit `4a4f085`, sem mudanças.
- Compilada por `scripts/compilar-kwin.sh` no container de cada distribuição, contra o KWin
  dela. Se não compilar, a distribuição fica com a decoração Breeze (o KWin volta sozinho para ela).
- Padrões do Doors em `/etc/xdg/sierrabreezeenhancedrc` (pacote doors-kde-tema).
- Origem: https://github.com/kupiqu/SierraBreezeEnhanced
