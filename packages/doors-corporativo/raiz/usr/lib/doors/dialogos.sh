# Doors OS: caixas de diálogo dos assistentes que rodam como administrador (pkexec).
# As janelas (kdialog) abrem como a pessoa que chamou, na sessão dela (Wayland ou X11),
# com o tema dela. Sem tela, as perguntas vão para o terminal.
# Antes de carregar: TITULO="...".

QUEM_UID=${PKEXEC_UID:-${SUDO_UID:-}}
QUEM=""; [ -n "$QUEM_UID" ] && QUEM=$(getent passwd "$QUEM_UID" | cut -d: -f1)
RUNDIR=/run/user/${QUEM_UID:-0}
GUI=
if [ -n "$QUEM" ] && [ "$QUEM_UID" != 0 ] && command -v kdialog >/dev/null 2>&1 &&
   { [ -S "$RUNDIR/${WAYLAND_DISPLAY:-wayland-0}" ] || [ -n "${DISPLAY:-}" ]; }; then
  GUI=1
fi

como_quem() {  # roda um comando como a pessoa, na sessão gráfica dela
  local wl=${WAYLAND_DISPLAY:-wayland-0} plat=xcb
  [ -S "$RUNDIR/$wl" ] && plat="wayland;xcb"
  runuser -u "$QUEM" -- env XDG_RUNTIME_DIR="$RUNDIR" WAYLAND_DISPLAY="$wl" \
    DISPLAY="${DISPLAY:-:0}" XAUTHORITY="${XAUTHORITY:-}" QT_QPA_PLATFORM="$plat" \
    DBUS_SESSION_BUS_ADDRESS="unix:path=$RUNDIR/bus" "$@"
}
k() { como_quem kdialog --title "$TITULO" "$@" 2>/dev/null; }

cancelar() { [ -n "$GUI" ] || echo "Cancelado."; exit 1; }

perguntar() {  # perguntar "texto" "padrão" -> resposta (Cancelar sai)
  local r
  if [ -n "$GUI" ]; then r=$(k --inputbox "$1" "$2") || cancelar
  else read -r -p "$1 [$2]: " r || cancelar; r=${r:-$2}; fi
  printf '%s' "$r"
}

senha() {  # senha "texto" -> senha digitada (não aparece na tela nem no registro)
  local r
  if [ -n "$GUI" ]; then r=$(k --password "$1") || cancelar
  else read -r -s -p "$1: " r || cancelar; echo >&2; fi
  printf '%s' "$r"
}

escolher() {  # escolher "texto" "padrão" opção... -> opção escolhida
  local texto=$1 padrao=$2 r o; shift 2
  if [ -n "$GUI" ]; then
    local itens=()
    for o in "$@"; do if [ "$o" = "$padrao" ]; then itens+=("$o" "$o" on); else itens+=("$o" "$o" off); fi; done
    r=$(k --radiolist "$texto" "${itens[@]}") || cancelar
  else
    echo "$texto (opções: $*)" >&2
    read -r -p "[$padrao]: " r || cancelar
    r=${r:-$padrao}
  fi
  printf '%s' "${r:-$padrao}"
}

aviso() { if [ -n "$GUI" ]; then k --msgbox "$1"; else echo "$1"; fi; }

confirmar() {  # confirmar "texto" "botão de seguir"; Cancelar sai sem mudar nada
  local r
  if [ -n "$GUI" ]; then
    k --yes-label "$2" --no-label "Cancelar" --yesno "$1" || cancelar
  else
    echo "$1" >&2; read -r -p "$2? [s/N]: " r || cancelar
    case "$r" in s|S|sim|Sim|SIM) ;; *) cancelar ;; esac
  fi
}

tres_botoes() {  # tres_botoes "texto" "botão 1" "botão 2" -> imprime 1, 2 ou nada (Cancelar)
  local r
  if [ -n "$GUI" ]; then
    k --yes-label "$2" --no-label "$3" --cancel-label "Cancelar" --yesnocancel "$1"
    case $? in 0) echo 1 ;; 1) echo 2 ;; esac
  else
    echo "$1" >&2; read -r -p "[1] $2, [2] $3 ou [c]ancelar? " r || return 0
    case "$r" in 1) echo 1 ;; 2) echo 2 ;; esac
  fi
}

erro_tela() {  # erro_tela "texto"
  if [ -n "$GUI" ]; then k --error "$1"; else echo "ERRO: $1" >&2; fi
}

# janela "trabalhando..." com a etapa atual
PROGRESSO=""
abrir_progresso() {
  [ -n "$GUI" ] || return 0
  PROGRESSO=$(k --progressbar "Configurando..." 0) || PROGRESSO=""
}
progresso_texto() {
  [ -n "$PROGRESSO" ] || { [ -n "$GUI" ] || echo "$1"; return 0; }
  # shellcheck disable=SC2086
  set -- $PROGRESSO "$1"
  como_quem dbus-send --session --type=method_call --dest="$1" "$2" \
    org.kde.kdialog.ProgressDialog.setLabelText "string:$3" >/dev/null 2>&1 || true
}
fechar_progresso() {
  [ -n "$PROGRESSO" ] || return 0
  # shellcheck disable=SC2086
  set -- $PROGRESSO
  como_quem dbus-send --session --type=method_call --dest="$1" "$2" \
    org.kde.kdialog.ProgressDialog.close >/dev/null 2>&1 || true
  PROGRESSO=""
}
