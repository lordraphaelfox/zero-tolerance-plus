# Zero Tolerance Plus

[English](README.md) | **Português**

Mod do Zero Tolerance de Mega Drive com co-op em tela dividida, widescreen, controle moderno e inimigos que mantêm o ritmo em qualquer velocidade de CPU. Versão 0.9 beta.

![Abertura do jogo com o PLUS depois de TOLERANCE](imagens/abertura.png)

**[Baixar o mod (zero-tolerance-plus.bps)](../../raw/main/patches/zero-tolerance-plus.bps)**

**O mod foi feito para o núcleo Genesis Plus GX Wide do RetroArch, com CPU Speed em 500%.** É essa a configuração para usar. Em [Como jogar](#como-jogar) está onde mudar.

O arquivo tem 10 KB e traz só as mudanças. Para jogar você precisa da sua própria ROM do Zero Tolerance.

É o meu segundo mod. O primeiro foi o [Urban Strike Plus](https://github.com/lordraphaelfox/urban-strike-plus).

- [O que muda](#o-que-muda)
- [Como aplicar o mod](#como-aplicar-o-mod)
- [Como jogar](#como-jogar)
- [O que ainda falta e o que pode dar errado](#o-que-ainda-falta-e-o-que-pode-dar-errado)
- [Como o mod foi feito](#como-o-mod-foi-feito)
- [As ferramentas](#as-ferramentas)
- [Como montar o mod a partir do código](#como-montar-o-mod-a-partir-do-código)
- [Versões](#versões)
- [Créditos e licença](#créditos-e-licença)

## O que muda

- **Inimigos em ritmo fixo.** O jogo original acelera quando você aumenta a CPU do emulador, e os inimigos aceleram junto. A 500% o movimento fica fluido, mas os inimigos ficam frenéticos. Agora eles dão no máximo 13,3 passos por segundo, seja qual for a CPU, e a fluidez continua.
- **Widescreen.** A vista 3D passa de 256 para 400 pixels de largura. Você vê mais do corredor dos dois lados, e nada fica esticado.
- **2 jogadores em tela dividida.** Cada um fica com metade da tela larga, com vista, mapa, painel e personagem próprios. Os inimigos vão atrás de quem está mais perto.
- **Controle moderno.** Esquerda e direita fazem strafe, X e Z giram, Y agacha, MODE pula. O controle original continua nas opções.
- **Troca de arma nos dois sentidos.** O C troca para um lado, como no original, e o A troca para o outro.
- **Steve Mode.** O dano sem colete vale o dobro. A vida enche de novo depois de 5 segundos sem tomar tiro, como nos jogos de tiro de hoje. A pistola não acaba, e quem começa sem pistola ganha uma, mas ela bate bem mais fraco: o inimigo do primeiro andar leva 5 tiros de perto. Você também anda mais devagar, para o jogo pedir mais cuidado: um terço da velocidade normal em pé, um nono agachado, e gira na metade. Vem ligado e dá para desligar nas opções.
- **FLOOR CLEAR.** Quando morre o último inimigo do andar, aparece FLOOR CLEAR / GO TO EXIT por 5 segundos. No co-op, nas duas metades.
- **PLUS na abertura**, com a letra do próprio jogo, e um crédito no rodapé.

![As duas metades da tela no co-op](imagens/coop.png)

## Como aplicar o mod

Você vai juntar dois arquivos: a sua ROM e o `.bps` deste repositório. A ROM precisa ser esta:

| | |
|---|---|
| Nome | Zero Tolerance (USA, Europe) (Rev A) |
| Tamanho | 2 MB (2.097.152 bytes) |
| CRC32 | `23F603F5` |
| SHA-1 | `d6d9733a619ba6be0dd76591d8dec621e4fdc17e` |

Por favor, não peça a ROM nas Issues. Ela não está aqui e não vai estar.

### Pelo navegador

1. Baixe o [zero-tolerance-plus.bps](../../raw/main/patches/zero-tolerance-plus.bps).
2. Se a sua ROM está num `.zip`, extraia antes.
3. Abra o [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/).
4. Em **ROM file**, escolha a sua ROM.
5. Em **Patch file**, escolha o `.bps`.
6. Clique em **Apply patch** e guarde o arquivo que ele baixar. Esse é o jogo com o mod.

Se der erro de checksum, a sua ROM é outra versão. O Zero Tolerance saiu em duas versões, e o mod só funciona na Rev A. Compare o CRC32 dela com o da tabela.

### No Windows, com o Flips

1. Baixe o [Flips](https://github.com/Sir-Walrus/Flips) e abra.
2. Clique em **Apply Patch**, escolha o `.bps` e depois a ROM.
3. Salve com outro nome, para não perder a ROM original.

## Como jogar

Eu jogo no [RetroArch](https://www.retroarch.com/) com o núcleo **Genesis Plus GX Wide**. Outros emuladores e o console de verdade não foram testados.

1. No RetroArch, vá em **Online Updater > Core Downloader** e baixe o Genesis Plus GX Wide.
2. Abra a ROM com esse núcleo.
3. Nas opções do núcleo, ponha **CPU Speed** em **500%**.

A CPU faz diferença aqui. A 100% o original desenha o 3D a uns 10 quadros por segundo, e a vista larga derruba para 7. A 500% o jogo fica perto de 23 quadros por segundo, ou 20 no co-op, e os inimigos, que têm ritmo fixo, não aceleram junto.

No Genesis Plus GX comum o mod roda, mas você só vê o meio da vista, e as caixas laterais do painel ficam fora da tela.

![Um jogador na vista de 400 pixels](imagens/tela-larga.png)

### Os botões

O controle moderno precisa do controle de 6 botões. Com 3 botões, o jogo volta para o clássico.

| | Moderno | Clássico (original) |
|---|---|---|
| Cima / baixo | anda / recua | anda / recua |
| Esquerda / direita | strafe | gira |
| X / Z | gira para a esquerda / direita | |
| A | troca de arma (para o outro lado) | segurado: strafe, pulo, agachar |
| B | atira | atira |
| C | troca de arma | troca de arma |
| Y | agacha / levanta | |
| MODE | pula | |
| START | pausa e mapa | pausa e mapa |

Agachado, você anda a um terço da velocidade. Para trocar entre Modern e Classic, vá em **Options > Controls**. A opção vale para os dois controles.

![O menu de opções, com Controls e Steve Mode](imagens/menu.png)

### Para jogar em 2

Na tela de título, escolha **2 PLAYERS**. O jogador 1 escolhe a personagem primeiro, depois o jogador 2 escolhe com o controle 2. A personagem que o parceiro está usando aparece com IN USE e não pode ser escolhida.

- Cada personagem começa com as armas dela, como no original.
- O tiro de um não fere o outro, e um atravessa o outro.
- O item fica com quem encostar primeiro.
- O START de qualquer controle pausa o jogo para os dois, e o mapa abre para quem apertou.
- No elevador, na escada ou na saída, quem chega primeiro espera com WAITING FOR PARTNER na sua metade. Quando o outro chega, os dois seguem juntos.
- Se você morre, o jogo pausa e você escolhe a próxima personagem. Você volta ao começo do andar e o parceiro fica onde estava. Os inimigos que vocês mataram continuam mortos.
- Acabaram as suas personagens? A sua metade mostra GAME OVER e o parceiro segue jogando. Quando acabam as dos dois, o jogo volta para a tela de título.

## O que ainda falta e o que pode dar errado

- Ainda não tem save. A senha funciona como no original. O save com 3 espaços é o próximo passo.
- No co-op, a mensagem de item pego sai sempre na metade do jogador 1, seja quem for que pegou.
- No co-op, as portas podem abrir mais rápido que no original.
- No co-op, uma explosão ou um tiro de inimigo só acerta um dos jogadores, aquele que o inimigo está perseguindo.
- A fileira do inventário mostra 3 espaços por metade. Os das pontas não cabem em 200 pixels.
- A 100% dá 7 quadros por segundo, ou uns 6 no co-op. O console já sofria com este jogo, e a vista larga só aumenta a conta.

Achou outra coisa? Abra uma [Issue](../../issues) com o emulador, o andar, o número de jogadores e o que aconteceu. Se quiser mexer no código, mande um pull request.

## Como o mod foi feito

Eu não sou programador. Como o Urban Strike Plus, este mod é um experimento para aprender a usar IA. Não quero ganhar dinheiro com ele. Quero trocar conhecimento e dividir a diversão com quem jogou esses jogos.

Quem escreveu o código foi o Claude, pelo Claude Code. Eu decidi como o jogo devia ficar, joguei e disse o que estava errado.

### Os números

| | |
|---|---|
| Tempo | 2 dias, 11 e 12 de dezembro de 2026, mais correções em 24 de dezembro |
| Conversas com o Claude | 12, contando a que publicou |
| Código do mod | 3.923 linhas de assembly |
| Testes automáticos | 12 |

### 1. A oficina já estava pronta

O Urban Strike Plus levou quatro dias, e um deles foi só de ferramentas, antes de existir uma linha do mod. Desta vez estava tudo lá no primeiro dia, inclusive um arquivo com cada erro que a IA cometeu no primeiro mod. Os dois dias foram todos para o Zero Tolerance.

### 2. Uma conversa por passo

Antes de qualquer código, a gente fechou um plano de cinco passos: ritmo fixo, controle, widescreen, co-op e save. Uma conversa coordenou as outras. Ela abria uma conversa nova para cada passo, conferia o resultado com os testes automáticos e abria o próximo.

O passo 0 tinha uma regra: se fosse impossível ou caro, tudo parava e esperava por mim. No Zero Tolerance, tudo anda um passo por quadro desenhado. Mais CPU é mais quadro, então o jogo inteiro acelera. A correção saiu barata: a lista de inimigos só anda quando já passou tempo suficiente desde o último passo dela. Um desvio de 6 bytes no código do jogo resolve.

A primeira proposta era travar o jogo inteiro em 20 quadros por segundo. Joguei a 500% e vi que a fluidez estava perfeita e só os inimigos estavam rápidos demais. Pedi inimigos no ritmo de 200% e o resto livre. Depois pedi que eles ficassem mais 22% lentos.

### 3. O que eu achei jogando

Os testes automáticos deixam passar muita coisa que uma pessoa nota em um minuto.

- **Inimigos invisíveis.** Depois do widescreen, eles atiravam e tiravam vida, mas não apareciam. Um desvio posto em cima de um salto condicional tinha apagado esse salto. Agora um teste conta os sprites desenhados.
- **Inimigos com o dobro da velocidade no co-op.** Eu senti isso e estava certo. O fim de uma rotina caía direto na seguinte, e os inimigos davam um passo a mais por quadro.
- **Jogador 2 preso no soco.** Mandei o savestate do meu emulador, e o Claude carregou nos testes. A munição do jogador 2 estava sendo desenhada no espaço do jogador 1. E a pistola tem munição limitada também no original: tinha acabado.
- **Personagens sem pistola.** Duas personagens começam sem pistola no original. No Steve Mode, todas ganham uma.
- **O parceiro sumia no andar seguinte.** Depois do elevador, nenhum dos dois via o outro. O jogo só desenha objetos do andar atual, e o boneco de cada jogador guardava o andar em que nasceu. Agora ele acompanha o jogador.
- **A shotgun que não matava.** O widescreen mudou o centro da vista, mas só a pistola ficou sabendo. As outras armas continuaram mirando o centro antigo e só acertavam inimigo colado em mim. Agora um teste dispara cada arma num inimigo do primeiro andar.
- **Uma linha piscando** embaixo dos números de munição a 400%. A lista de sprites chegava ao chip de vídeo com a tela sendo desenhada. Agora ela vai no intervalo entre um quadro e outro.

### 4. O que mudou desde o primeiro mod

- **Plano em passos, com regra de parada.** Se o passo 0 não desse certo, eu perderia uma tarde, e não uma semana.
- **O arquivo de lições valeu.** O Claude lê o arquivo antes de mexer no jogo, e cada erro novo entra lá para o próximo mod. As lições estão em [docs/licoes.md](docs/licoes.md).
- **Simular antes de construir.** Para saber quanto a vista larga ia custar, o Claude fez o jogo gastar CPU a mais na mesma proporção, antes de escrever o código de verdade. Meia hora disso mostrou o que dias de código mostrariam.
- **Ainda preciso jogar.** Todos os defeitos da lista acima passaram por todos os testes.

O método para mudar um jogo sem ter o código dele, passo a passo, está no [README do Urban Strike Plus](https://github.com/lordraphaelfox/urban-strike-plus/blob/main/README.pt-BR.md#como-o-mod-foi-feito). As instruções que o Claude lê neste projeto estão no [CLAUDE.md](CLAUDE.md).

## As ferramentas

Feitas neste projeto, na pasta [ferramentas](ferramentas):

| Ferramenta | O que faz |
|---|---|
| `mdtest.py` | Roda o jogo sem janela, aperta botões, lê a memória e grava a tela |
| `mdtrace.py` | Mostra que código escreve num endereço e que trechos rodam |
| `mdghidra.py` | Usa o Ghidra pela linha de comando |
| `mdpatch.py` | Monta o código novo, aplica na ROM, gera o `.bps` e roda os testes |
| `mdis.py` | Mostra as instruções de um trecho da ROM |
| `mdpar.py` | Acha funções iguais em dois jogos |
| `mdtool.py` | Lê o cabeçalho da ROM, corrige a soma, compara e exporta gráficos |

De outras pessoas, e sem elas não haveria mod:

- [Genesis Plus GX](https://github.com/libretro/Genesis-Plus-GX) e [Genesis Plus GX Wide](https://github.com/libretro/Genesis-Plus-GX-Wide): emulação
- [MAME](https://github.com/mamedev/mame): depuração
- [Ghidra](https://github.com/NationalSecurityAgency/ghidra) e [ghidra_sega_ldr](https://github.com/lab313ru/ghidra_sega_ldr): engenharia reversa
- [AS](https://github.com/flamewing/asl-releases): montador de assembly
- [Flips](https://github.com/Sir-Walrus/Flips) e [Rom Patcher JS](https://github.com/marcrobledo/RomPatcher.js): patches
- [Plutiedev](https://plutiedev.com/) e [Sega Retro](https://segaretro.org/): documentação

A lista completa está em [docs/ferramentas.md](docs/ferramentas.md). O que se descobriu do jogo por dentro está em [NOTAS.md](projetos/zero-tolerance/NOTAS.md).

## Como montar o mod a partir do código

Só para quem quer mexer no código. Precisa de Windows e Python 3.10 ou mais novo.

1. Baixe as ferramentas:

   ```powershell
   powershell -ExecutionPolicy Bypass -File ferramentas\setup.ps1 asl flips mame libretro
   pip install pillow numpy
   ```

2. Ponha a sua ROM em `roms\Zero Tolerance (USA, Europe) (Rev A).bin`.
3. Gere os dados que saem da ROM. Eles não estão no repositório porque contêm partes do jogo:

   ```powershell
   python projetos\zero-tolerance\patch\gerar_plus.py
   python projetos\zero-tolerance\patch\gerar_credito.py
   ```

4. Monte e teste:

   ```powershell
   python ferramentas\mdpatch.py projetos\zero-tolerance --testar
   ```

O jogo sai em `projetos\zero-tolerance\build\mod.bin`.

## Versões

- **0.9**, 24 de dezembro de 2026. A seta do menu OPTIONS ficava uma linha abaixo do item marcado. No co-op, a personagem do parceiro aparecia como DECEASED na escolha. Agora aparece IN USE.
- **0.8**, 12 de dezembro. A shotgun e as outras armas de tiro direto acertam a qualquer distância na vista larga. No Steve Mode, o inimigo do primeiro andar leva 5 tiros de pistola.
- **0.6**, 12 de dezembro. No Steve Mode você anda mais devagar, o FLOOR CLEAR aparece quando o andar fica vazio, e no co-op um vê o outro em todos os andares.
- **0.5**, 12 de dezembro. Primeira versão pública.

## Créditos e licença

Mod por SteveMauCarater, 2026, com código escrito pelo Claude, da Anthropic.

- O mod, os textos e as imagens que são meus: [CC BY-NC-SA 4.0](LICENSE). Pode modificar e republicar, com crédito e sem vender.
- As ferramentas da pasta `ferramentas`: [MIT](ferramentas/LICENSE).

O Zero Tolerance foi feito pela Technopop e lançado pela Accolade em 1994. Este projeto não tem ligação com elas nem com a Sega.
