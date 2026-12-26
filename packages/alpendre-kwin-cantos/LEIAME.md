# alpendre-kwin-cantos

Efeito do KWin "Rounded Corners" (KDE-Rounded-Corners, de Matin Lotfaliei e colaboradores,
GPL-3.0) que arredonda os cantos das janelas e desenha o contorno colorido do Alpendre OS.

- `fonte/`: cópia do projeto original, commit `ad2247d` (7 dez 2026), sem mudanças.
- Compilado por `scripts/compilar-kwin.sh` no container de cada distribuição (workflow
  "Publicar componentes"), contra o KWin dela. **Precisa ser recompilado a cada versão nova do
  Plasma** (o pacote depende da versão exata do kwin-wayland): basta rodar a publicação de novo.
- Os padrões (contorno de 3 px na cor de destaque, inativa em cinza, sem sombra) ficam em
  `/etc/xdg/kwinrc`, no pacote alpendre-kde-tema.
- Origem: https://github.com/matinlotfali/KDE-Rounded-Corners
