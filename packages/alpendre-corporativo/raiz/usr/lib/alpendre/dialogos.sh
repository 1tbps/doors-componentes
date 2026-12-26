# Alpendre OS: caixas de diálogo dos assistentes que rodam como administrador (pkexec).
# As janelas abrem como a pessoa que chamou, na sessão dela (Wayland ou X11), com o tema dela:
# kdialog no KDE Plasma, zenity (GTK) nas outras áreas de trabalho (COSMIC do Alpendre Pop...).
# Sem tela, as perguntas vão para o terminal.
# Antes de carregar: TITULO="...".

QUEM_UID=${PKEXEC_UID:-${SUDO_UID:-}}
QUEM=""; [ -n "$QUEM_UID" ] && QUEM=$(getent passwd "$QUEM_UID" | cut -d: -f1)
RUNDIR=/run/user/${QUEM_UID:-0}

# Qual programa de janelas: o do KDE quando a pessoa está no Plasma, senão o zenity
JANELAS=
if pgrep -u "${QUEM_UID:-0}" -x plasmashell >/dev/null 2>&1 && command -v kdialog >/dev/null 2>&1; then
  JANELAS=kdialog
elif command -v zenity >/dev/null 2>&1; then
  JANELAS=zenity
elif command -v kdialog >/dev/null 2>&1; then
  JANELAS=kdialog
fi

GUI=
if [ -n "$QUEM" ] && [ "$QUEM_UID" != 0 ] && [ -n "$JANELAS" ] &&
   { [ -S "$RUNDIR/${WAYLAND_DISPLAY:-wayland-0}" ] || [ -n "${DISPLAY:-}" ]; }; then
  GUI=1
fi

como_quem() {  # roda um comando como a pessoa, na sessão gráfica dela
  local wl=${WAYLAND_DISPLAY:-wayland-0} plat=xcb gdk=x11
  [ -S "$RUNDIR/$wl" ] && { plat="wayland;xcb"; gdk="wayland,x11"; }
  runuser -u "$QUEM" -- env XDG_RUNTIME_DIR="$RUNDIR" WAYLAND_DISPLAY="$wl" \
    DISPLAY="${DISPLAY:-:0}" XAUTHORITY="${XAUTHORITY:-}" QT_QPA_PLATFORM="$plat" \
    GDK_BACKEND="$gdk" HOME="$(getent passwd "$QUEM" | cut -d: -f6)" \
    DBUS_SESSION_BUS_ADDRESS="unix:path=$RUNDIR/bus" "$@"
}
k() { como_quem kdialog --title "$TITULO" "$@" 2>/dev/null; }
z() { como_quem zenity --title "$TITULO" "$@" 2>/dev/null; }
# o zenity lê o texto das listas e dos campos como marcação (Pango): & < > viram entidades
zt() { printf '%s' "$1" | sed 's/&/\&amp;/g; s/</\&lt;/g; s/>/\&gt;/g'; }

cancelar() { [ -n "$GUI" ] || echo "Cancelado."; exit 1; }

perguntar() {  # perguntar "texto" "padrão" -> resposta (Cancelar sai)
  local r
  if [ "$GUI$JANELAS" = 1kdialog ]; then r=$(k --inputbox "$1" "$2") || cancelar
  elif [ -n "$GUI" ]; then
    r=$(z --entry --width 460 --text "$(zt "$1")" --entry-text "$2" --ok-label "OK" --cancel-label "Cancelar") || cancelar
  else read -r -p "$1 [$2]: " r || cancelar; r=${r:-$2}; fi
  printf '%s' "$r"
}

senha() {  # senha "texto" -> senha digitada (não aparece na tela nem no registro)
  local r
  if [ "$GUI$JANELAS" = 1kdialog ]; then r=$(k --password "$1") || cancelar
  elif [ -n "$GUI" ]; then
    r=$(z --entry --hide-text --width 460 --text "$(zt "$1")" --ok-label "OK" --cancel-label "Cancelar") || cancelar
  else read -r -s -p "$1: " r || cancelar; echo >&2; fi
  printf '%s' "$r"
}

escolher() {  # escolher "texto" "padrão" opção... -> opção escolhida
  local texto=$1 padrao=$2 r o; shift 2
  if [ "$GUI$JANELAS" = 1kdialog ]; then
    local itens=()
    for o in "$@"; do if [ "$o" = "$padrao" ]; then itens+=("$o" "$o" on); else itens+=("$o" "$o" off); fi; done
    r=$(k --radiolist "$texto" "${itens[@]}") || cancelar
  elif [ -n "$GUI" ]; then
    local itens=()
    for o in "$@"; do if [ "$o" = "$padrao" ]; then itens+=(TRUE "$o"); else itens+=(FALSE "$o"); fi; done
    r=$(z --list --radiolist --hide-header --width 460 --height 360 --text "$(zt "$texto")" \
          --column "" --column "" --ok-label "OK" --cancel-label "Cancelar" "${itens[@]}") || cancelar
  else
    echo "$texto (opções: $*)" >&2
    read -r -p "[$padrao]: " r || cancelar
    r=${r:-$padrao}
  fi
  printf '%s' "${r:-$padrao}"
}

