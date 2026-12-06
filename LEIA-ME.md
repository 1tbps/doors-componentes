# Doors Digitação

Curso de digitação em português do Doors OS (Python + PyQt6, no visual do KDE Plasma).

- Rodar do código-fonte: `python3 -m doors_digitacao`
- Testes da lógica: `python3 -m unittest discover -s testes`
- Capturas de tela sem abrir janela (claro e escuro): `python3 ferramentas/capturas.py /tmp/capturas`
  (opcional: `claro,escuro:#e95420` para testar outra cor de destaque)

Organização:
- `doors_digitacao/` lógica sem interface (teclado, lições, motor, progresso, jogos, sons)
- `doors_digitacao/ui/` telas em Qt; cores sempre lidas da paleta do KDE (`ui/estilo.py`)
- `data/` atalho, ícone, sons e músicas (créditos em `data/sons/LEIA-ME`)
- `data/atleta/` os 8 quadros do atleta da corrida, desenhados pelo Fernando (gerados no Gemini a partir
  da descrição dele). A folha original fica em `ferramentas/atleta-folha.jpg`; para recortar de novo:
  `python3 ferramentas/recortar-atleta.py ferramentas/atleta-folha.jpg data/atleta` (precisa de numpy, scipy e Pillow).
  A regata, vermelha no desenho, é pintada com a cor de destaque do KDE (`ui/atleta.py`).

A versão anterior (GTK4, Doors Debian) está guardada no primeiro commit deste repositório (204ccf5, "Doors Digitação 0.3.0 (GTK4) como referência") e no repositório doors-os (packages/doors-digitacao).
