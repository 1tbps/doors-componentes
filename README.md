# Alpendre OS: componentes

As peças do Alpendre OS que não dependem da distribuição de base: servem ao Alpendre OS base Ubuntu
(26.04 em diante) e ao Alpendre OS base Debian (testing). Cada distribuição só instala os
pacotes daqui pelo repositório APT único do Alpendre, o [alpendre-os-apt](https://github.com/1tbps/alpendre-os-apt)
(https://1tbps.github.io/alpendre-os-apt/), que tem uma pasta por distribuição:

```
pool/comum/      pacotes que servem a todas (Digitação, tema, etiqueta...): uma vez só
pool/<suíte>/    só daquela distribuição (alpendre-release, alpendre-kwin-*)
dists/<suíte>/   índice assinado de cada distribuição = comum + a pasta dela
```

| Caminho | O que é |
|---|---|
| `packages/alpendre-digitacao` | Alpendre Digitação, curso de digitação (Python + Qt 6) |
| `packages/alpendre-etiqueta` | etiqueta do computador no papel de parede (Patrimônio, IP, domínio...) |
| `packages/alpendre-corporativo` | Entrar no domínio (Active Directory) e Pasta do scanner |
| `packages/alpendre-papeis-de-parede` | papéis de parede |
| `packages/alpendre-plymouth` | tela de inicialização |
| `packages/alpendre-grub-tema` | menu do GRUB (gerado por `arte/gerar-grub.py`) |
| `packages/alpendre-kde-tema` | Alpendre Claro e Alpendre Escuro, tela de login, padrões do KWin e teclado (ç nos apps do Chrome, último layout usado) |
| `packages/alpendre-cinnamon-tema` | Alpendre Claro e Alpendre Escuro no Cinnamon (Mint), botão do menu, tela de login e lista de papéis de parede |
| `packages/alpendre-kwin-cantos`, `packages/alpendre-kwin-botoes` | cantos arredondados e botões redondos (compilados por distribuição) |
| `packages/alpendre-icones-extras` | temas de ícones Kora e Colloid (baixados em versão fixa) |
| `packages/alpendre-oh-my-bash` | Oh My Bash no terminal dos usuários novos |
| `packages/alpendre-teclado` | ª e º no teclado EUA internacional (Alt da direita + 9 e + 0), refeito a cada atualização do xkb-data |
| `windows/etiqueta-windows` | a mesma etiqueta para Windows 10 e 11 (não é pacote .deb) |
| `arte/` | fontes da arte: ilustrações originais, logo vetorial, gerador |
| `destinos/` | uma configuração por distribuição que recebe os pacotes |

O que é de cada distribuição (identificação `alpendre-release`, instalador, lista de pacotes, montagem
da ISO) fica no repositório dela, como o [alpendre-os-ubuntu](https://github.com/1tbps/alpendre-os-ubuntu).

## Mandar uma mudança para as máquinas

1. Mude os arquivos em `packages/<pacote>`.
2. **Suba a versão**: `scripts/subir-versao.sh <pacote>` (vira a data de hoje, ex. `2026.12.11`).
   O Alpendre Digitação tem versão própria: entrada nova em `packages/alpendre-digitacao/debian/changelog`.
   Sem versão nova, a mudança não sai: versão já publicada não é trocada.
3. Envie para o GitHub e rode **Actions > Publicar componentes > Run workflow**. Os pacotes vão para
   o alpendre-os-apt, para todas as distribuições de `destinos/`; as máquinas recebem pelo Discover, e a
   próxima ISO já sai com eles.

Os `alpendre-kwin-*` são compilados de novo a cada publicação no container de cada distribuição, e a
versão leva a do KWin com a revisão da distribuição (`2026.12.11+kwin6.7.4-3`): quando a distribuição atualizar o Plasma, é só
publicar de novo.

**Sem o GitHub** (com a chave no computador): `scripts/empacotar.sh /tmp/debs` e
`scripts/apt-publicar.sh destinos/ubuntu-26.10.env /tmp/debs`.

## Nova distribuição

Crie `destinos/<nome>.env` (copie o do Ubuntu e troque nome, imagem, suíte, versão e os nomes dos
pacotes de compilação do KWin) e acrescente-o às duas listas "destino" do
`.github/workflows/publicar.yml`. A suíte (codinome da distribuição) é o nome da pasta dela no
alpendre-os-apt e precisa ser diferente das outras. O alpendre-release dela é publicado com
`apt-publicar.sh <destino> <pasta> --da-distribuicao`.

Distribuição sem KDE (como o Alpendre Pop, `destinos/pop-26.04.env`, COSMIC, e o Alpendre Mint, `destinos/mint-27.env`, Cinnamon): não vai para as listas
"destino" do workflow, porque não recebe os alpendre-kwin-*. Ela recebe os pacotes comuns do mesmo
jeito: a cada publicação, o índice de toda distribuição que já tem algo no alpendre-os-apt é refeito.

## Segredos do GitHub (Settings > Secrets and variables > Actions)

- `ALPENDRE_APT_CHAVE`: chave gpg que assina o alpendre-os-apt (`4B8B 9152 8E2E 63E6 027C  F5A8 4DF7 3674 A5A6 FC00`,
  a mesma do alpendre-os-ubuntu; cópia no Bitwarden).
- `ALPENDRE_APT_DEPLOY_KEY`: chave SSH com escrita no `alpendre-os-apt` (deploy key). Os dois segredos ficam
  também no repositório de cada distribuição, que publica o alpendre-release dela.
