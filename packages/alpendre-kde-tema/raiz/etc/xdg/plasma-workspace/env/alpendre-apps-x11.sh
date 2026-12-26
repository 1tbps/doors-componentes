# Alpendre OS: apps com o motor do Chrome que se colocam para abrir sozinhos no login (ex.: Claude)
# gravam o próprio atalho em ~/.config/autostart, sem o --ozone-platform=x11 do Alpendre.
# Aqui ele é acrescentado, para o ç sair certo também nesses casos (ver /usr/lib/alpendre/apps-x11).
for f in "$HOME"/.config/autostart/claude-desktop*.desktop "$HOME"/.config/autostart/google-chrome*.desktop \
         "$HOME"/.config/autostart/discord*.desktop "$HOME"/.config/autostart/slack*.desktop; do
  [ -f "$f" ] || continue
  grep -q -- '--ozone-platform' "$f" && continue
  sed -i -E '/^Exec=/s/^(Exec=[^ ]+)/\1 --ozone-platform=x11/' "$f" 2>/dev/null || true
done
