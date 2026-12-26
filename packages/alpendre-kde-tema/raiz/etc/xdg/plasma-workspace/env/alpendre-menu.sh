# Alpendre OS (KDE): categorias do menu com ícones coloridos (cópias em /usr/share/alpendre/kde-menu)
case ":${XDG_DATA_DIRS:-/usr/local/share:/usr/share}:" in
  *:/usr/share/alpendre/kde-menu:*) ;;
  *) XDG_DATA_DIRS="/usr/share/alpendre/kde-menu:${XDG_DATA_DIRS:-/usr/local/share:/usr/share}"; export XDG_DATA_DIRS ;;
esac