aviso() {
  if [ "$GUI$JANELAS" = 1kdialog ]; then k --msgbox "$1"
  elif [ -n "$GUI" ]; then z --info --no-markup --width 460 --text "$1" --ok-label "OK"
  else echo "$1"; fi
}

confirmar() {  # confirmar "texto" "botão de seguir"; Cancelar sai sem mudar nada
  local r
  if [ "$GUI$JANELAS" = 1kdialog ]; then
    k --yes-label "$2" --no-label "Cancelar" --yesno "$1" || cancelar
  elif [ -n "$GUI" ]; then
    z --question --no-markup --width 460 --text "$1" --ok-label "$2" --cancel-label "Cancelar" || cancelar
  else
    echo "$1" >&2; read -r -p "$2? [s/N]: " r || cancelar
    case "$r" in s|S|sim|Sim|SIM) ;; *) cancelar ;; esac
  fi
}

tres_botoes() {  # tres_botoes "texto" "botão 1" "botão 2" -> imprime 1, 2 ou nada (Cancelar)
  local r
  if [ "$GUI$JANELAS" = 1kdialog ]; then
    k --yes-label "$2" --no-label "$3" --cancel-label "Cancelar" --yesnocancel "$1"
    case $? in 0) echo 1 ;; 1) echo 2 ;; esac
  elif [ -n "$GUI" ]; then
    # o zenity devolve 0 no botão de OK; no botão extra, escreve o nome dele e devolve 1
    if r=$(z --question --no-markup --width 460 --text "$1" --ok-label "$2" \
             --extra-button "$3" --cancel-label "Cancelar"); then echo 1
    elif [ "$r" = "$3" ]; then echo 2; fi
  else
    echo "$1" >&2; read -r -p "[1] $2, [2] $3 ou [c]ancelar? " r || return 0
    case "$r" in 1) echo 1 ;; 2) echo 2 ;; esac
  fi
}

erro_tela() {  # erro_tela "texto"
  if [ "$GUI$JANELAS" = 1kdialog ]; then k --error "$1"
  elif [ -n "$GUI" ]; then z --error --no-markup --width 460 --text "$1" --ok-label "OK"
  else echo "ERRO: $1" >&2; fi
}

# janela "trabalhando..." com a etapa atual
PROGRESSO=""
PROGRESSO_PID=""
abrir_progresso() {
  [ -n "$GUI" ] || return 0
  if [ "$JANELAS" = kdialog ]; then
    PROGRESSO=$(k --progressbar "Configurando..." 0) || PROGRESSO=""
    return 0
  fi
  # zenity: a barra lê o texto da etapa por um cano (fd 9) aberto até o fechar_progresso
  local cano
  cano=$(mktemp -u /run/alpendre-progresso.XXXXXX) && mkfifo -m 600 "$cano" || return 0
  z --progress --pulsate --no-cancel --auto-close --width 460 --text "Configurando..." <"$cano" &
  PROGRESSO_PID=$!
  exec 9>"$cano"
  rm -f "$cano"
  PROGRESSO=zenity
}
progresso_texto() {
  [ -n "$PROGRESSO" ] || { [ -n "$GUI" ] || echo "$1"; return 0; }
  if [ "$PROGRESSO" = zenity ]; then
    printf '# %s\n' "$(printf '%s' "$1" | tr '\n' ' ')" >&9 2>/dev/null || true
    return 0
  fi
  # shellcheck disable=SC2086
  set -- $PROGRESSO "$1"
  como_quem dbus-send --session --type=method_call --dest="$1" "$2" \
    org.kde.kdialog.ProgressDialog.setLabelText "string:$3" >/dev/null 2>&1 || true
}
fechar_progresso() {
  [ -n "$PROGRESSO" ] || return 0
  if [ "$PROGRESSO" = zenity ]; then
    echo 100 >&9 2>/dev/null || true   # com --auto-close, o 100 fecha a janela
    exec 9>&-
    sleep 0.3
    kill "$PROGRESSO_PID" 2>/dev/null || true
    wait "$PROGRESSO_PID" 2>/dev/null || true
    PROGRESSO=""; PROGRESSO_PID=""
    return 0
  fi
  # shellcheck disable=SC2086
  set -- $PROGRESSO
  como_quem dbus-send --session --type=method_call --dest="$1" "$2" \
    org.kde.kdialog.ProgressDialog.close >/dev/null 2>&1 || true
  PROGRESSO=""
}
