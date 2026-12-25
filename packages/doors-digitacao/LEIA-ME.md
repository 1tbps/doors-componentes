# Doors Digitação

Curso de digitação em português do Doors OS (Python + PyQt6, no visual do KDE Plasma).

- Rodar do código-fonte: `python3 -m doors_digitacao`
- Testes da lógica: `python3 -m unittest discover -s testes`
- Capturas de tela sem abrir janela (claro e escuro): `python3 ferramentas/capturas.py /tmp/capturas`
  (opcional: `claro,escuro:#e95420` para testar outra cor de destaque)
- Conta Google: o cadastro do programa (JSON do cliente "App para computador", do Google Cloud) é lido de
  `~/.config/doors-digitacao/google.json`, de `data/google.json` (entra no pacote; não vai para o Git) ou de
  `/usr/share/doors-digitacao/google.json`. Sem ele, a seção não aparece em Configurações.

Organização:
- `doors_digitacao/` lógica sem interface (teclado, lições, motor, progresso, jogos, sons)
- `doors_digitacao/ui/` telas em Qt; cores sempre lidas da paleta do KDE (`ui/estilo.py`)
- `data/` atalho, ícone, sons e músicas (créditos em `data/sons/LEIA-ME`)
- `data/atleta/` os quadros do atleta da corrida: 25 quadros (dois passos; no segundo, o braço de trás é desenhado, porque a câmera do GIF o esconde) do GIF "American flag man running"
  de DEZYNE_3D no Pixabay (https://pixabay.com/pt/gifs/americano-bandeira-eua-n%C3%B3s-esporte-4438/,
  Licença de Conteúdo do Pixabay), virados para a direita, sem a bandeira e com contorno.
  Gerados por `ferramentas/atleta-pixabay.py` (instruções no próprio arquivo). A cor vem da cor de destaque do KDE.
  O atleta anterior, desenhado pelo Fernando no Gemini, continua em `ferramentas/atleta-folha.jpg` e
  `ferramentas/recortar-atleta.py`.

A versão anterior (GTK4, Doors Debian) está guardada no primeiro commit deste repositório (204ccf5, "Doors Digitação 0.3.0 (GTK4) como referência") e no repositório doors-os (packages/doors-digitacao).
