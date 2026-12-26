# Etiqueta do computador para Windows

A mesma etiqueta do Alpendre OS (e do pacote `alpendre-etiqueta` do Zorin), para Windows 10 e 11:
no canto de cima, à direita, atrás das janelas, para todos os usuários (inclusive os do domínio).

    NOME-DO-COMPUTADOR
    Patrimônio: 000.000000000-0
    IP: 10.0.0.15
    Domínio: empresa.local
    Usuário: Nome Completo (login)
    Service Tag: ABC1234

## Instalar

No PowerShell **como administrador**:

    irm https://raw.githubusercontent.com/1tbps/etiqueta-windows/main/instalar-etiqueta-windows.ps1 | iex

Já gravando o Patrimônio:

    & ([scriptblock]::Create((irm https://raw.githubusercontent.com/1tbps/etiqueta-windows/main/instalar-etiqueta-windows.ps1))) -Patrimonio 1234567890123

Com o arquivo baixado (serve também como script de inicialização do computador numa GPO,
que roda como SYSTEM; rodar de novo só atualiza):

    powershell -ExecutionPolicy Bypass -File instalar-etiqueta-windows.ps1 [-Patrimonio 1234567890123] [-NaoAbrir]
    powershell -ExecutionPolicy Bypass -File instalar-etiqueta-windows.ps1 -Desinstalar

Não precisa instalar nada antes: o instalador compila o programa na hora com o `csc.exe`
do .NET Framework 4, que já vem no Windows.

## Onde fica cada coisa

| | |
|---|---|
| `C:\Program Files\Alpendre\Etiqueta\AlpendreEtiqueta.exe` | o programa |
| `C:\ProgramData\Alpendre\info-maquina.conf` | o que aparece (mesmo formato do Alpendre OS; não é trocado se já existir) |
| `%APPDATA%\Alpendre\info-maquina.conf` | o mesmo, só para um usuário |
| `C:\ProgramData\Alpendre\info-maquina-campo` | o Patrimônio (só administrador muda) |
| `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Run\AlpendreEtiqueta` | abre no login de todos |
| Menu Iniciar > Patrimônio do computador | troca o Patrimônio (pede administrador) |

Linha de comando: `AlpendreEtiqueta.exe /patrimonio` (janela), `/gravar 1234567890123`,
`/apagar` (como administrador) e `/todos` (mostra todos os valores numa janela).

## Para quem mexe no código

`AlpendreEtiqueta.cs` (C# 5, para o compilador que vem no Windows), `info-maquina.conf` e
`instalar.ps1.in` são os fontes. `sh build.sh` (ícone a partir de `alpendre-logo-256.png`) gera `instalar-etiqueta-windows.ps1`, que vai
no repositório para dar para baixar direto.
