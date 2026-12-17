# doors-etiqueta

Etiqueta do computador no papel de parede (versão Linux). A versão para Windows, com o mesmo
formato de configuração, está em `windows/etiqueta-windows`.

Veio do `config/includes` do doors-os-ubuntu (o histórico desses arquivos ficou lá).

## Onde a etiqueta aparece

- **KDE Plasma** (Doors Ubuntu e Doors Debian): widget `org.doors.infomaquina`, posto na área de
  trabalho no primeiro login.
- **COSMIC** (Doors Pop): conky, com `usr/share/doors/etiqueta/conky.conf` (Wayland) e
  `etc/xdg/autostart/doors-etiqueta.desktop`. O conky não vem no sistema: entra pelo
  "Programas opcionais" > "Etiqueta no papel de parede". Sem ele, o autostart não faz nada (`TryExec`).
