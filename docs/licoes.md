# Lições aprendidas

Do primeiro mod (Urban Strike 2P, dez/2026). Cada lição custou uma falha real;
os detalhes do jogo estão em `projetos/urban-strike/NOTAS.md`.

## Engenharia reversa

- **Conclusão de "nunca usado" vem de execução, não de leitura estática.** Achei
  uma troca de personagem no meio da missão "sem uso" porque nenhum código
  preenchia o ponteiro; 60 minutos de jogo aleatório mostraram a troca de
  aeronave acontecendo. Antes de afirmar que um caminho não roda, cubra-o com
  jogo (cobertura do mdtrace ou resistência no mdtest).
- **Variável de tela engana.** `$FF05D7` parecia "modo de jogo" e valia 13 na Baja;
  `$FF470A` = 1 vale para o menu *e* para a tela de status. Escolha marcadores
  conferindo em várias telas e campanhas, e prefira o que a própria rotina
  grava ao entrar (menu: `$FF470A = 1` gravado em $1F40).
- **O jogo pode ter a mecânica pronta.** A auto-mira já calculava velocidade e
  duração até o alvo; o tiro do P2 foi um alvo falso entrando nesse caminho.
  Antes de escrever física nova, procure o caminho do jogo que já faz quase o
  mesmo e entre nele.
- **Leia o caminho inteiro do objeto até o fim**, não só o nascimento: o
  projétil termina por altura do terreno, não por duração, e o terreno só é
  recalculado no voo em alguns mapas (bit 7 de `$FF1056`). Isso apareceu só
  depois de medir trajetórias quadro a quadro.

## Patch

- **Tela preta no boot depois do patch = proteção.** Urban Strike confere uma soma
  de 32 bits da ROM e o "fim da ROM" do header. `mdtrace --trace` no quadro
  travado mostra o laço; `[protecao] soma32` e `fim_header = manter` resolvem
  sem desligar a proteção.
- **Checksum do header "errado" no original não quer dizer que o jogo não confere** (Alien Soldier, 19/12/2026).
  O header trazia a soma de só `$200-$60001` (o laço `bcc` lê também a palavra do fim), o boot conferia essa soma, e
  o `mdpatch`, gravando a soma da ROM inteira, travava o jogo. `[protecao] soma16 = INI:FIM`. E a ROM japonesa
  rodava no Genesis Plus GX só porque o núcleo a reconhece pela soma e liga o modo Japão: a do mod, desconhecida,
  ia como americana e caía na trava de região. Teste sempre a ROM **montada**, não só a original, desde a seção 0.
- **Gancho sobre instrução que não é chamada**: `hookjmp` para trechos sem `rts`
  próximo; o relatório do `mdpatch` mostra o que foi coberto. Leia sempre.
- **Entrada vinda do hardware precisa de plausibilidade.** Porta 2 vazia, em
  alguns emuladores, lê "tudo apertado" e travou a tela nova. Cima+baixo ou
  esquerda+direita juntos = controle ausente.
- **Visibilidade com folga.** A mira sumia 1 quadro quando o jogo atrasava
  (exigia atualização no quadro anterior); tolerância de 8 quadros resolveu.
  Qualquer "mostrar só se atualizado agora" precisa tolerar quadros de atraso.

## RAM do mod

- **"Nunca foi diferente de zero" não prova nada**: o jogo escreve zeros. O
  Urban Strike zera, em momentos diferentes: blocos ao começar a missão, um bloco
  ao trocar de aeronave e quase toda a RAM ao recomeçar o ciclo da demonstração.
- **Procedimento**: achar as rotinas que zeram RAM (`mdtrace --bp` nelas, ver
  A1/D0); escolher fora delas e sem referência no código (`mdghidra faixa`);
  medir o fundo da pilha em todas as fases (`mdtrace --minimo`); e só então
  confirmar com **sentinelas** (bytes livres da área cheios de um padrão,
  conferidos em resistência longa em todas as fases). O lugar mais seguro
  costuma ser ao lado dos poucos bytes que o próprio jogo preserva.
- Inicialize com número mágico; variáveis voláteis, refaça na entrada do menu.

## Testes

- **Artefato de medição primeiro.** Metade dos "bugs" dos testes longos era do
  teste: amostra no meio da remontagem da tabela de sprites (quadro do jogo não
  concluído), objeto de projétil reaproveitado emendando trajetórias, objetos
  que não são projéteis apontando para a arma, endereços de estrutura fixos que
  mudam por fase. Antes de corrigir o mod, prove que a medição está certa.
- **Defasagem não é bug.** Jogos que pulam quadros quando a CPU aperta defasam
  a simulação em um passo com qualquer ciclo a mais. Use uma **ROM de controle**
  (mesmos ganchos, só a instrução original) e compare: se o controle também
  diverge, é tempo. Critério automático: a primeira diferença contínua nasce
  num quadro em que só uma das ROMs atrasou (bit de "quadro concluído").
- **Savestate não atravessa ROMs** (o núcleo travou). Para partir do mesmo
  ponto em ROMs diferentes, copie a RAM (`md.write`) e deixe a pilha.
- **Trapaça de RAM no lugar de jogar**: vitória forçada pelo mesmo caminho do
  jogo (objetivos cumpridos + estado de encerramento), game over idem, senha
  digitada pela interface, teletransporte para as bordas do mapa. Cobre
  transições que um robô não alcançaria jogando.
- **Bateria que funcionou** (`projetos/urban-strike/testes/`): funcional 1P/2P,
  1P x original em todas as fases, transições, bordas, resistência longa com
  sentinelas e cadeia de sprites, caos desde o boot (metade das sementes já
  dentro do modo testado, senão o caos nunca chega lá). Use como modelo.
- **Detector de travamento olha o laço principal, não só o VBlank.** A CPU pode
  sair dos trilhos com a interrupção ainda contando quadros. Use algo que só o
  laço principal atualiza (no Urban Strike, `v_miraQuadro` em voo).
- **Crash que não se reproduz: ponha uma tela de diagnóstico.** Jogos com
  vetores de exceção vazios ($FFFFFFFF) param sem rastro; stubs nos vetores
  livres mostrando vetor, PC, registradores e pilha transformam o relato do
  jogador numa foto com a instrução culpada. Preserve vetores com código e a
  compensação de soma.
- **mdtrace**: dois eventos do mesmo botão no `--input` apagavam um ao outro
  (corrigido). Desconfie da ferramenta quando um caminho óbvio não acontece.

- **"Parada" igual em todas as velocidades pode ser travamento, não espera.** No Landstalker, 496 quadros sem volta do laço
  pareciam uma cena; era uma exceção que o jogo só grava na RAM. Todo medidor confere a exceção antes de classificar.
- **Disassembly que remonta byte a byte não garante a variante expandida.** A de 4 MB do Landstalker tinha a SRAM protegida
  contra escrita e tabelas em endereço ímpar. Prove save e troca de sala antes de construir em cima.

## Processo com quem pede o mod

- Ele decide por rodadas de perguntas até dizer "comece"; a especificação
  fechada vira resumo para confirmar antes de codar.
- Antes de afirmar algo sobre o jogo para ele (estrutura de fases, o que é
  "missão"), confira nos dados: ele conhece o jogo como jogador, e a estrutura
  interna pode diferir (os trechos a pé são "campanhas" internas, para ele são
  parte da missão).
- Trabalho autônomo enquanto ele está fora: testes por RAM e números, sem gerar
  imagem ou vídeo.

## Widescreen (núcleo Genesis Plus GX Wide)

- O núcleo só mostra o que já está no plano e na tabela de sprites. Primeiro ache a
  janela de terreno que o jogo mantém (origem + 512 px) e centre a câmera nela; no Urban
  Strike bastou deslocar os limites.
- A camada de janela (regs. 17/18) é desenhada diferente: use reg. 17 = 0 e janela
  horizontal. Ela começa 8 px antes dos 320.
- Telas fixas: meça as laterais (40 px) por cor em vez de olhar tela por tela; sobram
  poucas (gráfico pré-carregado fora da tela, cor de fundo que não é preta).
- Teste de regressão "igual ao original" precisa de uma montagem sem o widescreen.

## Save no meio da fase (SRAM)

- **Restaurar a RAM inteira funciona** se o jogo já está na mesma fase e no mesmo ponto
  do laço principal, e se há uma rotina que redesenha tudo: a volta da pausa. Prove antes
  de escrever assembly: `md.write` da RAM noutro processo, pausa, e compare tela e RAM.
- **ROM acima de 2 MiB:** SRAM em `$300000`, não em `$200000`. Teste com uma ROM mínima
  nos dois núcleos.
- `md.load_sram(dados)` (antes do 1º `run`) simula ligar o console com um save;
  `md.sram()` devolve só até o último byte diferente de $FF.
- **Variável nova na RAM do mod quebra as sentinelas** dos testes: elas começam em
  `v_fimSave`, o fim da área usada.
- **Script que edita arquivo: calcule o texto antes de abrir para gravar.**
  `open(p, "w").write(f(...))` zera o arquivo se `f` falhar; aconteceu com o `NOTAS.md`,
  que não está no git.

## Redesenhar tela do jogo pode vazar VRAM

A rotina de imagem do Urban Strike reserva tiles a cada chamada. O mod a chamava uma
segunda vez e o menu só soltava uma: a tela seguinte ficava sem espaço e o jogo, preto.
Ao chamar rotina gráfica do jogo, comparar o contador de tiles livres antes e depois.
O teste de caos passava com "0 amostras em voo": zero amostra é falha, não aprovação.

## Mudar o equilíbrio do jogo expõe defeitos dele

Dobrar a cadência de tiro fez aparecer um travamento que já existia no Urban Strike
(pausar na explosão do helicóptero). Depois de mudar cadência, velocidade ou número de
objetos, rodar várias sementes longas ao acaso, não só as que os testes já usavam: a
falha "não achei carga" do teste do guincho parecia só azar, e foi ao procurar outra
semente que o travamento apareceu.

## Teletransporte em teste: esperar a câmera parar

No Urban Strike a câmera leva até ~20 s para assentar depois de mudar a posição do helicóptero, e no caminho carrega e
descarrega áreas. Memória, objetos e atraso medidos antes disso são de outro lugar. E "o contador do VBlank parou" também
acontece em carregamento: deixar rodar mais 300 quadros antes de chamar de travamento.
Parada não basta: com o helicóptero ainda no convés da fragata (estado 6) a câmera fica alguns segundos presa num canto
do mapa antes de vir. Espere ela parar **e** estar perto do alvo (05/12/2026).

## Mais inimigos: carregar só o que está perto da tela

Cabe pouco a mais se tudo fica na memória num raio grande. Procurar como o jogo já tira e devolve objetos (aqui, ao
trocar de pedaço do mapa) e usar o mesmo num raio menor rendeu mais que cortar inimigos. Efeito colateral: o heap fica
cheio de lixo e o save comprimido cresce; zerar a memória livre antes de comprimir. Orçamento por medição, não por conta.

## Teste que procura um estado jogando ao acaso quebra a cada mudança

O `teste_guincho` achava uma carga com sementes fixas; a mira do P2 mudou de limite,
as partidas tomaram outro rumo e ele falhou sem haver defeito. Use o acaso uma vez
para descobrir **onde** o estado acontece e, no teste, leve o jogo direto até lá
pela RAM (de vários minutos para 1 s).

## Defeito que só acontece com o jogador: capturar a RAM do emulador dele

Com o jogo aberto (mesmo pausado), dá para ler a memória do núcleo no processo do RetroArch, achar a RAM do 68000 e gravá-la
na bancada (`md.write`, até a RAM do mod) na mesma fase. O mapa corrompido do NEW+, que horas de tentativa não reproduziam,
apareceu em segundos; depois foi só tirar um item por vez das listas do jogo até o defeito sumir.

Ao copiar um registro do jogo para outro lugar da ROM, ver se algum código lê **antes** dele (deslocamento negativo).

## Contador de vblank não mede lentidão (Urban Strike, 05/12/2026)

Para medir lentidão, use um contador do laço principal do jogo, não o de vblank: o de vblank
sobe 60 por segundo mesmo com o jogo a 30. Ache-o comparando dois trechos da RAM a 60 quadros
de distância, parado e em combate: o do laço sobe 60 quando o jogo está leve e menos quando pesa.
E estado forçado na RAM logo na entrada de uma fase (fim de missão, por exemplo) pode ser desfeito
pela inicialização: espere a fase começar antes de escrever.

## mdtest: opção de núcleo que não foi pedida (05/12/2026)

O Genesis Plus GX Wide lê `value` da variável mesmo quando o frontend responde False. O `mdtest`
deixava o valor da pergunta anterior: com `overclock = 400`, a opção seguinte (colunas extras)
também virava 400 e a tela saía com 1472 px. Corrigido (`value = None` quando a opção não
existe). Toda opção de núcleo passada ao `MD` antes disso pode ter vazado para outras.

Teste com quadro fixo ("no quadro 1560 o N ainda não apareceu") quebra com overclock: o jogo
faz mais por quadro. Espere o estado do jogo (contador de passo, flag), não o número do quadro.

Mapa de altura não é o desenho: na Baja o "chão" (altura 0) inclui a parede e as pernas das
plataformas, e inimigo sorteado ali aparece na água ou na lateral. Para pôr gente "em cima" de
alguma coisa, tire a máscara da própria tela (cor do piso, mundo = tela + câmera) e confira por
teste. Ao teleportar o helicóptero para fotografar, a câmera passa do ponto e volta: espere ela
ficar parada (vários quadros com o mesmo valor) antes do print; ver `gerar_conves.py`.

## Overclock do núcleo só pega depois de ~100 quadros (Zero Tolerance, 11/12/2026)

O Genesis Plus GX atrasa o overclock depois do boot e do `load_state`: a 400% os primeiros ~80
quadros depois de carregar um estado saíram idênticos aos de 100%. Medição de velocidade com
`opcoes={"..._overclock": ...}` só vale depois de rodar uns 150-300 quadros.

## Estado do mdtest no MAME: copiar a RAM inteira (Zero Tolerance, 11/12/2026)

Quando o `mdtrace` não chega a uma situação (o inimigo não nascia pelo caminho de entrada do
MAME, nem com teletransporte), copie a RAM do estado do mdtest para o MAME: `--escreve` com
todas as palavras de $FF0000 até abaixo da pilha, num quadro em que o jogo já está na mesma fase,
chamando `mdtrace.main([...])` do Python (a linha de comando do Windows não comporta 28 mil
escritas). Daí `--watch` e `--trace` mostram o código. Para saber qual chamada do laço faz o
quê sem PC no mdtest: ROM de teste com uma máscara na RAM que pula cada `jsr` escolhido.

## Desvio de teste que lê a RAM: a RAM não começa em zero (05/12/2026)

Um `ifdef NP_TESTE` que trocava o efeito por um endereço lido de `$FFFF18` "se não fosse zero" derrubou o jogo com erro de
endereço no primeiro uso: ali o jogo deixa `$FFFFFFFF`. No teste parecia que o laço tinha travado. Antes de chamar de
travamento, leia o vetor e o quadro de exceção (`$FFFF00` e a pilha salva em `$FF0000+60` pelo `Diag`): o PC e o endereço
acessado apontam a instrução na hora. Desvio de teste só com valor que o próprio teste grava, e tirado depois.

## Sprite ou efeito de outra fase: os tiles dele não estão carregados (05/12/2026)

No Urban Strike cada fase carrega na VRAM só os sprites dela. Escolhi como "poeira" um efeito que, testado na Hawaii,
parecia uma coluna bege; era a animação de morte do soldado a pé da Main Rig, e na Baja apareceu como soldado gigante
morrendo. Antes de usar um objeto ou efeito do jogo, ache onde o próprio jogo o usa (referências ao endereço) e confira que
é da mesma fase; e teste o visual **na fase em que o jogador vai vê-lo**, com uma imagem grande o bastante para reconhecer.
Pelo mesmo motivo, posição de objeto do jogo "ao lado do prédio" se mede na tela: o retângulo guardado no registro não é
o desenho.

## Foto da tela larga: somar os 40 px da esquerda (05/12/2026)

No núcleo wide a tela tem 400 px e começa 40 px antes da câmera: tela X = mundo X − v_camX + 40. Marcar retângulos ou
posições numa foto sem esses 40 leva a conclusões erradas sobre onde as coisas estão desenhadas (no Urban Strike, a
ruína parecia estar na metade direita do prédio, e os soldados de reforço foram para fora da cratera). Antes de tirar
conclusão de uma foto marcada, conferir a marca num objeto conhecido (o próprio helicóptero).

## Cópia de valor do jogo: mudar todas, não só a que se vê (05/12/2026)

O jogo pode guardar o mesmo número em dois lugares e usar cada um para uma coisa. No Urban Strike a vida do objeto
(`$2C`) aceita ou recusa o tiro, mas a morte se decide pela vida do slot (`$C`). O mod baixava só a do objeto: depois
de metade do dano o objeto ficava em 0, recusava os tiros, e o helicóptero não morria nunca. Ao mudar um valor do jogo,
procurar quem mais o lê (watch de leitura no `mdtrace`, ou a rotina inteira até a morte) e testar o efeito final
(o inimigo morre), não só o número escrito.

## Custo antes de implementar: perfilador e simulação (11/12/2026)

Para saber quanto uma rotina pesa sem debugger: gancho em volta do `jsr` que lê o HV counter
(`$C00008`, byte alto = linha) e o contador de VBlank do jogo, e soma as linhas numa variável
de RAM; o `mdtest` lê a soma. Linhas desde o VBlank: `v - $E0` se `v >= $E0`, senão `v + 38`
(NTSC). Cuidado: o tempo medido inclui esperas do próprio jogo (no Zero Tolerance o desenhista
espera o DMA), então compare a 100%, onde a CPU é o gargalo.
Para prever o custo de uma mudança grande (vista 3D mais larga), simule antes: queime CPU na
proporção do trabalho extra (`subq.l`/`bpl.s` = 18 ciclos por volta; o overclock acelera a
queima igual ao jogo) e alongue o DMA ao tamanho novo (destino sobrando estraga a VRAM, mas o
tempo sai certo). Mediu em meia hora o que a implementação levaria dias para mostrar.
Em H40 cabem ~7,6 KB de DMA por VBlank; passar disso custa um VBlank inteiro por quadro.

## Alargar um raycaster e dar ritmo fixo ao jogador (Zero Tolerance, 11/12/2026)

- **Defeito só na tela, RAM certa: olhe o DMA.** Uma faixa vazia na vista larga tinha o
  framebuffer certo na RAM; o sinal "quadro largo" era apagado pela parte 2 do DMA de um quadro
  antes da parte 1 do seguinte. Sinal que vale para um DMA em várias partes: copiar na primeira
  parte e as outras lerem a cópia.
- **Ache todos os pontos de uma constante de tela pelo padrão de código**, não só por
  referência a RAM: projeção = `divs` seguido de `addi.w #$40` (meia largura); desenhista de
  sprite = `lea` da base do framebuffer menos 4; leitores do centro do z-buffer = endereço do
  meio da tabela. Um grep na disassembly linear da ROM inteira acha todos de uma vez; a
  cobertura diz quais rodam.
- **Comando de VDP constante se acha por grep**: escrita em VRAM endereço A = `$4000_0000 |
  (A&$3FFF)<<16 | A>>14`; um intervalo do plano vira um padrão como `#$4[2-7]xx0003`.
- **Regravar o mapa de tiles a cada quadro custa caro**; uma ou duas sentinelas lidas da VRAM
  dizem se o jogo redesenhou o painel e só então regravar.
- **Rodar a lógica do jogador N vezes por quadro**: nos passos extras, "botão do quadro
  anterior" = "botão de agora" (senão um toque vale N vezes); em quadro sem passo, guardar os
  botões novos para o próximo passo. Na demo gravada, 1 passo por quadro. Deixar uma variável
  de RAM que força 1 passo por quadro para os testes que comparam com a ROM original passo a
  passo.
- **Entrar no jogo nos testes por estado (vida cheia, jogador criado)**, não pela taxa de um
  contador de animação: qualquer mudança de velocidade do mod quebra o segundo jeito.
- **Gancho nunca cobre um desvio condicional com `hook` (jsr).** O `jsr` no lugar de
  `cmpi` + `blt` apaga o `blt`: o que vinha depois (um `rts`) passa a rodar sempre, e o
  desenhista de sprites inteiro sumiu sem nenhum teste notar. Se o trecho coberto tem `bcc`,
  use `hookjmp` e refaça o desvio no destino; confira também a instrução logo depois do trecho
  (o `sub` que só rodava no caminho do desvio). E todo efeito visível precisa de um contador
  ou de uma checagem no teste: "o código roda" não aparece em RAM nenhuma por si.
- **Morte para a lógica de propósito**: teste de "não travou" só conta parada com vida > 0.

## Tela com mais sprites do que o motor do jogo aguenta (The Immortal, 12/12/2026)

O inventário de 10 figuras passava do limite de uma passada da fila de sprites (425 tiles) e do
buffer de sprites (488). Em vez de mexer no motor: pôr as figuras na fila uma linha por vez,
copiar os tiles para VRAM que está livre **naquela tela** (o fundo, porque a limpeza da vista
zera a tabela de tiles e tudo é reenviado ao sair) e guardar as entradas prontas; a cada quadro
o jogo monta só o que muda e as entradas fixas entram encadeadas no fim da tabela (até 80).
Antes, confira quem zera e quem reenvia a VRAM que vai usar emprestada.

Sub-rotina auxiliar nova guarda os registradores que usa: um `InvCalcPag` que usava d1 de
rascunho apagou o slot calculado por quem chamou, e o cursor caía no último item da página.
Teste que lê a tela depois de um passo espera um contador de "tela mandada", não alguns quadros:
a troca de página escurece e redesenha por vários quadros.

## Dica de botão (QTE): validar com um jogador simulado, não com a teoria (The Immortal, 12/12/2026)

Para saber se uma dica dá tempo, meça o prazo de verdade por savestate: a cada aviso, esperar d
quadros sem nada e então apertar; o maior d que ainda funciona é o prazo. Reação humana a um sinal
visual ~15 quadros (250 ms): abaixo de ~20 quadros de prazo, a dica tem de nascer antes (num estado
anterior do inimigo que já decide o golpe), senão é enfeite. No The Immortal o golpe "direto" dava
4-10 quadros a partir do aviso, mas vinha sempre depois da recuperação, com o lado fixo pela pose:
avisar no início da recuperação deu 22-46.

A conta de "ataque seguro" copiada do roteiro de teste do mod base era conservadora (nunca mostrava
"A"); a conta "teórica" somando o armado do inimigo errava 5 de 20 porque o jogo **ignora a estocada
no movimento 5** (`$11D06`) e só a aceita no 9. Só o teste com o jogador que obedece à dica depois de
N quadros (`teste_dicas.py`, 15/20/30 quadros, e com `MD_OC=400`) achou isso. Classifique os casos
em que obedecer não podia dar certo (o personagem estava no meio de um golpe próprio, o golpe dele
já em curso pegou o inimigo) separados das falhas da dica.

Desenhar a dica no plano em vez de sprite evita mexer na fila de sprites que o jogo refaz a cada
passo; escreva só quando a dica ou a fase do pisca mudar, com interrupções desligadas. Tiles fixos
cabem nas linhas do nametable que nunca aparecem (plano 128×32: linhas 29-31 com vscroll ≤ 7).
Antes de usar uma paleta, confira a CRAM naquela tela: a do inimigo muda por luta, a da moldura não.

## Mod por cima de outro mod: conferir as melhorias dele com os testes dele (The Immortal, 12/12/2026)

Quando a base é a ROM de outro mod, "implementar as melhorias dele" vira **conferir que o nosso
patch não as quebrou**. O caminho mais curto foi portar os testes do autor para a nossa ponte, não
escrever do zero: trocar a classe de jogo dele (`play.Game`) pela nossa **antes** de importar o
teste (`play.Game = Jogo`) deixou o `retry_test.py` dele rodar sem mudar uma linha. Compare sempre
três ROMs no mesmo caso: a nossa, a base (deve dar igual) e a original (deve dar diferente onde a
melhoria age). Falha que acontece igual na base é do teste, não regressão.

- Um caso por processo quando o caso precisa de SRAM própria (o núcleo só carrega a SRAM antes do
  primeiro quadro); em paralelo, ~40 casos em ~20 s.
- O sinal de "ocupado" do harness dele (`busy()`: prazo do laço atrasado) não pega esperas que
  renovam o prazo (digitação, a espera nova da morte). Procure um contador do que se quer medir:
  rodar a mensagem por savestate e buscar na RAM o byte que muda uma vez por letra.
- Flags de um quadro só (`FF1073` no The Immortal ficou 3 quadros) somem entre dois `until`:
  espere o efeito (flag de Game Over apagada, laço andando), não a flag.
- Medida de tempo só a 100% de CPU: com overclock a própria base falha (a original luta 3x mais
  rápido). Crash e lentidão com overclock ficam no teste de velocidade.
- Evento que depende da sorte (a sombra que ataca em metade das vezes): savestate na entrada da
  sala e esperar N, N+3... passos até acontecer, com N diferente em cada processo.

## Widescreen sem moldura nas laterais: conferir a borda dos sprites (The Immortal, 13/12/2026)

Enquanto a moldura (plano B, prioridade alta) cobria as bordas, ela escondia o que o jogo faz com
sprites além da vista. Com a vista na tela inteira (400 px), duas coisas podem aparecer: o X de
sprite tem só 9 bits (no núcleo Wide, x na tela = X - 88), então um objeto uns 80 px além de uma
borda dá a volta e surge na outra; e um sprite com X = 0 esconde os sprites seguintes da linha.
Não precisa de engenharia reversa da rotina de sprites para saber: leia a lista de sprites que o
jogo monta na RAM (no The Immortal, `FF8D54`) a cada quadro de todas as fases e confira o menor e
o maior X. Lá deu 94-500, porque o jogo só lista objetos perto da vista; a conferência ficou no
teste de widescreen, para pegar uma regressão.

O scroll fino do plano também aparece: com hscroll de 1-8 px, a coluna seguinte do plano entra
na borda; mande uma coluna a mais do que a tela mostra. E posições fixas desenhadas em cima da
vista (dicas, barras) devem sair de uma fórmula da largura, não de números soltos, para mudar a
largura não deixar uma encostada na outra.

## QTE de um toque: juntar toques no vblank e forçar o controle só na lógica (The Immortal, 13/12/2026)

Queixa de quem jogou: a dica de esquiva ficava muito tempo na tela e mesmo assim ele errava a hora,
e a do ataque sumia rápido demais. As duas vinham da mesma conta: a dica acendia assim que o
golpe era previsível (até 0,8 s antes) e o ataque só aparecia enquanto ainda dava tempo de reagir,
o que nos inimigos normais durava ~9 quadros. A saída foi QTE de jogo moderno: a dica acende só na
janela em que um toque funciona, e o toque basta (o mod segura a esquiva ou guarda o ataque).

- **Toque mais curto que o passo da lógica:** o jogo lê o controle uma vez por passo (6 quadros),
  então um toque de 2-4 quadros some. Junte os toques **no vblank**, depois do jogo ler o controle
  (no The Immortal, gancho em `$14DAA`): o que desceu (`novo = pad & ~anterior`) e as combinações
  vistas, com OR, zerados a cada passo.
- **Controle forçado:** troque a rotina que todo mundo usa para ler o controle (`$14E06`) por uma
  que devolve o valor forçado só enquanto uma variável estiver ligada, e ligue a variável só em
  volta da chamada da lógica da luta. Menus, inventário e o vblank continuam vendo o controle de verdade.
- **Botão de borda (A apertado agora):** o jogo guarda um "já estava apertado" que só zera quando
  lê o botão solto. Ao soltar a estocada guardada, force só aquele botão (sem direção, que mudaria
  o golpe) e confira que nos passos antes o forçado não tinha A.
- **Soltar a trava:** não solte no mesmo passo em que aceitou o toque (o inimigo pode ter acabado
  de passar do golpe para a recuperação); solte quando o golpe sai (5→6), quando o inimigo é
  interrompido ou golpeia do outro lado, e por tempo, por segurança.
- **"Ok" fixo e a dica seguinte:** qualquer dica nova tem de poder apagar o "ok". Primeiro o ok
  comia a janela do contra-ataque; depois, nos inimigos mais rápidos, escondia a esquiva do golpe
  direto que vem logo depois da recuperação (dica nascia 11 quadros antes do golpe, golpe levado,
  mago cambaleando, segundo golpe levado). Só apareceu forçando lutas com a lentidão mínima.
- **Golpe que puxa golpe:** depois de levar um golpe o personagem fica alguns passos sem poder
  agir; se a dica espera ele ficar livre, ela nasce tarde e o golpe seguinte também entra. Mostre a
  dica (e aceite o toque) já durante o cambaleio. E quando os golpes vêm colados, alternando de
  lado, deixe tocar o seguinte durante o atual (fila).
- **Lutas forçadas por RAM, com dificuldade gravada:** a rota só passa por algumas salas; os
  defeitos de tempo apareceram ao forçar cada tipo de inimigo com a lentidão mínima e reação de
  20-25 quadros (333-417 ms), não com a reação de 15 que a rota usava.
- **Teste:** o jogador simulado por dica (savestate a cada dica nova, na rota) mede a dica isolada,
  mas a rota ataca sozinha e quase nunca deixa o "A" aparecer. Acrescente um jogador que **só**
  obedece às dicas da primeira à última, a luta inteira, e conte lutas vencidas, golpes dados e
  levados e a folga de cada dica ao acender. Na rota, a passada por dica viu 16 "A" na v0.7; o
  jogador só de dicas viu 165 na v0.8, vencendo as 18 lutas.

## Controle invertido do The Immortal (v0.9): traduzir as rotas, medir a sorte da rota

- **Mudou o controle, traduza a entrada dos testes antigos em vez de reescrevê-los.** As rotas do
  mod base lutam com o controle original; um tradutor no `step` da ponte (`immortal_md.traduz_luta`),
  ligado só quando a ROM tem uma marca na RAM (`V_DINV` = 'DI') e a luta está de pé, fez todas as
  rotas passarem sem tocar nelas. Os jogadores novos passam `cru=True`.
- **Antes de chamar de regressão uma morte do teste de rota, empurre o tempo da base.** No
  `teste_retry` a v0.9 "regrediu" 3 entradas da fase 5; a base morria nas mesmas entradas com 20-60
  quadros de espera depois de cada luta. Lutas que acabam em outro quadro mudam veneno e criaturas.
  Instrumentar vida por quadro (quem tira e quando) separa isso de defeito em minutos.
- **Dica que só dá para ver por uma fração de segundo vira ação automática.** O "A" da estocada
  cabia em poucas aberturas e acendia por ~0,3 s; virou estocada automática nas mesmas aberturas.
- **Critério "igual à base ±5%" reprova melhoria.** Use desigualdade no sentido que importa (não
  mais lento), não distância.

## Vidas infinitas (The Immortal v0.11): ache o desconto, não o teste

- **Para vida/continue infinito, tire a instrução que desconta, não o teste que lê o contador.**
  No The Immortal o `subi.b #1` em `$81E8` virou `nop`: o contador fica no valor inicial e todo
  o resto (Game Over pelo contador, "Try again" que o repõe) segue funcionando sem mudança.
- **Veja se o caminho da morte também serve para outra coisa antes de mudar.** A fase 8 pula as
  tentativas porque o fim do jogo passa pelo mesmo código de morte; mexer ali quebraria o final.
- **Teste que compara com a base campo a campo quebra quando a mudança é de propósito.** Tire o
  campo mudado da comparação e confira o valor novo à parte, em vez de apagar a conferência.
- **Para saber se uma falha antiga é sua, rode a versão anterior junto** (cópia do aparelho de teste):
  mesmos quadros nas mesmas falhas = não foi a mudança.


## Bugs relatados de memória (The Immortal v0.12)

- **Relato de jogador é pista, não endereço.** "Usei a note e deu Game Over" era o amuleto: a
  rota mostrou que a note só mostra texto. O caminho certo foi achar quem liga o Game Over
  (`move.b #1,($D72,a4)` em `$1261E`), procurar os `jsr` para ele (`4EAE A61E`, a6 = `$18000`)
  e ler a pergunta de cada chamador pela tabela de mensagens (`$1684`/`$177E`). Só dois:
  a morte sem tentativas e "Read the runes here?" SIM. Vida infinita que esquece um Game Over
  direto parece bug para quem joga.
- **Dica que acende para um evento que outra automação vai cancelar é dica falsa.** A seta do
  golpe seguinte era mostrada sem saber que o contra-ataque automático ia interromper esse
  golpe. Teste por savestate: em cada dica, um ramo sem apertar nada; a dica é verdadeira se
  esse ramo leva o golpe. 31 falsas em 492 na v0.11, 0 depois de reaproveitar a mesma conta do
  contra-ataque (`ContraCalc`) na decisão da dica.
- **Texto que espera botão: o critério de "diálogo" não é o modo de digitação.** No The Immortal
  `$948` (texto letra a letra) é 0 em falas importantes; o que separa diálogo de tela de sistema
  é o endereço do texto (`FF0600`): falas da luta, certificado, título e "Prepare" ficam juntos
  no fim da tabela. Contar páginas pelo contador de linha engana: '[' zera o contador antes de
  esperar; a página nova é a 1ª letra depois de zerar.
- **Toque que corta a fila de pausas do fim da página tem de valer como o toque da página**, senão
  o jogador aperta duas vezes. Marcar só quando o toque veio durante a pausa (o "skip" do mod base
  também acende com toque na digitação, e aí a página ainda tem de esperar).
- **Ao fazer o jogo esperar o jogador, as rotas de teste que "esperam passar" travam.** Na ponte,
  `end_of_level`/`end_of_game` tocam A quando um diálogo fica parado 30 quadros, só nas ROMs com a
  espera (marca nos bytes do hook). Nas outras nada muda, e o teste da base segue comparável.
- **Falha antiga atribuída a tempo: prove com duas perturbações na base.** Morte deslocada ±20-60
  quadros e espera de 20-60 quadros depois das lutas; se a base cai com alguma, a entrada é sorte
  da rota. O `teste_retry` faz isso sozinho para cada falha suspeita.
- **Correção visual de outro mod que RAM não mostra: confira no código.** As telas da mod e da base
  andam com tempos de desenho diferentes e a comparação de pixels vira ruído. Bytes iguais no bloco
  dele e nas tabelas, e só geometria (com a origem em múltiplos de 8) na rotina compartilhada, é
  prova mais firme que foto.

## Antes de mapear um jogo, procure a disassembly pública (X-Men 2, 14/12/2026)

- O X-Men 2 tinha uma disassembly completa (MIT) com todas as funções nomeadas e o mapa de RAM, e um
  port de PC que documentou widescreen e 2P a 60. Importar os nomes no Ghidra (`funcao ADDR Nome` em
  lote) e somar as entradas de função à cobertura do `semear` poupou dias. Mesmo assim conferir cada
  endereço no `mdtest` antes de pôr no NOTAS.
- **Jogo compilado com A5 fixo** (MPW C): globais são `-d(a5)`, e ponteiros guardados têm sinal
  (`$FFFFEAA8`). Passar `$00FFEAA8` a uma rotina do jogo que compara ponteiros fez o P1 virar P2.
- **RAM "livre" de outro patch não é livre**: `$FFD030`, usada como flag pelo IPS do BillyTime, valia
  $0330 no boot; o gancho que confiava nela trocou de personagem com lixo e travou. Gancho de
  experimento só com marca mágica gravada pelo teste.
- **Contador de quadro da fase sobrevive à troca de cena**: logo depois de mudar a cena ele ainda tem o
  valor da fase anterior. Esperar ele zerar e voltar a subir (`xm2.esperar_fase`), senão o teste
  "começa" a fase antes de ela carregar. E o último START da seleção pausava a fase seguinte.

## Glitch só em overclock: corrida entre o laço e a V-int (X-Men 2, 14/12/2026)

Jogo que espera o VBlank lendo o bit VB do status da VDP (`and.w ($C00004),d0` em laço), e não uma flag
que a V-int liga, volta antes de a interrupção ser aceita. Se a V-int manda a tabela de sprites ou a fila
de DMA, o laço já começou a reescrevê-las: sprites cortados por um quadro. A 100% a janela é curta demais
para dar defeito; com CPU Speed alto cabem mais instruções nela (no X-Men 2: 100-300% limpos, 400% metade
das telas, 500% quase todas). Correção: depois do bit, esperar a flag que o trabalho da V-int liga.
Como achar: estado salvo a 100%, a mesma entrada **indexada pela passada da lógica** (não pelo quadro) em
cada CPU Speed, e comparar RAM, tela, VRAM e CRAM passada a passada (`x-men-2/testes/caca_overclock.py`).
RAM igual com VRAM ou tela diferente = escrita na VDP que depende do tempo. Compare de 300% para cima:
a 100-200% um quadro lento já muda a lógica de qualquer jogo.

## Medir ajuste de equilíbrio: a variável que o jogo passa, não o efeito no inimigo (X-Men 2, 14/12/2026)

Para medir "dano por golpe" tentei prender um inimigo na frente do herói escrevendo a posição: o voador volta à
rota dele (a posição vem de uma base + onda), e escrever a caixa de colisão também não fez o golpe do Beast
pegar. O que funcionou: achar onde o jogo guarda a força do golpe atual (no X-Men 2, `obj+$70`, que a rotina
de ataque passa ao `TakeDamage`) e ler isso; o golpe real num inimigo fica como conferência quando der.
Teletransporte de jogador parado no chão é desfeito no quadro seguinte (posição presa ao segmento do chão):
pular antes e escrever no ar. Objetos e coleta só existem perto da câmera: levar a câmera junto.


## Poder que atravessa parede: mapa de blocos não é a colisão (X-Men 2, 14/12/2026)

No X-Men 2 a colisão é por segmentos; o bit "sólido" do bloco do mapa só para projéteis e marca o desenho. Um
"piso" sólido no mapa pode não ter segmento (o herói cai através dele) e vice-versa. Para "ficou preso dentro da
parede" use o que se vê (bloco sólido no meio do corpo, por alguns quadros seguidos) e deixe a colisão com o
jogo, que já tem rede própria (o resolvedor devolve o jogador ao último ponto livre quando não consegue
resolver). Para o teste, ache os lugares pelo mapa (parede de 1 bloco com chão dos dois lados) e meça antes no
original. E leia a tabela inteira de dados do poder: havia 11 registros de raio, não os 10 que a rotina compara.


## Um build para 4:3 e Wide: detectar o núcleo pela colisão de sprites (X-Men 2, 14/12/2026)

Dá para a ROM saber se roda no Genesis Plus GX Wide: dois sprites sobrepostos em X de hardware 460 (fora
dos 320, dentro dos 400) só são desenhados no Wide, e a VDP só liga o bit 5 (colisão) do status quando
desenha. Faça uma sonda de controle em X 40 (fora das duas telas): o MAME conta colisão fora da tela, e sem
ela ele "vira" Wide. Rode no boot, com a tela ligada e interrupções desligadas, por 3 quadros. Com a margem
M numa variável de RAM, todo `cmpi #K` de largura vira `cmp (VAR).w` (mesmo tamanho) e M = 0 devolve o
original. O mesmo truque mede o núcleo: o Wide desenha 25 sprites por linha (o bit 6, excesso, liga com 26;
no normal com 21).
Teste de fase com X-Men sorteado não serve depois de mexer no boot: a sonda muda a ordem do sorteio e
outro herói pode não subir onde o anterior subia. Fixe o personagem no teste antes de culpar o patch.


## Física nova em jogo compilado: um gancho antes do estado (X-Men 2, 14/12/2026)

Para mexer no movimento do herói (coyote, buffer, dash, cancelar ataque) bastou um gancho na rotina de cada quadro
do jogador, logo antes de ela chamar o estado atual: ali dá para ler o controle, trocar o estado (`+$5C`) e zerar a
espera dele, e o estado do jogo roda no mesmo quadro. Antes de escrever, separe os quatro jeitos de o jogo ler o
controle: **segurado, apertado agora, solto agora e "latch"** (apertado e ainda seguro, limpo por quem usa). O pulo
lia o latch; a saída da aterrissagem forte lia o apertado. Ligar o bit no lugar errado não faz nada.
Use mecanismos do próprio jogo sempre que existirem: a invencibilidade do dash é o contador de invencibilidade pós-dano
(sem o bit de piscar), o pulo do coyote é a rotina de pulo da classe. E meça antes de "acrescentar": o pulo variável já
existia (gravidade maior com o botão solto), só fraco em um personagem.
Em 2P com passo duplo o controle é lido uma vez a cada 2 VBlanks: teste com apertos de 3 quadros, senão o aperto some.


## Tirar o "recarrega a fase" da morte mexe em tudo que contava com ele (X-Men 2, 15/12/2026)

Se no jogo original a morte do último recarrega a fase, muita coisa fica suja ao morrer porque o carregamento
limpa: câmera desligada, timer preso, jogador ainda ligado ao elevador, chefe que encerra a cena, portão que conta
morto como "já passou". Com um mod que revive no lugar, procure quem lê "não há ninguém vivo" e teste a morte em
cada fase e em cada arena, não só numa. Teste ao acaso (botões sorteados, mortes forçadas, e alarme para câmera
parada, jogador fora da vista e laço congelado) achou o que a leitura do código não tinha mostrado.
A suspeita de quem jogou descreve o que ele fez, não a causa: reproduza com e sem a ação antes de corrigir.

## Espera do VBlank em laço custa caro no emulador; STOP resolve, com cuidado (X-Men 2, 15/12/2026)

Com overclock, o emulador interpreta cada volta do laço que espera o VBlank. Trocar a espera por `STOP` cortou 29-44% do
tempo de emulação a 500%, com jogo idêntico. Cuidados:
- O Genesis Plus GX com overclock executa algumas instruções depois do `STOP`. Se uma delas mascarar a V-int, o jogo
  dorme para sempre. A primeira instrução depois do `STOP` deve abrir a máscara.
- Testar a condição com a máscara em 7 e deixar o `STOP` soltá-la: senão a V-int pode passar entre o teste e o sono.
- Só dormir com a V-int ligada na VDP e o gancho certo, e cair na espera antiga no resto.
- Comparar com a mesma fonte montada sem a mudança e com os mesmos endereços (`-D`), fora a pilha.
- Conferir o teste com uma ROM que trava de propósito. Falha que aparece também na ROM antiga pode ser do teste ou defeito
  antigo: medir no jogo original antes de escrever "é assim no original".

## Atalho que escreve numa variável do jogo tem de respeitar os limites que o jogo supõe (X-Men 2, 15/12/2026)

O mod adiantava o ponto de partida do desenho do mapa para perto da rolagem. O jogo original abria uma cena com lixo na
rolagem, sem efeito, porque a rotina limitava o desenho ao mapa. Com o ponto de partida já fora do mapa, esse limite ficou
negativo, o `dbra` deu a volta e a tela parou quase um minuto. Antes de gravar num estado do jogo, veja que faixa a rotina
seguinte supõe e prenda o valor a ela. E meça o original antes de concluir que o valor estranho é do mod: aqui o lixo era dos dois.

## Código novo no meio do laço muda as sobras de registrador (Landstalker, 16/12/2026)

Com o segundo jogador em campo, o teleporte travava: a rotina do efeito fazia `move.w d0,d1` e indexava uma tabela com `d1.l`. O
original funcionava porque o alto de `d1` calhava de ser zero. Gancho no laço principal deve preservar todos os registradores, mesmo
os que o jogo "não usa" depois. Para achar o ponto, pôr `bra *` (`60FE`) num rótulo por vez numa cópia da ROM, carregar o mesmo
savestate e ver quais são alcançados antes da exceção.

## Comparar original e mod quadro a quadro exige domar o sorteio (Landstalker, 16/12/2026)

O sorteio somava um registrador inteiro com sobra do código interrompido pela V-int, e 67 de 162 salas "mudavam" sem defeito nenhum. Anule
essa soma nas duas cópias e regrave a semente a cada quadro. Aí a comparação fica exata e mostra o que é real: aqui, uma câmera
que parava 2 px atrás quando uma cena travava o laço e um canto do mapa que perdia uma faixa.

## Segundo jogador: rotina do primeiro com outro registrador-base, e as globais trocadas (Landstalker, 16/12/2026)

Passar as rotinas do jogador para `a5` e trocar as poucas globais em volta do passo dá física idêntica sem duplicar código. O teste que prova:
os dois no mesmo lugar, com as mesmas entradas, têm de andar colados (397 salas, 85 mil passos, nenhuma diferença).

## RAM "livre" se prova no jogo inteiro, com a introdução e o final (Landstalker, 16/12/2026)

A sentinela passou em 270 salas, e mesmo assim a sala da introdução e a cena depois do chefe final enchiam a faixa com um valor fixo, por um laço que
começa num buffer 4 KB antes. A busca por símbolo não mostra isso. Procure laços de preenchimento e calcule onde cada um termina.

## Leitura própria do controle: feche as interrupções (Landstalker, 16/12/2026)

Se a V-int também lê o controle, ela pode mudar o TH entre a sua escrita e a sua leitura, e botão preso aparece como solto de vez em quando.

## Trocar rotina lenta por rápida: duas ROMs em lockstep, não revisão (Landstalker, 16/12/2026)

Deixe a antiga nos fontes atrás de uma chave, monte as duas ROMs e compare a RAM inteira e a imagem a cada quadro, em centenas de salas. Achou
comando de DMA com as palavras trocadas e registrador estragado que nenhum teste de jogo acusaria. Diferença que some ao mudar a CPU Speed é
defasagem de um quadro, não defeito: repita a sala em outra velocidade antes de investigar. Laço "cada um contra todos" rende mais
desenrolado (um trecho por entidade, entrando no meio conforme a quantidade): de ~75 para ~30 ciclos por par.

## Câmera suave em jogo isométrico: filtre na tela, não no mapa (Landstalker, 16/12/2026)

Suavizar os eixos A e B do mapa e arredondar cada um faz a tela tremer 1 px para o lado ao andar reto. Filtre x e y da tela, com fração, e
só então volte para A e B. Câmera em pixel ímpar quebra código do jogo que supõe posição par (aqui, o redesenho ao voltar do menu).

## MAME com a interface do mdtest: `ferramentas/mdmame.py` (Landstalker, 16/12/2026)

Os scripts de teste rodam nele quase sem mudança (`run`, `r8`, `w16`, `vram`), com dois controles de 6 botões e SRAM pronta; sem savestate. Use para
conferir o que o Genesis Plus GX perdoa: leitura do controle e dados ao VDP fora do VBlank.

## Tolerância de beirada sem aumentar o alcance (Landstalker, 16/12/2026)

Aceitar o pulo alguns quadros depois da borda faz o personagem pousar mais longe, o que abre atalhos no mapa. Comece o pulo atrasado no passo em
que ele já estaria e recupere a altura que falta aos poucos, até juntar-se à curva do pulo dado na borda: o ganho medido foi zero. Arme a janela só
no passo do próprio personagem; assim alçapão, empurrão e plataforma que some ficam de fora sem lista de exceções. Ponha as janelas em bytes na ROM:
zeradas numa cópia, dão a referência para o teste de "igual ao original".

## Revisar texto: ler a caixa da VRAM e comparar com a fonte (Landstalker, 17/12/2026)

Chamar a rotina de texto do jogo com cada mensagem e comparar os pixels da caixa com a fonte desenhada em Python custa 1 minuto para 98
mensagens e prova o que a conta de largura só supõe. Achou dois defeitos que ninguém procurava: a última letra que o texto acelerado não
mostrava quando a mensagem acaba sem prompt, e uma fala da original cortada no meio da palavra por causa do nome de quem fala.
Para sprite, "defeito" só vale com prova em outro quadro do mesmo sprite: de 124 quadros com furo de 1 pixel, só 4 passaram.

## Buffer de botão: mova o aperto dentro do anel de controle do próprio jogo (Beyond Oasis, 18/12/2026)

Quando o jogo guarda as últimas leituras do controle num anel e procura o botão só nas mais novas (com um contador que ele zera ao
começar uma ação), o buffer não precisa reimplementar golpe, pulo nem conversa: guarde onde caiu o aperto e, na passada em que o
personagem pode agir, mova o bit dele para a entrada mais nova (e ponha o contador em 1 se estiver zerado). O jogo age com as
checagens dele (falar com NPC, combo, especiais). Descarte o aperto quando o contador mostrar que o jogo já o consumiu, menos nos
estados de dano, onde o jogo zera o contador sem usar o botão. "Golpe mais cedo" por atalho de estado quebrou a guarda (B preso);
pular o 2º quadro da animação deu a mesma passada a menos sem mudar nada do resto.

## Save em qualquer lugar: teste salvando pelo menu, com reset, sala por sala (Beyond Oasis, 18/12/2026)

Salve como o jogador (abrir o menu, SAVE, confirmar), dê reset, carregue pela abertura e compare com o **buffer que o jogo
gravou na hora** (não com a RAM antes de abrir o menu: correnteza e inimigos mexem no Ali nesses quadros), lido logo na
primeira passada depois da carga. Flags que a sala refaz ao nascer (inimigos da sala, gatilhos, avisos) mudam sozinhas:
ache quem as zera na entrada de sala e tire só essas da comparação. Antes de liberar, leia o que a carga refaz: aqui ela
sempre volta à posição salva, e a única sala ruim foi uma que rola sozinha. Procure também o que o jogo original já tem
escondido: o MODE + B do Beyond Oasis já trocava a arma, e itens CALL já chamavam espírito sem fonte.

## Código de apoio aos testes fora da ROM de entrega (Beyond Oasis, 18/12/2026)
Teleporte, mensagem pela RAM e medições ficam em `ifdef TESTE` (ou `MEDE`); a ROM de entrega é o build canônico. O
`mdpatch` monta a de teste sozinho com `[testes] defs = TESTE=1` e `saida = build/teste.bin` no `projeto.ini`, e o `bps =`
só sai do build canônico (sem `-o` nem `-D`): build de comparação não sobrescreve mais o patch publicado. Os builds de
comparação dentro dos testes passam `-D TESTE=1` também.

## Defeito do patch de terceiros: meça na base pura antes de culpar o mod (Beyond Oasis, 18/12/2026)
A sala `$0701` mostrava 23 células velhas no plano. Montar a mesma fonte com todas as seções desligadas (`SEM_*`) sobre a base
de terceiros e sobre a original separou na hora: 0 no original, 23 no Extended puro (até no núcleo normal). A causa estava numa
rotina que o Extended não tocou, mas que dependia do que ele alargou. Ver o item "Redesenho de bloco por evento" no
`widescreen-e-otimizacao.md`.

## Tela de título com fonte do jogo no plano: crédito sem tile novo (Beyond Oasis, 18/12/2026)
Se o título escreve texto no plano com uma rotina (A6 texto, D5 comando da VDP), um gancho logo depois dela escreve as
linhas de crédito com a mesma rotina e a mesma fonte; só o "PLUS" grande precisa de tiles próprios (desenhados num gerador,
com o degradê das cores do logotipo, em tiles zerados no título). Teste: ler o plano A e os tiles da VRAM no título, a
100/400/500% (o título chega em quadros diferentes: aperte START até ele aparecer, não por número de quadro).

## Jogada longa até o final: só os gatilhos pela RAM, e compare os tropeços com o original (Castle of Illusion, 18/12/2026)
Para atravessar o jogo inteiro num processo, grave só o gatilho (saída do ato, chefe vencido) e deixe o jogo fazer placar,
corredor e carga. O último chefe é exceção: o "chefe vencido" genérico leva ao corredor de uma rodada que não existe e ao
reset, **também no original**; use o que o objeto do chefe grava (no CI, modo `$2C` em `$10ECA`). Robô ao acaso invencível
fica preso em estados que o original também tem (CI: 4-B caindo para sempre, sem conseguir morrer) e o jogo não pausa com o
herói no ar ou morrendo: antes de chamar de defeito, rode a mesma semente no original; no teste, espere ele pousar e, preso,
recarregue a sala pela RAM registrando. Fase que o robô sempre perde (buraco logo no começo) volta ao primeiro ato sem fim:
na volta, só a saída. Modelo: `projetos/castle-of-illusion/testes/jornada.py`.

## `STOP` no MAME: prove pelo trace, não amostrando o PC (Castle of Illusion, 18/12/2026)
O `mdmame` lê o PC no fim do quadro, sempre na mesma fase, que cai dentro da V-int: 0 de 60 amostras no `STOP`, com ele
funcionando. O `mdtrace --trace` mostra direto: `stop #$2300`, o laço parado nele e `interrupted at ..., IRQ 6`. Teste:
`castle-of-illusion/testes/mame_fechamento.py` (caso `stop`).

## Opção do núcleo por jogo no aparelho de teste (Castle of Illusion, 18/12/2026)
O RetroArch do aparelho de teste e do PC tem `game_specific_options = "true"`: `Roms/RetroArch/config/Genesis Plus GX Wide/<nome da
ROM sem extensão>.opt` vale só para aquela ROM. Copie o `.opt` global inteiro (o do jogo substitui todas as opções) e mude
só a linha desejada (CI: `genesis_plus_gx_wide_no_sprite_limit = "enabled"`). O núcleo usado de fato aparece no
`content_history.lpl` (`core_path`).


## ROM cheia (4 MiB): banco SSF2 como cópia de uma janela, com o código por cima de dados que ninguém lê (Xeno Crisis, 18/12/2026)
- Código novo acima de `$400000` não roda direto. Em vez de mover dados, faça o banco 8 ser **uma cópia da janela 1**
  (`$080000-$0FFFFF`) com o código novo por cima de uma faixa que o jogo nunca lê: trocar o banco não muda nada do
  que o jogo vê. `mdpatch`: `[mapeador] bancos = 400000:080000` no `projeto.ini`; macros `banco`/`pedaco`/
  `chamabanco` em `projetos/xeno-crisis/patch/mapeador.inc`. Header continua "SEGA MEGA DRIVE" (com "SEGA SSF" a
  SRAM some no Genesis Plus GX).
- **Prove a faixa pelo jogo inteiro:** `mdtrace --leitura INI:FIM:ARQ[@ADDR=VAL]` grava os blocos de 256 bytes lidos
  (só enquanto a palavra de RAM vale VAL, ex. a tela de luta) e `--escrita INI:FIM:ARQ[@QUADRO]` os blocos de 16 bytes
  de RAM escritos (a partir de QUADRO, para não contar a limpeza do boot). Rode com todas as fases e modos em paralelo.
  Depois confirme com o banco mapeado o tempo todo: o MAME não liga o SSF2 numa ROM de 4,5 MiB com header normal, e
  `mdtrace --banco 400000:080000` copia o banco para a janela; o tap de leitura também pega a busca de instrução, então
  descarte as leituras vindas do próprio código do mod.
- A sonda do Wide no boot gasta quadros e muda o sorteio: para provar "M = 0 joga igual", copie a RAM da base para o
  mod num ponto parado (título) e compare a RAM inteira a cada 2 quadros, fora a RAM do mod e os relógios
  (`projetos/xeno-crisis/testes/teste_m0.py`).

## Antes de alargar a arena, refaça as salas em Python pelas peças (Xeno Crisis, 18/12/2026)
- Jogo de salas fixas costuma montar a sala colando peças por uma ou duas rotinas comuns. Um gancho só no build de
  teste que anota (peça, x, y) em RAM nunca escrita deixa refazer cada sala em Python e conferir contra o buffer do
  jogo; aí dá para testar regras de alargamento (deslocar peças, repetir uma fatia) em dezenas de salas em minutos,
  sem mexer no motor (`projetos/xeno-crisis/testes/salas_wide.py`).
- Sinais de que não vai dar: parte grande da sala copiada de um desenho pronto (a reconstrução pelas peças erra
  metade das células), arte em módulos maiores que a metade do acréscimo (10 colunas para pôr 5 de cada lado) e o
  corte bom mudando de sala para sala. No Xeno Crisis, cerca de 1 sala em 7 passou, e o veredito saiu antes de
  qualquer mudança em câmera ou streamer.

## Fechamento: teste cruzado entre seções e jornada pelo caminho do jogo (QuackShot, 18/12/2026)
- Cada seção prova a sua parte; o que escapa é a costura. Um teste só para isso (`quackshot/testes/teste_cruzado.py`):
  arma trocada pelo botão novo → save → reset + CONTINUE → arte do tiro igual à de uma troca e tiro gastando munição;
  recarga de munição com trocas no meio, conferindo as pontas do HUD a cada quadro; morte na fúria contra a montagem
  com vidas (tudo igual menos as vidas); save gravado durante a fúria. No QuackShot nada quebrou, mas dois "defeitos"
  do primeiro rascunho eram do teste (tiro pedido num quadro de pouso; parede que congela o tempo da fúria, igual no
  original): repita o aperto e rode o caso no original antes de mexer no patch.
- **Cenas e gatilhos por posição: ache por varredura, não pela tabela.** Leve o herói pela sala em passos (x de 48 em
  48, segurando a direção) em cada sala x cada ponto da história e anote onde a flag de cena liga: 47 x 11 combinações
  em 12 processos, ~1 min, e saíram 7 cenas que o Ghidra não ligava a sala nenhuma (chamadas por tabela). Uma delas
  (porta do Egito) não termina com o herói teleportado, também no original: compare o estado depois, não o tempo.
- **Jornada do começo ao fim: troque de sala pelo caminho do jogo.** Depois do robô ao acaso, o jogo pode estar dentro
  de uma janela de diálogo que espera botão no meio do quadro (modo de jogo, sem flag de cena): gravar o modo de
  recarga ali trava, no original também. Saia pelo caminho normal (no QS, a saída de avião, apertando C a cada 20
  quadros até chegar ao mapa) e entre na sala seguinte pelo mapa.
- `md.sram()` devolve só a parte da SRAM que o núcleo já viu usada: leia um registro só se ele couber no tamanho.

## Gancho no laço com M = 0: nem um ciclo a mais se o sorteio lê o contador HV (Xeno Crisis, 18/12/2026)

- Um `hookjmp` na espera do VBlank (`EsperaQuadro`) que com M = 0 só testava `v_wide` e voltava quebrou o
  `teste_m0` (RAM igual à da base): o jogo mistura o contador HV ($C00008) num dos sorteios, e qualquer ciclo a mais
  muda a fase do quadro e o mapa sorteado. Encher o caminho até múltiplos exatos do laço de espera (40, 360 ciclos)
  não resolveu: com overclock o núcleo arredonda o custo de cada instrução e a conta do manual não fecha. Antes de
  pôr gancho num caminho que roda com M = 0, procure leituras de `$C00008` (`mdghidra xrefs C00008`).
- **Saída sem custo no M = 0:** com a ROM num mapeador SSF2 e o código novo num banco que é cópia de uma janela
  (ver acima), deixe esse banco **fixo na janela só no Wide** (no fim do boot, depois da sonda) e escreva os ganchos
  **só na cópia** (`nobanco` em `xeno-crisis/patch/mapeador.inc`: `org` no banco + `phase` no endereço da janela). Com
  M = 0 a janela original roda e nenhum byte executado muda. O ponto do gancho tem de estar na janela copiada; ache
  uma rotina dela que rode uma vez por quadro em todas as telas com `mdtrace --bp` nas entradas que a cobertura deu,
  contando em quantos quadros de cada tela cada uma roda (no Xeno: a cópia de memória chamada por `SpritesEnvia` e a
  rotina que devolve o nível de interrupção no fim das seções críticas, para as telas fixas que não mandam sprites).
- Espelho de bordas em tela fixa chamado várias vezes por quadro: faça os dois planos a cada chamada, para que a
  última do quadro (depois da última escrita do jogo) deixe tudo em dia.
- Teste que compara a foto com a VRAM: a foto é do quadro anterior e o mod escreve durante a imagem. Só confira
  pixels se o scroll, as tabelas de nomes e a CRAM estão iguais às do quadro anterior; leia os registradores no fim
  do quadro conferido (a tela pode trocar de modo no meio), não antes; e depois de `load_state` reponha `md.frame`.
- Para comparar com e sem uma função do mod sem desandar o sorteio entre duas ROMs: um byte de RAM só do build de
  teste que desliga a função, e `save_state` → 2 quadros com → `load_state` → 2 quadros sem, no mesmo processo.

## Espera do VBlank em janela sem banco: pegue-a com uma H-int (Xeno Crisis, 18/12/2026)

- Quando a espera do VBlank do jogo está num lugar que não dá para remendar (janela fixa do SSF2, ou um ciclo a mais
  muda o sorteio), arme uma **H-int** logo antes da espera (num gancho que já existe e roda uma vez por volta) e, no
  tratador, confira o PC empilhado: dentro do laço de espera, desarme e durma com `STOP` até o contador de V-int
  mudar; fora, conte e desarme depois de N (tela sem espera logo depois). Procure o ponteiro de H-int que o jogo já
  tem em RAM (o vetor `$70` costuma chamar por um ponteiro) e as cópias dos registradores 0, 1 e 10.
- **Pego com o bit VB já aceso, espere a V-int limitado pela linha V** (`$C00008`, até `$E2`), não por contagem: a
  V-int pode ter entrado no começo da própria H-int (o contador foi lido depois dela), e a espera por contagem passa
  do VBlank; a espera do jogo vê o bit apagado e perde um quadro inteiro. No Xeno isso custava ~2 voltas/s no 2P a
  100% e só apareceu comparando com um bit de teste "pega e não dorme". Pular o sono quando uma V-int passou desde o
  arme também tira a perda, mas devolve a corrida nas voltas atrasadas a 400%.
- Arme só na tela de jogo: em tela onde a cópia que arma vem no começo da volta, a H-int a cada 3 linhas custa a
  volta inteira (título do Xeno: 44 → 28 voltas/s).

## Contador de voltas pelo anel de carga: tire as V-ints atrasadas (Xeno Crisis, 18/12/2026)

- Jogo que mede a carga num anel gravado pela espera e pela V-int: as entradas novas por quadro **menos** as V-ints
  que o próprio jogo marca como atrasadas dão as voltas de verdade. Só as entradas "boas" perde as voltas lentas
  (43 em vez de 54); todas somam as V-ints atrasadas. Confira a métrica contra um contador independente (as esperas
  pegas pela H-int bateram 1 a 1).

## Custo de rotina do mod: meça com o contador HV, e calibre (Xeno Crisis, 18/12/2026)

- No build de teste, leia `$C00008` antes e depois da rotina com a máscara em 7 (interrupção no meio estraga a
  medida), converta em linhas e some numa RAM de teste. Calibre com um laço de ciclos conhecidos: no Wide a 100% um
  laço de 10 mil ciclos (~20 linhas) deu 48 na minha conta, então a escala ficou incerta e só valeu para comparar
  partes entre si.
  Assim apareceram `FxSprites` (21 linhas: varria a cadeia inteira com teste caro primeiro) e a passada das faixas
  com a sala parada (45 linhas por nada).
- Espelho de tela fixa refeito todo quadro custava 2/3 da volta: refaça a cada N quadros ou quando uma célula
  sentinela da VRAM mudar.
- Toques de START de 2 quadros no teste falham quando o laço anda abaixo de 60: o jogo lê o controle uma vez por
  volta. Use 4 quadros (o 2P do Xeno ficava preso no briefing a 100% no Wide).

## Antes de mudar uma mecânica, meça se ela existe como foi descrita (Xeno Crisis, 18/12/2026)

- O roteiro pedia "co-op sem limite de tempo para reviver". O relógio de 8 s do caído parecia um prazo; parar o
  relógio (`nop` no `subq`) **piorou**: o revive só vinha com a sala limpa. Medindo (parceiro teleportado ao lado
  do caído em vários momentos: relógio a 380, a 0, aos 30 s, com a sala limpa) ficou claro que o relógio é uma
  **espera** e que o jogo nunca dá game over por tempo. Nada precisava mudar. Antes de remendar, escreva o teste do
  comportamento pedido e rode-o na ROM **original**: se passa, a mecânica já existe e o teste fica como guarda.

## Mecânica nova que muda o jogo nos dois núcleos: compare M = 0 com um build de controle (Xeno Crisis, 18/12/2026)

- O `teste_m0` (M = 0 igual à base) deixa de servir quando a mudança vale também sem o Wide (recarga, caixa que não
  cai): com a base, só se compara com trapaça que desliga a função (munição infinita), e a recarga quase não roda.
  Some uma segunda comparação: o mesmo mod montado com `-D SEM_WIDE=1` (sem nada do Wide) contra o build cheio no
  núcleo normal, sem trapaça, com o robô usando a função nova, e exija que a função tenha sido exercitada (munição
  mínima ≤ 20, recargas > 0). Gancho na luta não quebra o M = 0 quando o sorteio só lê o contador HV em telas de
  menu (no Xeno: logos e briefing): confira as leituras de `$C00008` e em que telas rodam antes de supor.

## Dois botões juntos num controle de 3 botões: segure o primeiro por poucos quadros (Xeno Crisis, 18/12/2026)

- Recarga em A + C, que sozinhos rolam e jogam granada: no gancho que vê os controles (antes do jogo lê-los), um
  aperto novo de A ou C é tirado do "apertado agora" e guardado por 3 quadros; se o outro chega (ou já estava
  seguro), é a combinação e nenhum dos dois age; se não, o aperto é devolvido quando o prazo acaba ou o botão é
  solto. Custa 2-3 quadros de atraso só no rolamento e na granada. Funciona porque o jogo age no "apertado agora";
  confira que o segurado sozinho não dispara a ação (no Xeno o rolamento ainda pede direção). Teste com atraso 0 e
  2 quadros entre os botões, e que cada botão sozinho continua com a função dele.

## Sair de uma tela do jogo: pelo caminho que o próprio jogo usa, num ponto parado do laço (Xeno Crisis, 18/12/2026)

- Para acabar a área do Infinity ao chegar na sala do chefe, o primeiro gancho saltava direto para a limpeza do
  `TelaJogo` (subestado `$A`, retorno 1) no meio da transição de sala. Funcionou na primeira área e derrubou o jogo no
  começo da terceira, sempre (pilha descontrolada uns 180 quadros depois). O que funcionou: deixar a sala do chefe
  entrar como sala comum, marcar "fim pendente" e sair no topo do laço da luta, com a transição acabada, pelo mesmo
  caminho do "sair" da pausa (`$31BE8`), que também zera a rolagem. Teste sempre **três ou mais** saídas seguidas:
  uma só não mostra estado que sobra.
- Para achar o tropeço rápido: um forçador só do build de teste (`ifdef TESTE`, uma variável que fixa o sorteio)
  e sequências curtas de áreas em paralelo; o padrão "sempre a terceira" apontou o estado acumulado em minutos.

## RAM "livre" corrompida num teste: confira se não foi um travamento, com canário (Xeno Crisis, 18/12/2026)

- Um contador do mod em `$FFFC8C` (faixa nunca escrita, perto do fundo da pilha) apareceu com lixo. Não era a pilha
  normal: era a pilha descontrolada de um travamento (o da lição acima). No mdtest, encha a faixa com um padrão
  (`md.write(ini, b"\xA5" * n)`) e veja a cada quadro o menor endereço mudado: o fundo normal é medido e o salto de
  um travamento fica óbvio. Mesmo assim, variável nova do mod vai longe da pilha quando houver opção.

## Texto do mod com rotina de outro código: fixe os registradores da VDP que ela supõe (Xeno Crisis, 18/12/2026)

- A `draw_line` do DE escreve letra a letra supondo incremento 2. Saindo do jogo pela pausa, a V-int deixava 4 e o
  texto saiu com uma coluna vazia entre as letras. Envolva a chamada: interrupções fechadas, `$8F02`, chamada, volta.
  Tela de texto sobre o título: a rolagem por linha do logotipo (32 nas linhas 16-63) volta a cada quadro sem que se
  ache a origem no buffer de RAM; o texto foi para baixo da linha 64. Leia a VRAM (planos, rolagem) no teste em vez
  de supor que a tela ficou como foi desenhada.

## Cor nova e degradê por H-int sem mexer no jogo (QuackShot, 18/12/2026)

- **Repaleta na saída, não na RAM:** troque o DMA da paleta na V-int por um envio pela CPU que passa cada cor por uma
  LUT (por linha de paleta, por sala). A cópia na RAM fica a do original, e fades, ciclos, flashes e cores que o
  jogo grava seguem funcionando sem ganchos (eles partem da cópia). Confira antes que a CRAM == cópia em todas as
  salas: se for, essa é a única porta da cor. Teste: CRAM = LUT(cópia) quadro a quadro, com a cópia do quadro anterior
  aceita (o envio é na V-int).
- **H-int só enquanto o laço espera:** se o laço principal escreve na VDP com a máscara abaixo de 4 (`mdtrace --watch
  C00000:2:w --sr` mostra SR e o contador HV de cada escrita), uma H-int no meio quebra o par de controle. Arme na
  V-int, deixe a espera do quadro acordada com máscara 3 até a última linha do degradê e só então volte a máscara.
- **No GPGX com overclock, `stop #$2300` esperando a H-int às vezes não acorda nunca** (CPU congelada, sem H-int nem
  V-int). Espere com um laço de leitura do contador HV.
- **H-int pendente:** ao ligar a H-int no VBlank chega na hora o pedido que ficou das linhas de antes; trate (V >= $E0)
  em vez de deixar que ele avance o degradê. Escreva a cor como primeira instrução do tratador (cai no HBlank).
- **A espera tira tempo do laço:** só arme com folga medida (voltas de laço numa linha: 22 a 100%, 88 a 400%) e regule
  o fim do degradê pela linha em que o laço acabou no quadro anterior; sem isso uma sala cheia perdeu quadros a 400%.

## Tela nova no lugar de uma do jogo: faça a limpeza que a do jogo fazia (Xeno Crisis, 18/12/2026)

- O resultado do Infinity entra no lugar da tela de continue (o despachante troca a tela 1 pela do mod). No game over
  o jogo sai da luta **sem soltar os objetos**, porque o continue volta à mesma sala; quem solta é o caminho que vem
  depois. Pulando a tela, o jogo seguinte (PLAY AGAIN, ou MENU e um jogo novo) travava em segundos com address error
  na lista de sprites (registro velho com ponteiro de lixo). A saída pela pausa, que solta os objetos na própria
  luta, não travava: **compare as saídas** do mesmo modo para achar o que falta, e copie a limpeza do jogo (no Xeno,
  a da saída do Infinite escondido, `$31AE8`: `InfSoltaObjetos` em `xeno-crisis/patch/infinity.asm`).
- Os testes da tela nova paravam no menu ou na primeira luta depois dela. Toda saída nova precisa de um teste do
  **jogo seguinte** por alguns minutos (`teste_infinity.py`, cenas `depois_*`). Quem achou foi o caos longo
  (`teste_caos.py`): 20 min por caso, 24 casos. No Xeno só travou no núcleo normal (0 de 4 no Wide); não confie num
  núcleo só.

## RAM do mod com lixo de palavras de tile: é a tela de erro do jogo (Xeno Crisis, 18/12/2026)

- Muitos jogos têm um tratador de exceção que escreve um relatório (exceção, PC, registradores, pilha) em RAM perto da
  pilha e na tela. No Xeno ele cobriu `$FFFBD8-$FFFD7A` com palavras `$05xx`, por cima da RAM do mod: parecia a pilha
  descendo, mas era o efeito do travamento, não a causa. Leia o texto da tela de erro direto da VRAM (no Xeno, plano A
  em `$E000`, tile − `$580` = ASCII): "ADDRESS ERROR", PC, A0-A7 e a pilha dão a rotina e quem a chamou sem debugger,
  no mesmo processo do mdtest que travou. Diferença por quadro numa faixa larga da RAM (`md.read`) mostra o quadro exato.

## Teste de caos: o que parece travamento e não é (Xeno Crisis, 18/12/2026)

- Carga com as interrupções fechadas pula V-ints: no Xeno a entrada do chefe do Boss Rush fica 38 quadros sem V-int,
  também no DE. Parada = 120 quadros sem V-int ou 600 sem volta do laço, não 1.
- Variável de sombra do mapeador muda dentro de uma tela do mod que roda no banco (`v_banco` = 8 no núcleo normal
  durante o resultado); e o caos navega os menus sozinho (liga o Infinity, abre opções). Confira só o que é proibido
  de fato, e guarde um rastro dos últimos quadros (`--rastro N`: tela, subestado, área, botões) para ler a falha.

## Valor do jogo que depende da dificuldade: meça nas duas (Xeno Crisis, 18/12/2026)

- O relógio do caído "de 8 s" era 8 s só no hard (`$FF42EF` + `$FF36CE`); no easy, 4 s (`$FF36CC`). Para o pedido "3 s
  em todos os modos" o gancho limita o valor no ponto em que os dois caminhos se juntam (`$2954`), e o teste mede as duas
  dificuldades, cada uma num processo novo: na segunda queda do mesmo jogo a sala costuma ficar limpa durante a espera,
  e sala limpa revive na hora (como no original).

## BPS contra a ROM original quando a base é outro patch (Xeno Crisis, 18/12/2026)

- Mod feito sobre um patch de terceiros (o DE do Xeno) sai num BPS só contra a ROM original: `bps_base = roms/...` no
  `[patch]` do `projeto.ini` faz o `mdpatch` gerar o BPS contra ela, e não contra a base de trabalho. Confira aplicando
  o BPS na original (CRC igual ao `build/mod.bin`) e na base (o Flips recusa). O banco copiado de 512 KiB não pesa: o
  BPS copia da origem (16 KiB no Xeno, com o DE inteiro dentro).

## Fundo da pilha no MAME: comece a contar depois do boot (Xeno Crisis, 18/12/2026)

- `mdtrace --minimo FFFC86:FFFFFF` desde o quadro 0 devolve o início da faixa: a limpeza da RAM no boot escreve tudo
  (pc `$26E` no Xeno). Use `--ate "START:48:8:FF01B5=07"` (só conta depois do título; `--escreve` e `--input` passam a
  contar dali) e confira pelo `--watch` da tela que a luta foi alcançada. No Xeno: fundo `$FFFD4C` (game over com
  continue, pc `$3E708`, igual no DE), `$FFFDC0` no Boss Rush, `$FFFDE2` na luta; no mdtest, canário `$A5` em
  `$FFFC86-$FFFD3F` intacto em 24 casos de 20 min (Wide com H-int incluída). Folga de ~190 bytes até a RAM do mod.
- **A reserva "acima da pilha" medida no original não vale para o mod:** no QuackShot a pilha nunca passava de `$FE4A` no
  original, mas a moldura da pausa do Wide (um `movem` de 48 bytes, mais a V-int) a levou até `$FE00`, e as variáveis
  da seção 7 ali travaram o jogo depois da pausa. Variável do mod fica longe da pilha; se precisar de RAM perto dela,
  meça a pilha com o mod inteiro (pausa, menus, chefes), no núcleo Wide.
- **Quadro perdido se conta em toda V-int, não na parte que o jogo roda:** a V-int do QuackShot pula tudo quando acha
  o laço ocupado; um contador posto na parte da paleta não via os quadros perdidos e o degradê da 5-4 ficou 4 s a
  30 quadros/s sem o regulador perceber. Conte na entrada da V-int, antes do desvio.

## Espelhamento das bordas: só em figura, nunca em texto (Xeno Crisis, 19/12/2026)

- **Regra (19/12/2026):** a técnica de espelhar ou repetir as colunas da borda para encher as faixas do Wide
  vale só para **figura** (parede, piso, céu, cenário). Onde a borda tem **texto, HUD ou letra**, a faixa fica preta
  (ou do fundo liso), nunca espelhada: letra espelhada ou repetida vira lixo na tela.
- **Como aplicar:** antes de espelhar uma coluna, confira se os tiles dela são da fonte ou do HUD (faixa de tiles do
  texto na VRAM, paleta do texto) e, se forem, apague a célula da faixa. Vale para telas fixas e para o jogo.
- **Teste:** número de RAM passando não basta para o Wide. A bateria tem que comparar o conteúdo das faixas com a
  origem esperada (colunas da borda da sala) em **todos os modos do mod** (campanha, Boss Rush, Infinity, 2P), não só
  nos que existiam quando as faixas foram feitas. No Xeno Crisis o Infinity (seção 4) muda de sala por outro caminho e
  as faixas mostraram tiles de outra sala e da fonte; nenhum teste olhou as faixas nesse modo.

## Painel nas faixas do Wide desenhado na V-int: preveja a câmera se o jogo grava o scroll no laço (Xeno Crisis, 19/12/2026)

- **Sintoma:** o painel andava um quadro atrás da sala na transição (10050 células erradas numa cena curta). O Xeno
  Crisis grava hscroll e VSRAM direto no laço, no começo da volta, **depois** da V-int. Quem desenha na V-int com a
  câmera da RAM desenha para o scroll velho. **Correção:** no laço, prever a câmera da volta seguinte com as regras do
  jogo (passo por quadro, limites, parar no alvo) e desenhar para ela.
- **Como achar:** compare, no fim de cada quadro, a coluna do anel que o DMA usou (guardada em RAM pelo mod) com a que
  o hscroll da VRAM mostra. Se a diferença é sempre um passo de câmera, o scroll é escrito depois do desenho.
- **O streamer do jogo escreve a coluna nova 2 células antes da vista**: com 10 colunas de painel ela cai dentro de
  um painel e pisca um quadro a cada passo da transição. Barre na rotina do streamer (gancho no banco do Wide) só a
  coluna de 1 célula de largura que cai num painel, e escreva-a do buffer da sala quando ela entrar na arena.
  **Leia os argumentos pela pilha com um build de diagnóstico** (gancho que copia a pilha para RAM livre) antes de
  filtrar: o filtro que supunha "plano = 2" nunca pegava nada, e o teste só viu porque compara a VRAM em transição.
- **Ponteiro opcional da V-int:** muitos jogos têm um `jsr (a0)` na V-int por um ponteiro em RAM que fica zero. É o
  lugar do DMA do painel: roda depois da fila de DMA do jogo, a cada quadro, sem gancho em código da janela 0.
- **Foto não basta para o painel:** o teste de pixels só vale com a sala parada; na transição, confira célula a célula
  na VRAM contra a referência (atual, do quadro anterior ou da câmera prevista) e só as 28 linhas da tela (o jogo
  escreve as linhas de fora antes de elas aparecerem).

## DMA de painel na V-int: mande só o que mudou (Xeno Crisis, 19/12/2026)

Mandar 1,5 KB de colunas de painel a cada V-int derrubou o Xeno Crisis Wide a 100% de 60 para 30 voltas/s: com o
jogo segurando a interrupção, a V-int cai na tela ativa, onde o DMA de 68000 anda ~18 bytes por linha com a CPU
parada. Regra: mande na hora só quando a câmera mudou a coluna do anel ou um número mudou (só o plano com texto);
o resto (tiles, troca de estado, peça do jogo por cima) espera a V-int cair no VBlank (linha V ≥ 224, no máximo
alguns quadros) e um refresco a cada ~30 quadros cobre o que escapou. Para medir, separe com `ifdef` o custo da V-int
e o do laço: aqui o laço (assinatura dos números) custava mais que a V-int depois do ajuste.

E desligue o painel pela V-int também: telas do mod que esperam quadro sem passar pela volta do jogo (resultado do
Infinity) não desligam o painel pelo laço, e a V-int segue pintando.

## Esconder o HUD de pausa de outro código: troque a chamada, não o retorno na pilha (Xeno Crisis, 19/12/2026)

- O HUD de pausa do DE é montado logo depois de `jsr EsperaQuadro`, dentro de `pause_hud`. A v0.3 trocava o retorno
  dessa espera na pilha pela V-int (busca de 320 bytes) ou pela H-int que pega a espera (só no deslocamento exato).
  **Com overclock a espera sai sem nenhuma interrupção dentro** (o bit de VBlank acende antes de a V-int ser aceita),
  e o HUD escapava em ~4% dos quadros a 400% e na metade a 500%. Remendos em volta (armar a espera na V-int, reenviar
  a SAT) só reduziam.
- **O certo foi trocar quem chama:** o `jsr pause_hud` fica na janela 0 e roda com M = 0, mas só na volta da luta,
  onde o sorteio não lê o contador HV. Um stub (`tst.b v_wide` / `bne` / `jmp pause_hud`) custa poucos ciclos com
  M = 0 (`teste_m0` passa) e no Wide refaz a rotina sem o HUD: 0 quadros em 100-500%. Antes de caçar o efeito numa
  interrupção, veja se a chamada que o produz roda num trecho onde alguns ciclos a mais não mudam o jogo.
- **Não procure o retorno na pilha a partir de uma interrupção:** a busca de 320 bytes pela H-int achou o valor em
  quadros de outra rotina (sobra velha na pilha) e travou o laço a 100% em 6 de 6 casos do `teste_caos`.

## Painel desenhado na RAM: redesenhe só o que mudou e mande só as colunas mexidas (Xeno Crisis, 19/12/2026)

- **Meça o custo com a mecânica de verdade ligada.** O teste de velocidade jogava com munição infinita (trapaça), e a
  imagem dos painéis quase nunca mudava; com munição de verdade cada tiro refazia a imagem inteira (~70 mil ciclos,
  meio quadro, por causa de `PnCel` com `movem` e das divisões dos números) e mandava 640 bytes na tela ativa. O 2P
  a 100% caía de ~57 para ~45 voltas/s. Compare sempre com e sem as trapaças que o teste usa.
- **Assinatura campo a campo + máscara de colunas:** compare cada campo, apague só a linha do número que mudou e
  redesenhe; a rotina que escreve a célula marca a coluna, e a V-int manda só as marcadas. Guarde a imagem na ordem
  da tela, não na do anel do plano, e mande cada coluna em duas partes giradas pela rolagem: rolar não obriga a
  redesenhar.
- **A/B de desempenho a partir do mesmo estado:** dois builds divergem logo (±3 voltas/s por amostra). Para comparar
  partes do código, ponha as variantes no mesmo build de teste sob bits de RAM, carregue o mesmo `save_state` e meça
  cada variante (mesmo bot, mesma semente); para comparar builds, várias áreas e a média.
- **Laço no limite do quadro amplifica custo pequeno:** ~5% de CPU a mais (varrer 75 sprites) custava ~10% das voltas,
  porque cada volta que passa do VBlank perde o quadro inteiro.
- **Tela de carga com a interrupção fechada:** o Xeno Crisis limpa o plano B no nome da área e carrega com a
  interrupção fechada por até ~15 quadros: nada da V-int roda. Confira se o fundo (CRAM 0) é preto antes de tratar
  célula vazia como erro, e não conte erro "pendente" através de quadros sem volta do laço. **Não "conserte" com
  envio completo a cada V-int nessa tela:** a 100% isso travou o laço por 600 quadros (`teste_caos`); a V-int não
  pode gastar o quadro de uma tela que carrega.

## RAM "nunca escrita" por um varrimento: repita com as salas de chefe forçadas (Xeno Crisis, 19/12/2026)

- A lista de RAM livre da seção 1 veio de 16 execuções sem chegar aos chefes. `$FF10D0-$FF134F` (640 bytes) é a tabela
  do chefe da área 2, e `$FFF940`/`$FFFA70` são escritas no 2P. Pegou no teste do painel do Infinity (que força salas
  de chefe), não na campanha.
- **Método barato com o mdtest:** encha as faixas candidatas com um byte sentinela (`$A5`) depois de entrar no jogo,
  marque as salas vizinhas como sala de chefe (bit 2 da descrição) a cada sala limpa, rode as 8 áreas em 1P e 2P em
  paralelo e veja o que deixou de ser `$A5`. No núcleo normal, para não contar o próprio mod.
- **Buffer que vai à VRAM por DMA pode ser picado:** um DMA por coluna aceita uma origem por coluna; 10 pedaços de 64
  bytes acharam lugar onde 640 seguidos não achavam.

## Núcleo Wide com 1024 px de largura: troca H32 → H40 no VBlank (Ranger X, 19/12/2026)

- **Sintoma:** no RetroArch, a vista de 400 px espremida à esquerda e "cena repetida e blocos de lixo" no resto da
  tela, o jogo inteiro. No mdtest, `md.image()` falha ("cannot decode image data") e `md._video` informa largura 1024
  com passo de 1440 bytes (720 px): os primeiros 400 px são a imagem certa, o resto é resto de quadros velhos.
- **Causa (medida trocando o modo linha a linha):** o Genesis Plus GX Wide calcula a largura errada quando o registro 12
  passa de H32 para H40 durante o VBlank (linhas `$E0`-`$FF` e `$01`); com a troca entre as linhas `$10` e `$DF` sai
  400. Vale até a próxima troca de modo. Jogo que vai de um menu H32 para a fase H40 escrevendo a tabela da VDP logo
  depois de esperar o VBlank cai nisso sempre.
- **Correção:** escrever os registradores com o feixe no meio da imagem (ler o contador V em `$C00008` até 32-191,
  máscara em 7). Inofensivo no núcleo normal.
- **Teste:** conferir a largura informada pelo núcleo (`md._video[1]`) em todo o jogo, não só a imagem: o defeito não
  aparece em captura cortada a 400. Antes de culpar o jogo por lixo nas margens, olhe a largura.
- **O mesmo vale para H40 → H32 (seção 4):** trocando no VBlank, o Wide informa 256 px mas desenha a tela H32 a partir
  do x = 40: os 40 px da direita somem (no Ranger X, o "X" do logotipo, o PLUS e o fim do crédito do mod). Trocando no
  meio da imagem informa **336** (os 256 no meio e 40 de cada lado, com o que o plano tiver ali: preto ou o cenário).
  Ache todas as escritas do registro 12 com `mdtrace --watch C00004:2:w` do boot ao fim do jogo (filtrar `=8C`) e passe
  cada troca de modo pela espera do feixe; no Ranger X são só `$5D2` (H40), `$6068E` (H32 das cenas) e `$65002` (H40
  no fim do final). Assim não precisa refazer telas H32 em H40.
- **Teste de todas as telas** (`ranger-x/testes/teste_telas.py`): largura ∈ {400, 336} no Wide e {320, 256} no normal
  a cada 10 quadros, faixas de uma cor só fora da ação, e o meio (x 40-295) do menu H32 do Wide igual ao menu do
  normal. "Fora da ação" = laço da fase parado; trocar de fase escrevendo a RAM no meio da ação congela o último quadro
  da fase anterior na carga (falso positivo): passe pelas fases com o fim de fase de verdade.

## Fase mais estreita que a vista larga: bloco preto com cor procurada a cada quadro (Ranger X, 19/12/2026)

- Arena de 320 px num jogo com streamer: o que a vista larga mostra fora do mapa é o mapa repetido. O streamer pode
  escrever um bloco opaco de prioridade alta (tile do mod) nas colunas fora da vista do original: faixas pretas que
  cobrem o plano B e os sprites de prioridade baixa, sem mexer na lógica da fase.
- Nenhuma cor da paleta fica preta o tempo todo (paletas animam). Em vez de fixar um índice, procure a cada volta uma
  cor preta na cópia da paleta na RAM (mesma linha da paleta do tile) e redesenhe o tile (32 bytes) só quando ela muda.
  Nos clarões que pintam a paleta toda a faixa clareia junto com a tela, o que não parece lixo.
- Conferir a tela larga célula a célula contra o mapa da RAM (`projetos/ranger-x/testes/wide.py`, `confere_planos`)
  pega o que a imagem não pega: o original só mostra lixo depois de rolagem vertical e na carga da fase, porque rolando
  na horizontal o plano de 512 px ainda guarda as colunas certas.

## Gancho que cobre o destino de um laço do original (Ranger X, 19/12/2026)

- Um `hookjmp` de 8 bytes em `$60506` cobriu a instrução `$60508`, destino do `bne` do próprio laço de espera; o
  caminho "como o original" da rotina nova pulava para `$60508`, no meio do `jmp`, e o final do jogo travou. O relatório
  do `mdpatch` não avisa (o gancho termina numa instrução inteira). Antes de voltar ao original depois de um gancho,
  confira se algum desvio do trecho coberto aponta para dentro dele; se apontar, refaça o laço inteiro na rotina nova.

## Co-op com o P2 num veículo de IA: trocar as entradas que a IA lê (Ranger X, 19/12/2026)

- **Em vez de escrever física nova, faça a IA obedecer ao P2.** A IA do Ex-Up já tinha os comandos "vá à esquerda/
  direita" (X/Z do P1) e o tiro disparado por uma flag. O mod guarda essas entradas, põe as do P2, chama a rotina
  original e devolve as do P1 depois: gravidade, colisão, paredes e desenho seguem iguais. O que não existia (pulo
  comandado, pairar, mira) entra mexendo só na velocidade antes da rotina.
- **"Sem P2 = original" se prova pela RAM volta a volta contra a mesma ROM montada sem a seção** (`-D SEM_COOP=1`),
  não contra a original (a seção 1 já muda tudo). Rodar a 400% para cada foto cair entre duas voltas; a 100% a volta
  atravessa quadros e as fotos pegam estados no meio. Ignorar só a RAM do mod, a pilha e os contadores da V-int e das
  telas de logo (esses mudam com ciclos de CPU, não com lógica).
- **Toque de 1 quadro some se o laço lê o controle preso a 30 Hz**: junte as bordas na V-int (OR num byte) e consuma
  no laço. Isso vale para entrar com START e para zerar o contador de ócio.
- **Morte e dano em teste: chamar a rotina do próprio jogo**, não escrever a vida. Um gatilho em RAM só no build de
  teste (`ifdef TESTE`, `[testes] defs = TESTE=1`) chama DanoRobo/DanoAcoplado no laço; o teste exercita o mesmo
  caminho de um tiro inimigo.
- **Teste de "preso" com dois jogadores**: encostar na borda esperando o parceiro é normal. Só conta como preso quando os
  dois estão em bordas opostas (um não alcança o outro) ou o veículo saiu da vista na vertical.

## Extras de um mod: sem vidas, save, menu, controle (Ranger X, 19/12/2026)

- **"Sem vidas" pelo caminho do continue do jogo, sem o desconto.** Em vez de inventar um retorno, o mod espera a
  explosão acabar e faz o que o START do continue faz (vida, invulnerável, velocidades zeradas), menos o `subq` das
  vidas. A contagem do continue nunca começa porque o contador da explosão para em `$F` em vez de passar dele.
- **Fim de fase de verdade em teste: fazer o jogo ver 0 alvos**, não escrever a fase seguinte. Um gancho só no build de
  teste no `tst` dos alvos (`ifdef TESTE`) leva ao caminho real do fim de fase, onde o save grava; escrever `v_fase`
  pula exatamente o código que se quer testar.
- **Desligar e ligar = outro processo com a SRAM gravada.** O `mdtest` aceita um MD por processo e `load_sram` só antes
  do primeiro quadro; depois disso `md.sram()` devolve só a parte usada (completar com `$FF` antes de recarregar).
- **Medir controle contra a ROM original a partir do mesmo estado, e longe de teto e chão.** O jato pareceu gastar
  mais e frear menos até se ver que o robô do mod, mais rápido, batia no teto da fase (velocidade zerada) no meio da
  medição. Medir em poucas voltas, num ponto aberto, e conferir a sequência volta a volta antes de confiar no número.
- **"Mesmo combustível" com aceleração maior:** calcular o gasto com a variação que o original teria (a partir da
  velocidade atual) mantém o gasto por volta em voo; a arrancada fica mais barata porque dura menos voltas.
- **Texto no menu do jogo: usar as rotinas de texto dele** (texto, cursor) e só trocar a lista; o laço de cima/baixo
  e o "confirmar" ficam no mod, mas a saída (jogo novo, opções) volta para o código original.
- **Fase escondida sem fim garantido: dar uma saída** (aqui, pausa + B, o caminho do código da pausa) antes de
  oferecê-la num menu, ainda mais num mod sem game over, onde não há outro jeito de sair.
- **Créditos do final podem rolar em outro modo** (aqui depois do final normal, no modo do título, e só no normal):
  procurar o texto na VRAM ao longo do final inteiro antes de concluir que uma página não aparece.

## Fechamento de um mod: telas, sprites por linha e conteúdo sem fim (Ranger X, 19/12/2026)

- **Varra as telas pela largura, não só pela imagem:** um roteiro por núcleo (ciclo do título sem tocar, menu e opções,
  as fases em sequência pelo fim de fase de verdade, o final até o título) amostrando `md._video[1]` a cada 10
  quadros pega defeito de modo de vídeo que captura nenhuma mostra (`ranger-x/testes/teste_telas.py`, ~15 s).
- **Sprites por linha: meça na SAT, separado por dono.** Ler a lista (registro 5, links) de um savestate a cada 6
  quadros e contar, por linha, quem passa de 20/25 sprites ou 320 px dá o que some e de quem é (tile). Compare com o
  original na mesma fase, mas saiba que o jogo ao acaso diverge (outra semente = outro lugar = outra contagem, até 5x):
  conclua pelo que é do mod (HUD, tiros do P2: posição na lista e linhas que ocupam), não pelo total. HUD do mod cedo
  na lista nunca some; o `.opt` com `no_sprite_limit` resolve no aparelho de teste.
- **Fase de desenvolvimento liberada como extra:** prove o fim antes de prometer. Teleporte pela RAM pode não pegar
  (o Ranger X devolve o robô ao ponto anterior no quadro seguinte); jogo ao acaso longo e invencível diz até onde se
  chega. Sem fim provado, deixe uma saída (pausa + botão) e diga isso na entrega.

## Jogo a 30 Hz: quadro intermediário interpolado dá 60 na tela sem acelerar o jogo (Ranger X, 19/12/2026)

**Regra geral (decidida por quem pede o mod em 19/12/2026): toda otimização de mod busca 60 quadros/s na tela sem acelerar o
jogo.** Jogo cuja lógica roda a 30 Hz (espera 2 V-ints por volta) ganha um quadro intermediário interpolado; a
lógica, a leitura do controle e os tempos ficam como estão. Código para reaproveitar: `ranger-x/patch/interpola.asm`;
testes: `ranger-x/testes/teste_interpola.py`.

- **Ache primeiro quando a volta N aparece.** No Ranger X a lógica acaba, a espera conta T1 (a V-int "do meio", que no
  original só soma o contador) e só em T2 a SAT e a rolagem de N vão à VDP. Ou seja, o jogo já mostra N um quadro
  depois de terminá-la: se a lógica acaba antes de T1, a RAM tem N inteiro e a tela ainda mostra N-1, e o quadro de T1
  pode receber a média dos dois **sem atraso nenhum a mais**. Se o jogo mostrasse N logo que termina, o meio exigiria
  atrasar a imagem meio passo (um quadro a mais de atraso): meça com o trace do MAME (máscara, `IRQ 6`, onde a
  rolagem e a DMA da SAT são escritas) antes de escolher.
- **Rolagem:** refaça as rotinas que escrevem H-scroll e VSRAM (tela inteira, por linha, por célula) com o valor de
  N-1 guardado + metade da diferença; diferença grande = salto (troca de fase, teleporte), vale o novo. Arredonde
  H-scroll e VSRAM para a câmera do meio ser inteira e a mesma que os sprites usam.
- **Sprites sem saber de objeto:** enganche as rotinas que põem peça na lista (no Ranger X são três) e grave, para
  cada peça, uma chave do dono (endereço de quem chamou + o ponteiro do objeto, a5) e a posição. Na volta seguinte a
  k-ésima peça de uma chave em N liga com a k-ésima da mesma chave em N-1; a peça anda metade do deslocamento
  descontada a câmera: `meio = N-1 + (desl + câmera)/2 - câmera/2` (com a câmera do meio inteira, o HUD, que não
  muda, não treme). Peça nova, sem par ou com salto fica onde está em N. A pose (tiles) é a de N: animação a 30.
- **Streamer de plano: a linha nova pode não estar na VRAM.** O plano A tem 256 px de altura e o streamer escreve a
  linha nova de N só depois de mostrar N; o meio, meio passo à frente de N-1, mostrava a linha do outro lado do plano.
  Leve a linha de N à VRAM antes do meio (antes de T1 se ela não aparece na vista de N-1, que é o normal; depois de
  T1 se aparece) e prenda o meio vertical na janela de linhas válidas. Colunas não precisaram (plano 512, vista 400).
  Confira com o `confere_planos` nos quadros do meio (`tol` = meio passo).
- **Escreva só no VBlank.** A 100% a V-int de T1 às vezes atende um pedido do jogo e devolve a CPU 10-70 linhas depois
  do VBlank; DMA nessa hora é lenta e rasga a imagem. Teste o contador V ao acordar e desista do meio se passou do
  começo do VBlank; meça no build de teste se alguma escrita acabou fora dele.
- **Não cobre o custo de quem não ganha:** gravar as peças em toda volta custava ~30 linhas na lógica e deixava o jogo
  2-4% mais lento a 100%, onde quase nunca há meio. Grave só na volta seguinte a uma que acabou a tempo; compare a
  velocidade a 100% com o build sem, em jogadas longas (3600 quadros), porque o jogo ao acaso diverge.
- **A 100% da CPU quase não há meio**, porque a lógica do Ranger X passa de T1 em quase toda volta (só uma fase acaba
  antes em ~40%). A 200% sai na maioria das voltas e a 400-500% em todas. O que dá 60 a 100% é otimizar a própria
  lógica até ela caber antes de T1. Volta lenta fica como no original, sem meio e sem dano.
- **Buffers grandes: confira a RAM "livre" com sentinela antes de usar.** Os 3,5 KB do Ranger X foram para uma faixa
  que o `mdtrace --escrita` dava como nunca escrita, mas a sentinela no mdtest mostrou o título/menu escrevendo nela
  (código copiado para a RAM). Livre só nas fases: os ganchos só gravam nela no modo de fase.
- **Prove que o jogo não mudou:** a mesma entrada, a RAM do jogo volta a volta (md5, ignorando a RAM do mod, a pilha e
  o contador de V-ints) e o quadro em que cada volta acaba têm de ser iguais aos do build sem a interpolação
  (`-D SEM_INTERP=1`), com e sem P2, a 400%.
- **Testes que pegam defeito de verdade:** cada valor de rolagem do meio entre o anterior e o seguinte (224 linhas,
  VSRAM, H-scroll), mudança a cada quadro em movimento constante (60/s contra 30/s no build sem), a SAT do meio igual
  à de N com as peças a meio passo, peças pareadas por tile entre N-1 e N, nenhum meio na pausa e no título, planos
  contra o mapa nos quadros do meio, e o custo (linhas gastas, voltas com meio) a 100/200/400/500%.

**Segundo caso, Beyond Oasis (24/12/2026), `beyond-oasis/patch/interpola.asm`:** o que mudou da receita acima.
- **Lista de sprites só de N-1 na mão em T1:** quando os tiles das animações de N só vão à VRAM em T2, use no meio a
  lista de N-1 (pose e tiles já na VRAM) com as peças andando até N. Se o jogo monta a lista de N depois de T1, a de
  N-1 ainda está inteira na RAM: ande as peças nela mesma, sem buffer.
- **Marca por objeto em vez de por peça:** se um laço único desenha todos os objetos, marque ali a primeira peça e a
  posição do objeto (8 bytes cada). Custa muito menos que chave por peça, e nada se liga a posição sem relação: quem
  nasce, some, troca de tipo ou salta fica parado no mundo. Sombra é marca à parte (não segue a altura).
- **Procure a passada que já usa T1.** Tiles que não couberam no DMA faziam o jogo refazer a lista e mandá-la em T1; ~10%
  das passadas ficavam sem meio em salas cheias, e só o teste sala a sala mostrou.
- **Meio da rolagem nas voltas:** H-scroll dá a volta em 512 ou 1024 e a VSRAM na altura do plano (256): tire a
  diferença nesse tamanho antes de dividir. E se a V-int só regrava a rolagem quando pedem, peça-a de novo para T2,
  senão a tela fica com a do meio.
- **Comparar a lógica com o build sem:** o endereço das rotinas e o tempo dentro do quadro mudam; copie a RAM de um
  build para o outro, amostre com a passada assentada e ignore só o que se prova ser de desenho (lista, streamer),
  com o motivo escrito ao lado de cada faixa.
- **Peça do meio sai da faixa de recorte do jogo:** ela anda até meio passo do objeto + meio da câmera. X que chega a 512
  vira 0 em 9 bits, que na VDP é máscara e apaga peças da linha: desvie para 511.
- **Limite de processos entre testes (vaga por trava):** o filho tem de soltar a vaga antes de imprimir. Pai que lê os filhos
  em ordem não esvazia o pipe dos outros, e filho parado no `print` com a vaga na mão trava a bateria inteira.

## Comando de endereço da VDP montado à mão: mascare com `&$3FFF` (Alien Soldier, 19/12/2026)
`move.l #$40000000|(ENDERECO<<16)|(ENDERECO>>14)` só vale para endereço abaixo de `$4000`. Com `$D050` os bits 15-14
do endereço caem em CD1-CD0 e o comando vira **escrita na CRAM** (`$C0000000`): no Alien Soldier as células da janela
do HUD não eram escritas e as cores 8-9 da paleta 2 (a do jogador) eram sobrescritas a cada quadro, sem nada visível
na hora. Forma certa: `$40000000|((ENDERECO&$3FFF)<<16)|(ENDERECO>>14)`. O que pegou: o teste ler a VRAM de volta
(células 40-41 da janela) em vez de confiar na imagem.

## Lista de sprites em RAM remontada a cada volta: confira a da VRAM (Alien Soldier, 19/12/2026)
O jogo refaz a lista de `$FFE000` na lógica, depois do DMA: lida entre quadros ela já é a da volta seguinte (a ligação
da entrada 0 que o mod mudou já voltou ao original). Para conferir o que a VDP mostra, leia a SAT da VRAM (base no
reg. 5). Mesma lição do Beyond Oasis, em outro formato.

## Espera dormindo num jogo com toda a lógica na V-int (Alien Soldier, 19/12/2026)
Quando o laço principal só esvazia uma fila (descompressão) e a lógica roda inteira na V-int, o `STOP` vai no laço:
testar a fila com a máscara em 7 e então `stop #$2300` (a V-int que chega entre o teste e o `STOP` fica pendente e
acorda na hora). Ganho a 400-500%: ~35% do tempo de emulação. Efeito colateral: a carga em paralelo termina noutro
quadro e o contador de voltas defasa sem mudar o jogo; o teste de M = 0 compara volta a volta. Prova do teste do
`STOP`: uma ROM com `stop #$2700` (`-D DEFEITO_DORME=1`) tem de falhar.

## Custo do mod perto da linha 224: tire o trabalho do fim da volta (Xeno Crisis, 19/12/2026)
- **O custo não é linear.** Quando a volta do jogo acaba perto do VBlank, cada linha a mais no fim dela (ou na V-int)
  faz a espera perder o quadro: no Xeno Crisis 2P, ~0,6 voltas/s por linha. Encurtar a rotina rende pouco; tirá-la do
  fim da volta rende muito. O trabalho que o mod fazia logo antes da espera foi para a H-int que pega a espera (o tempo
  em que o laço só esperaria): +3 voltas/s.
- **Depois da V-int, saia da espera.** Se a V-int já passou quando a espera acorda, não deixe o jogo ler o bit VB de
  novo: V-int longa (fila de DMA) acaba depois do VBlank e a espera aguarda o quadro seguinte. Troque o retorno para
  a saída da espera (XC: `$51A16`, com os registradores que ela espera). +2 voltas/s.
- **Envio grande periódico na V-int perde quadro** mesmo raro: a renovação de 1536 bytes a cada 30 V-ints era toda a
  perda do 1P (2 voltas/s). Rodízio de uma coluna por vez, no tempo livre.
- **Trabalho adiado tem de ter saída para quando o tempo livre não vem.** Com o trabalho na H-int da espera, a volta
  que passa da linha 224 deixava a V-int mandar a tabela de sprites sem o tratamento; o jogo tinha um ponteiro
  opcional antes da fila de DMA (`$FF363E`) onde o mod faz o essencial (`FxSprites`) se ainda não foi feito.
- **Meça por A/B do mesmo `save_state` com bits de RAM que desligam partes** (gravados a cada quadro), em pares e
  muitas sementes: entre builds o jogo diverge ±3 voltas/s por amostra e esconde ganhos de 0,5.
- **Código novo entre duas rotinas quebra o "segue na rotina de baixo".** No XC a folga preta caiu em outra rotina
  depois que o rodízio foi posto entre `.preta` e `PnDma`: termine com `bra` explícito o que hoje cai na de baixo.
- **Rode o teste de correção a cada passo da otimização, não só no fim.** Cinco builds de medição seguidos com o
  `teste_wide` falhando esconderam quatro defeitos que se somavam (e o A/B de velocidade não via nenhum).

## Gancho de 8 bytes cobre duas instruções: não volte para a segunda (Alien Soldier, 19/12/2026)
- `hookjmp ORIGEM, DESTINO, 8` em `move.w X,d0` (4) + `movea.w (pc,d0),a0` (4) cobre as **duas**. Voltar com
  `jmp ORIGEM+4` cai no meio do próprio `jmp` (o resto do endereço vira instrução). Sintoma no AS: a tela de opções não
  terminava o fade (`$80F2` parado), porque a rotina da linha caía em lixo e nunca retornava ao laço do fade.
- Refaça dentro do gancho tudo o que ele cobriu e volte **depois** do fim. Instrução relativa ao PC não se copia:
  `(d8,pc,d0)` vira `lea ABS,a0` + `(a0,d0.w)` (o 68000 não tem `(abs,d0)`).
- Bisseção com `-D SEM_X=1` só vale se o build sem a parte montar: módulo que usa símbolo de outro (`MX_MODO`) quebra
  a montagem e o teste roda a ROM antiga sem avisar. Olhe o código de saída do `mdpatch` antes de testar.

## Emprestar tiles da VRAM para a pausa: descarte a fila de DMA do jogo (Alien Soldier, 19/12/2026)
- Letras desenhadas por cima de tiles do jogo (sem VRAM livre) somem no quadro seguinte: a fila de DMA do jogo
  (animação do personagem) regrava os mesmos tiles. Enquanto a fonte está emprestada, a V-int zera os ponteiros da
  fila (`$F70C`/`$F70E` = `$F400`) em vez de enviá-la; ao sair, o jogo manda tudo de novo no quadro seguinte.
- No teste, não compare os tiles emprestados antes e depois: o personagem muda de quadro (a 400% acontece). Compare
  que nenhuma letra da fonte sobrou.

## Save "quando a fase muda": compare a cada quadro, não no ponto de avanço (Alien Soldier, 19/12/2026)
- A fase avançava por cinco caminhos (`$103C4`, `$DBDE`, `$F552`, `$FA6C`, `$1EE78`); o gancho num só perdia três.
  Guardar a última fase vista e gravar quando ela sobe, uma vez por quadro, pega todos e não depende do caminho.

## Rotina de dois caminhos suja registradores diferentes: teste os valores de borda (Xeno Crisis, 20/12/2026)
- `PnDigitos` (dígitos de um long) usa uma `divu` até 655359 e duas acima, e só o caminho de duas mexe em d1. Quem
  passava a linha da tela em d1 (`PnPlacarL` da v0.5, o formato curto da v0.6) escrevia na linha errada só com placar
  acima de 655359: nenhum teste chegava lá jogando. O teste unitário que grava o placar na RAM com valores de borda
  (9999, 10000, 999999, 1000000, 4294967295...) e lê a linha do painel na VRAM pegou na primeira rodada.
- Ao escrever "mexe em dN" no comentário, confira todos os caminhos; e todo formato de número ganha um teste com os
  valores que mudam de caminho ou de faixa, gravados direto na RAM.
- Precisando de um tile a mais numa VRAM cheia, veja se algum tile do mod só existe como apoio (o segundo preto, que
  era só sentinela): ele pode virar o tile novo e continuar sentinela pela primeira linha conhecida do desenho.

## Volta que termina logo depois da V-int perde um quadro inteiro (Zombies Ate My Neighbors, 20/12/2026)
- A espera comum (`sf flag` / espera a flag / `rts`) apaga a flag ao entrar: se a volta acaba 5 linhas depois da V-int,
  ela espera a seguinte inteira e aquele quadro sai a 30. No ZAMN quase toda a lentidão da fase 25 era isso, não CPU:
  só a correção abaixo levou o pior segundo do 2P de 34 para 53 (média 52,7 → 59,4), sem acelerar nada.
- Correção: só na chamada do laço principal (endereço de retorno conferido na pilha), se a flag já está ligada, sair na
  hora. Continua no máximo uma volta por V-int, porque a V-int liga a flag uma vez. Guarda: só sai se a linha atual
  (`$C00008`) estiver no VBlank ou antes de uma linha-limite (lá $A0); uma volta que termina perto do fim da tela
  espera, para o trabalho seguinte não cruzar outra V-int.
- Efeito colateral: a montagem da lista de sprites passa a poder ser interrompida pela V-int, que manda a tabela pela
  metade. Proteja a chamada de envio da V-int pelo PC interrompido: a V-int que guarda o SP do interrompido (ZAMN:
  `$FF0030`) dá o PC em SP+2; se ele cair na faixa da rotina de montagem (e de toda rotina nova chamada por ela, mesmo
  no fim da ROM), não envie e deixe para a V-int seguinte (os sprites do quadro anterior ficam inteiros).
- Meça antes de otimizar CPU: um contador de "linha em que a volta acordou" e de "V-int cruzada durante a montagem"
  mostra esse atraso na hora; o amostrador do PC não mostra.

## Equivalência com o original quando o mod muda o tempo dentro do quadro: passo a passo (ZAMN, 20/12/2026)
- Comparar a foto da RAM do original e do mod a cada quadro só funciona se as voltas caem no mesmo ponto do quadro. Com
  espera dormindo, volta atrasada ou rotina mais rápida, a foto pega a volta em pontos diferentes: pilhas, buffers de
  descompressão pela metade, PC/SR empilhados. Diferença sem significado, e o teste deixa de provar alguma coisa.
- Método: duas montagens só de teste, original e mod, com um gancho logo depois da espera do laço que segura a volta até
  a linha 0 (fora do VBlank), a 500% para caber. Assim o fim de cada quadro do emulador cai entre duas voltas nos dois.
  O mod começa com a RAM copiada da referência (registradores não vão junto: mascare as pilhas das tarefas e a do laço,
  que guardam sobras deles e endereços de retorno do mod) e os dois jogam com a mesma entrada; a RAM tem de bater em todo
  quadro, com uma volta por quadro. Uma montagem com um defeito de propósito (`-D DEFEITO=1`) prova que o teste pega
  diferença. Modelo: `projetos/zombies-ate-my-neighbors/testes/teste_base.py`.
- Contador que o jogo só escreve (estatística) pode sair do mod: prove com xrefs do Ghidra e busca de bytes do endereço
  longo e curto (as outras ocorrências da palavra costumam ser deslocamento de desvio) e mascare no teste.

## Detecção do controle de 6 botões com laço fixo falha com overclock (ZAMN, 20/12/2026)
- O controle de 6 botões precisa de ~1,5-3 ms sem leitura para o contador interno voltar a zero. Jogo que espera com
  `dbra` de N voltas fica curto a 200% de CPU ou mais: lê o tipo errado e, no ZAMN, não aceita botão nenhum. Troque a
  espera por linhas do contador V (`$C00008`, 48 mudanças ≈ 3 ms), que não depende da CPU. Antes, confira que ninguém
  na ROM lê o contador HV (sorteio). Teste com `MD(rom, pad=6)` a 100/200/400/500% nos dois núcleos.
- Todo mod: rode um teste de controle de 6 botões com overclock, não só de 3; a bateria com `pad=3` esconde esse defeito.

## asl: rótulo local depois de macro e `org` dentro de `novo` (ZAMN, 20/12/2026)
- Rótulo local (`.x`) deixa de valer depois de uma chamada de macro (a macro abre outro escopo): use nomes globais
  únicos (prefixo da rotina: `EdEspera`, `QtVb`). Dentro de uma macro, rótulos sem ponto são locais a cada expansão.
- `hook`/`hookjmp`/`remendo` usam `org`: não ponha dentro de um bloco `novo` ... `fimnovo`; feche o bloco antes.
- `bsr.s` para rotina longe dá erro de faixa: `bsr.w`, ou `jsr (...).l` para código original a mais de 32 KiB.

## Co-op com o mesmo código do P1: troca de estado com sombra (Alien Soldier, 20/12/2026)
- Jogo que só conhece um jogador: o P2 roda pelas mesmas rotinas trocando, antes e depois do passe dele, o estado do
  jogador (objeto, bloco de vida/armas, variáveis soltas) com uma sombra e os bytes dos controles (`rol.w #8` em
  `$F706/$F708` quando P1 e P2 são bytes vizinhos). O mapa de "quem escreve o quê" por chamada de topo (`--trace` +
  `--watch` da RAM toda) diz o que entra na troca; faltar uma variável aparece como o P2 herdando o estado do P1.
- Rode do P2 só as partes dele das rotinas mistas (colisão jogador x inimigos e tiros x inimigos juntas): rodar a
  rotina inteira de novo dá dano dobrado nos inimigos.
- Teste "colado": P2 posto no lugar do P1, os mesmos botões nos dois controles, posições iguais quadro a quadro. E
  "sem o P2 = original": volta a volta igual ao build com `-D SEM_COOP=1` a 400%.

## VRAM cheia para o 2º jogador: procure tiles nunca referenciados, não tiles zerados (Alien Soldier, 20/12/2026)
- Tile "vazio" (zeros) pode ser usado e tile com lixo pode nunca aparecer. Meça referência: a cada 3 quadros, marque
  todo tile citado nos planos A/B, nas linhas visíveis da janela e nos sprites da lista (seguindo os links), nas 25
  fases e nos dois núcleos, com o Andador e o chefe. Ignore sprite com X = 0 (máscara de linha: o tile não aparece).
- A tabela da janela vai até a linha 31, mas a janela mostra só as linhas do HUD: as linhas de baixo são VRAM que o
  jogo pode ter esquecido (no Alien Soldier, 36 tiles livres em todas as fases; as do meio guardam a fonte).
- Sem um bloco grande livre, aloque peça a peça (cada peça do quadro precisa de até 16 tiles seguidos): reescreva o
  número do tile de cada peça para o lugar achado e ponha base 0 no atributo; o DMA vai por peça.

## Cabeçalho de DMA na RAM: escreva inteiro (Alien Soldier, 20/12/2026)
- Buffer com o comando de DMA pronto (`$94xx $93xx ... `) que o jogo zera em parte a cada quadro: "ligar" só a 1ª
  palavra deixa o tamanho em 0 = 64 K palavras. Sintoma: a lógica cai para 1/7 sem crash (a V-int fica ocupada).
  Copie o cabeçalho inteiro da rotina do jogo que o monta.
- Mede-se rápido: `$FFA280` (voltas) por 120 quadros com e sem o recurso; desligar um gancho por vez com `-D DBG_x`
  acha o culpado em poucos builds.

## Rotina do mod chamada no meio de outra: preserve os registradores (Alien Soldier, 20/12/2026)
- Reescrever uma sub-rotina (aqui `RecLe`, recorde da SRAM) que passou a usar `a0` quebrou quem a chamava com `a0`
  no texto: a 2ª página do título travou. O `--testar` mostrou o `teste_extra` falhando, mas no meio da saída: leia a
  saída inteira da bateria (`grep FALHOU`), não só o fim.

## "Demonstração" pode ser outra coisa: confira o que a variável faz (Alien Soldier, 20/12/2026)
- `$A02A` parecia a demonstração (as entradas do jogador são ignoradas), mas é "cena automática": aparece no começo
  de fases e na tela de armas. Usar como "demonstração" bloqueou o P2 nessas fases e a tela de armas do P2. A
  demonstração de verdade (`$FF5A`) é a que o título liga quando o relógio dele estoura.

## HUD na janela da VDP no widescreen: vire sprites (ZAMN, 20/12/2026)
- No Wide a janela só funciona em faixas horizontais inteiras (reg. 17 = 0) e desenha 42 células; janela em coluna
  quebra. Para HUD de canto, sprites: copie o padrão de cada célula da janela para uma área livre da VRAM (a própria
  tabela da janela, desligada), aplicando o espelho da célula no software (inverter as linhas; inverter os bytes do
  long com `rol.w #8 / swap / rol.w #8` e trocar os nibbles), e junte as células de uma paleta num sprite de até 4×4.
- Copie só a célula que mudou (cache do valor da célula por padrão) e, para saber o que mudou, compare o buffer de
  origem com uma sombra (`cmpm.w` + `dbne`) antes de varrer as células: conferir 119 células a cada tiro (a munição
  muda) custou 1 quadro por segundo a 100% no ZAMN.
- Os padrões do HUD chegam à VRAM depois da rotina que monta o HUD: releia tudo uns 30 quadros depois do início da fase.
- Ordem na lista de sprites = prioridade: entrada antes desenha por cima. HUD dos jogadores no começo (muitos jogos já
  sabem reservar entradas iniciais, como a tela de título), radar no FIM da lista para os pontos (objetos do jogo)
  ficarem por cima dele; baixe o limite de entradas do jogo no mesmo tanto.

## Streamer de linha no widescreen: reescreva a linha inteira, não alongue (ZAMN, 20/12/2026)
- A linha nova do original cobre a vista estreita (34 células, 5 blocos num buffer de 80 bytes). Em vez de remendar
  cada constante, troque a montagem da linha por uma rotina que lê N blocos (prendendo o índice no último bloco do
  mapa) num buffer próprio e manda N células pela mesma fila de DMA, partida na coluna 63 do plano.
- A rotina de fila do jogo pode estragar registradores (no ZAMN `$1C2E` muda d3 e d5-d7): guarde o que precisa entre
  as duas metades e o que quem chama o streamer usa (`movem` na entrada).
- Teste do streamer sem imagem: refaça o plano a partir do mapa (ponteiros de bloco na RAM; blocos na ROM ou na RAM)
  e compare com a nametable lida do savestate em toda a área visível. A linha/coluna da borda chega na V-int seguinte
  (igual ao original): só conta o que ainda está errado alguns quadros depois, pela coordenada do mundo, e espere a
  câmera parar antes de conferir os cantos do mapa.

## Controle mais responsivo: meça antes de mexer (ZAMN, 20/12/2026)
- Antes de "pôr tiro automático" ou "tirar a inércia", meça no original: no ZAMN segurar o botão já repetia o tiro na
  cadência máxima de todas as armas (tiros em 480 quadros segurando = o melhor ritmo de toques, 13 armas em 13
  processos) e parar/virar já era na hora. O trabalho virou só conferir que continua igual.
- Atraso de entrada sem imagem: do mesmo savestate, rode N quadros sem botão guardando `screen_hash()` e depois com o
  botão; o primeiro quadro em que o hash difere é o atraso. Repita em vários pontos (6 amostras por botão).
- O atraso típico de 2 quadros vem do encadeamento: a tarefa lê o botão e move o objeto, a câmera roda na V-int
  seguinte e a lista de sprites no começo da volta seguinte. Rodar câmera e lista de sprites no FIM da volta (câmera
  com as interrupções fechadas, porque a fila de DMA dela é a mesma da V-int) e pular a chamada da câmera na V-int
  quando ela já rodou tira 1 quadro, sem mudar a lógica. Primeira volta do boot: só depois que o laço já passou uma
  vez pelo começo (o jogo ainda não iniciou o sistema de sprites).
- O tiro que só sai no quadro seguinte ao aperto (a animação troca primeiro) pode sair no mesmo quadro chamando a
  rotina de tiro quando o botão acabou de mudar; confira que a cadência de toques não passa da de segurar.

## Pilha de tarefa pequena: código novo guarda registradores na RAM (ZAMN, 20/12/2026)
- Jogo com escalonador de tarefas pode dar só algumas dezenas de bytes de pilha por tarefa (ZAMN: 88, com canário
  "MARK" no fundo). Um `movem.l d0-d7/a0-a5,-(sp)` (56 bytes) num gancho dentro da tarefa estoura e o jogo trava em
  lugar sem relação (no ZAMN: erro $4C só quando o jogador anda até uma parede).
- Meça a folga: encha a pilha da tarefa com uma sentinela entre o fundo e o SP salvo, jogue uns 1000 quadros com
  entrada aleatória e veja o menor byte tocado. Guarde registradores em RAM fixa (uma área por rotina, sem reentrada)
  e conte quantos bytes o mod desce além do original (cada `jsr` a mais são 4).

## Deslizar nas quinas e passo maior sem atravessar parede (ZAMN, 20/12/2026)
- Passo maior: some o passo do original num acumulador por jogador e dê 1 px a mais a cada 4 (+25%); nenhum passo
  passa de 3 px, menos que a célula de colisão (8), e o teste de mapa continua o do jogo.
- Com passo maior o jogador para mais longe da parede: se o passo bateu no mapa, tente os passos menores antes
  (encostar, como o original fazia com 1-2 px).
- Quina: andando reto e preso no mapa, procure de 1 a 8 px para cada lado um ponto de onde o passo passa, com o caminho
  até lá livre, e ande min(passo, distância) para o lado pelos mesmos testes do jogo (mapa, trela, objetos, borda),
  sem a rotina de células especiais (porta, água), que tem efeito. Guarde onde a procura falhou (posição e direção por
  jogador): contra uma parede reta ela se repetia a cada quadro e custava ~1 quadro por segundo na fase mais pesada.
- Teste sem imagem: refaça a colisão do jogo em Python (caixa e atributos das células) e (1) ache quinas reais no
  mapa, ponha o jogador rente e confira que no mod passa e na referência para; (2) passeie ao acaso nas fases e
  confira que a caixa nunca fica em parede pura (exclua as células com efeito, como a porta que a chave abre, e os
  estados fora do normal, como o pulo do trampolim). Rode a referência junto para calibrar o verificador.

## Mudança de jogabilidade muda o caminho dos testes: bugs antigos aparecem (ZAMN, 20/12/2026)
- Andar mais rápido e deslizar mudou por onde os testes aleatórios passam e trouxe à tona dois defeitos da seção
  anterior (widescreen) que os testes não pegavam: lista de sprites passando de 80 (o limite baixado com `beq`, que um
  objeto de várias peças pulava; o radar escrevia em cima da fila de DMA seguinte e a V-int lia ponteiro ímpar) e
  peça com X de hardware 0 (a vista larga começa no X 88; uma peça à esquerda do objeto na borda da janela chega a 0
  ou 512 e esconde a linha).
- Quando um crash aparece só no mod, rode a mesma situação com várias sementes em cada montagem (mod, mod sem cada
  parte, referência sem a seção nova, original): uma semente só é sorte. No ZAMN a referência sem a seção nova também
  quebrava (2 de 6) e o original nunca (0 de 12): o defeito era da seção anterior.
- Limite de lista testado com `beq` só serve se o contador sobe de 1 em 1; entre objetos de várias peças use `bcc`.
- Para achar quem estraga uma fila, guarde o savestate e as entradas dos últimos quadros antes do erro, refaça quadro a
  quadro e despeje a fila em hexa: no ZAMN o começo dela tinha registros de 8 bytes com o padrão do HUD (y, tamanho,
  atributo, x): era a lista de sprites transbordando.

## Recomeço de fase, co-op e menu de pausa num jogo de tarefas (ZAMN, 20/12/2026)
- **Recomeço de fase sem reescrever o jogo:** guarde na entrada da fase tudo o que passa de uma fase para a outra
  (estruturas dos jogadores, fase, presença/personagem, contadores globais como os vizinhos) e, para recomeçar, faça
  a fase "acabar" pelo caminho normal do jogo (a rotina de fim que mata tarefas e objetos), devolva a cópia e salte
  para o começo da fase. Copie só o que é estado: no ZAMN `$FFFC0C` é um ponteiro que a fase refaz, e devolvê-lo
  zerado é risco à toa. Pular a apresentação da fase no recomeço economiza ~8 s.
- **Sair de uma rotina-mestre de dentro de uma sub-rotina dela:** se a mestre chama a pausa em dois lugares e só um
  testa o retorno, o gancho na pausa pode descartar o próprio retorno (`addq.l #4,sp`) e devolver o código de saída
  da mestre, desde que a mestre não guarde nada na pilha dentro dos laços (confira na disassembly).
- **Objeto e tarefa têm dono:** quando a rotina que solta objetos confere a tarefa dona (ZAMN `$3EE8`, erro $34),
  tirar um jogador de campo tem de acontecer na tarefa dele. Ponha uma bandeira e deixe o gancho que roda a cada volta
  da tarefa do jogador fazer a saída (como o original faz quando acabam as vidas).
- **Criar tarefa estraga registradores que parecem seguros:** a busca de slot do ZAMN (`$4302`) usa d7 como contador
  e estraga d0, d1, a1-a5. O mod usava d7 como índice do jogador depois do `jsr` e a bandeira ia para o lugar errado.
  Antes de usar um registrador depois de chamar o jogo, olhe a rotina inteira, inclusive as sub-rotinas.
- **Jogador que entra no meio da fase:** além de zerar a estrutura como o jogo faz no começo, preencha o que a entrada
  da fase copiaria (no ZAMN, munição e quantidade do item na mão: com 0 não atira) e dê o estado de "voltou" do
  original (invulnerável piscando) logo no começo da tarefa dele, antes do primeiro teste de dano: dado na primeira
  volta do laço, a 400% ele já apanhava no primeiro quadro. Botão de tiro segurado desde antes só atira depois de
  solto: o teste tem de apertar de novo.
- **Menu dentro da pausa com pilha de tarefa de 88 bytes:** se o jogo refaz o SP do laço principal a cada volta
  (`lea $1000000,sp`), a pilha do laço principal está livre enquanto uma tarefa roda; o menu troca o SP para lá, guarda
  o SP da tarefa na RAM e devolve antes de voltar ao código do jogo.
- **Texto de menu em sprites com HUD de sprites:** reaproveite tiles que somem enquanto o menu está aberto (no ZAMN,
  os do radar), esconda quem os usa e mande redesenhar ao fechar. Ponha a rotina que escreve as entradas dentro da
  faixa de código que a V-int já protege, ou acrescente a faixa. A pausa escurece a paleta: acenda só a cor do texto
  e devolva o valor escurecido ao fechar, para o jogo clarear do mesmo ponto.

## Registrador "livre" pode ser de uma interrupção: A6 da H-int (Alien Soldier, 20/12/2026)
- No chefe final do Alien Soldier a H-int (copiada para a RAM, `$FFEE00`) lê a tabela de raster por A6, que ela não
  salva: A6 é dela enquanto a luta dura. O mod usava A6 numa rotina que roda com a interrupção aberta; a H-int lia a
  tabela errada, escrevia no registrador 1 do VDP e desligava a V-int. O jogo parava em `STOP` para sempre.
- **Como achar:** jogo parado sem crash → ler PC, SR e registradores do savestate (procure o par PC/SR do 68k) e os
  registradores do VDP. V-int desligada (reg. 1 sem o bit 5) com o PC num `STOP` é sintoma de interrupção que escreveu
  no VDP com dado errado.
- **Regra:** antes de usar um registrador de endereço em código que roda com interrupção aberta, procure no Ghidra
  rotinas de interrupção (inclusive as copiadas para a RAM) que usem `(An)+` sem salvar An. Na dúvida, deixe A6 de
  fora (`movem d0-d7/a0-a5`).

## Slot parceiro em deslocamento fixo: o 2º banco de tiros pisa nos objetos (Alien Soldier, 20/12/2026)
- A rotina do tiro guarda um efeito em `A5+$300` (o slot k do banco tem parceiro no k+8). Com o banco do P2 logo
  depois, o `+$300` dele caiu nos objetos: o chefe da fase 6 virava explosão e o jogo travava. Ao dobrar uma tabela de
  slots para o 2º jogador, procure `adda.w #N,aX` / `lea N(aX)` nas rotinas que rodam sobre ela e confira onde cai
  cada deslocamento com o banco novo. Mover o parceiro para outra vaga só funciona se o caminho de volta (o efeito
  que acha o tiro em `-$300`) também for ensinado: sem isso o efeito não segue o tiro e a arma deixa de ferir. Não use
  o alocador de efeitos do jogo para isso sem conferir que ele não cai dentro do bloco de slots de um chefe (no Alien
  Soldier, 29 slots a partir do primeiro; o chefe da fase 8 não sumia ao morrer). Busque vaga na mesma direção do
  alocador do jogo: os slots do fim da lista as fases usam em endereço fixo (busca de cima para baixo travou uma
  fase que cria um objeto no último slot). Sem lugar: um objeto de descarte.

## 2º jogador por troca de estado: flags globais de modo ficam de fora (Alien Soldier, 20/12/2026)
- O P2 roda pelo código do P1 trocando ~300 bytes com uma sombra. Uma flag global (`$8144` bit 0, modo especial do
  jogador) liga um desvio para outra máquina de estados, e quem a liga zera o estado do objeto em `$A400`. Se isso
  acontece no passe do P2, quem recebe o zero é o P2; o P1 entra no modo com o estado do jogo normal e o salto
  indexado sem limite cai no meio de uma instrução (CPU parada). Só aparecia com overclock, porque muda o quadro em
  que o evento cai.
- **Regra:** para cada `jmp (pc,dn)` da rotina do jogador, liste a variável que indexa e confira, nos dois jogadores,
  que ela está no intervalo da tabela sempre que o desvio está ativo. Lembre que durante o passe do 2º jogador os
  endereços do 1º são dele.
- Ler a pilha no savestate travado deu a cadeia inteira: o frame da exceção (SR, PC) e, acima, os retornos de quem
  chamou, inclusive os do mod.

## Teste de quadro a quadro: conte sequências, não quadros (Alien Soldier, 20/12/2026)
- O teste do sprite do P2 achava 1 quadro errado em várias fases. A causa é real e pequena: a fila de DMA do jogo é
  lida, aumentada e gravada de volta, e a V-int que põe as entradas do P2 no meio disso as perde. Falhar em qualquer
  quadro fazia a bateria inteira vermelha por ruído; aceitar tudo esconderia os 19 quadros seguidos da fase 4 no
  Wide. O critério que separa: no máximo N quadros seguidos e N sequências por fase, e a correção (reenviar os tiles a
  cada 4 voltas) garante o N.
- Antes de culpar o mod, compare com as condições do teste: P2 fora da tela, estado sujo de um quadro, cena automática
  e o mesmo ponto de partida para os dois jogadores (o chefe mira em quem está mais perto) deram falsos defeitos.

## Rolagem automática a dois mais lenta a 100% (Alien Soldier, 20/12/2026)
- A câmera de rolagem automática anda um tanto por volta da lógica, não por quadro: a 100% com dois jogadores a lógica
  cai a 30 voltas/s e a rolagem anda à metade. Antes de procurar bug na câmera do co-op, meça as voltas (`$A280`) e
  compare a 400%.

## Save em SRAM com menu próprio no título (ZAMN, 20/12/2026)
- Reaproveite a tela de senha do jogo como fundo do menu novo: a rotina que a prepara (fundo, fonte, fade) e a de
  texto já existem; o menu só escreve cadeias no buffer e manda o DMA. Linhas curtas (≤ 11 letras de fonte grande)
  cabem também nas faixas do Wide.
- Os rótulos do asl são globais entre os arquivos incluídos: prefixo próprio por arquivo (`Tm*`, `Sv*`) evita
  "symbol double defined" e locais fora de escopo.
- Teste por texto, não por imagem: decodifique o plano A da VRAM pela tabela da fonte (pares de tiles; letras que
  dividem um tile, como C e G, só se separam pelo par). O atributo (paleta) diz qual item está aceso.
- `md.sram()` devolve só até o último byte ≠ $FF: complete com $FF até 64 KiB antes de comparar ou gravar em arquivo.
  "Desligar" = outro processo com `load_sram` antes do primeiro `run`.
- Assinatura do slot apagada antes de gravar e escrita por último; soma + faixa de valores (fase, vizinhos) na
  validação: slot meio gravado ou corrompido aparece vazio, nunca carrega lixo.
- Tela do original que ninguém testou pode estar quebrada por uma seção anterior: a CONTROL OPTIONS congelava porque
  a mudança de latência (MontaSprites no fim da volta) rodava na mesma volta em que `$3822` marcava todo o cache de
  sprites como "em uso". Ao abrir um caminho novo para uma tela antiga, teste a tela no mod sem o seu código
  (`-D SEM_...`) antes de culpar o seu. Tarefa parada e laço sem andar (`$FFF9D0` fixo) → `mdtrace --trace` mostra
  onde o laço principal gira.
- Recompensa no fim da fase: o próprio fim de fase soma pontos (vizinhos salvos) antes do XP; teste de limiar precisa
  de folga, não de "1 ponto abaixo".

## Balanceamento de inimigo: meça com o alvo preso e confira o imediato (ZAMN, 20/12/2026)
- Velocidade de monstro: leia o caminho do código, não só a tabela de passo. No ZAMN a perseguição chama a rotina de
  passo com `jsr` e depois **cai nela** de novo: o passo vale 2 vezes por volta, e a velocidade real era o dobro da
  anotada. Meça px por quadro só nos quadros em que ele está no estado de perseguir e longe do jogador.
- Diminuir o passo pode disparar o detector de "travado" do próprio monstro (anda menos de N px → soma contador →
  desiste e anda à toa). Mude o limite junto.
- Golpes por minuto parado ao lado de um monstro raramente dependem da chance de ataque: o corpo também machuca e o
  limite é a invulnerabilidade do jogador depois do golpe. Meça variando um número por vez antes de escolher qual mexer.
- Tempo para matar por arma sem bot que erra: mate os outros, escreva a posição do alvo a cada quadro a uma distância
  fixa na frente do jogador (várias distâncias, savestate reaproveitado, vale a melhor), munição 999 e botão preso.
  Armas de curto alcance só aparecem a 16-24 px.
- `move.w #imm,(d16,An)`: o imediato vem **antes** do deslocamento (`3D7C iiii dddd`). Remendar o endereço do fim
  muda o deslocamento, não o valor (a vida virou 0 e a medida "matava" com um tiro). Confira o valor lido na RAM
  depois do remendo, não só o relatório do `mdpatch`.
- `-D` do `mdpatch`/asl: valor em decimal (`0D7h` falha na linha de comando).
- Munição "por fase" sem jogar: teleporte o ator do jogador até cada item da lista da fase e some o ganho; algumas
  pegadas falham conforme a ROM (objeto ainda não criado), então compare o total por pegada com a tabela e não as fases
  uma a uma entre ROMs.

## Sprite de HUD no fim da lista some com a lista cheia; rodízio sem mexer na lista (Zombies Ate My Neighbors, 20/12/2026)

- **Sintoma:** o radar (5 sprites do HUD do mod) faltava de 10 a 82 quadros por minuto na fase 16 em 2P: ele ia no fim
  da lista de sprites e não sobrava lugar com 75+ entradas. No fim da lista ele também era o primeiro a sumir na linha
  (passando de 20 sprites/320 px).
- **Correção:** escrever o HUD logo depois dos objetos fixos de tela (chave $7FFF no começo da lista ordenada, como os
  pontos do radar, que precisam ficar por cima dele), no gancho do "próximo nó" do montador; o limite de entradas dos
  objetos vira uma variável (75 enquanto o radar não saiu, 80 depois). O preço: nas linhas do radar, quem some agora é
  peça de monstro (o radar tem prioridade). Medido antes/depois e mostrado a quem pede o mod.
- **Rodízio:** com a lista cheia (60+ entradas no quadro anterior, por 30 quadros), um quadro sim, um não, o passeio
  começa no nó do meio da parte não fixa e dá a volta. A lista ligada não muda (a colisão do jogo, depois, usa os
  vizinhos na ordem por Y). Objeto fora da lista cheia passou de até 12 quadros seguidos para no máximo 1. Perda na
  linha com mais da metade das peças sobrando não se resolve com metades: continua havendo peças perdidas seguidas.
- **Medir:** a simulação de quem fica fora da lista tem de repetir a ordem do passeio (o rodízio); comparar original x
  mod pelo total de várias sementes, porque o jogo ao acaso diverge assim que o tempo muda.

## Acelerar tela com START: na espera da V-int, com a fila de DMA vazia (Zombies Ate My Neighbors, 20/12/2026)

- Telas entre fases costumam esperar com chamadas diretas da espera do VBlank (o laço de tarefas fica parado), não só
  com o "dorme N voltas". Acelerar no laço principal não pega nada; na própria espera (EsperaDorme), pular até K
  esperas por V-int pega as duas.
- Só pular com a fila de DMA da V-int vazia e sem padrões de sprite pendentes: a V-int manda um DMA por quadro, e
  pular com fila cheia estoura a fila.
- O START novo (apertado agora) é conferido a cada espera; a carga da fase (CPU pura, tela escura) não acelera.
- Contagem de pontos acelerada dá os mesmos pontos (são as mesmas voltas). Depois dela, segurar o total ~1 s.

## Tela H32 no Wide com plano de 32 colunas: 64 colunas refazendo os DMAs da fila (Zombies Ate My Neighbors, 20/12/2026)

- Com o plano de 32 células, as faixas de 40 px do Wide mostram as colunas do outro lado (texto repetido). Trocar o
  registro 16 para 64 x 32 e refazer, pela CPU, cada DMA de plano da fila na disposição de 64 colunas (linha de 128
  bytes) resolve sem redesenhar a tela: colunas 0-31 = as do original, 32-63 = célula vazia (planos de texto) ou a
  cópia das 0-31 (desenho de fundo; a rolagem continua igual porque o plano se repete a cada 256 px).
- Mudar o plano só no primeiro DMA de plano da tela (a tela já está escura): ligar a conversão antes do escurecer
  embaralha a tela anterior. Desligar só para de converter: a tela seguinte escreve o registro 16 dela.
- O registro 16 que a VDP está usando não está na sombra da RAM: no savestate do Genesis Plus GX 1.7 os registradores
  ficam logo depois da VSRAM (`VRAM_NO_STATE` + $10100).
- Teste por tabela de nomes: célula não vazia nas faixas que também aparece no meio do mesmo plano = repetida; pular
  quadros com a CRAM toda preta (carga).

## Revisão visual no núcleo Wide, com a câmera de verdade e o plano inteiro (Castle of Illusion, 20/12/2026)
- O jogador usa o núcleo Wide: print de defeito se reproduz e se compara no Wide. Uma revisão que só olhou o núcleo
  de 320 não diz nada das faixas de 40 px.
- Achar a posição de um print: guie a câmera em grade e compare a imagem (só o miolo, longe dos botões da tela de
  toque; recorte a área do jogo antes: no celular a tela pode estar deslocada) com o print; refine de 2 em 2 px. Na
  câmera achada, o que difere do mapa é defeito; o que difere só em objetos é jogo.
- Teste de plano com a câmera guiada (`CAM_TESTE`) não passa pela lógica da câmera do mod: um pulo de câmera da câmera
  nova não aparece. Faça também um teste com a câmera de verdade (Mickey largado em grade, caindo e jogando).
- Confira o plano inteiro que o streamer mantém em volta da câmera (no Castle, 32x32 blocos), não só a vista: uma linha
  velha escrita 8 blocos acima da tela só aparece quando o jogador sobe de novo, e o teste a pega na hora.
- Streamer de uma linha/coluna por cruzamento de 16 px: a câmera do mod nunca pode andar 16 px ou mais num quadro.
  Zona morta que muda de tamanho (olhar à frente, descer na queda) volta aos poucos, nunca de uma vez, e uma trava
  final no dY/dX segura o resto. Com 16 px num eixo e 8 no outro no mesmo quadro já sobrou coluna velha.
- Foto tirada num quadro perdido (`$F400` = 0, laço no meio) pode pegar um escritor entre a RAM e a VRAM: confira só
  quadros em que o laço terminou.


## Semente de sorteio: misturar o tempo do jogador com soma e embaralhar a cada parte (Zombies Ate My Neighbors, 20/12/2026)

Para semear um sorteio próprio (modo Roguelike) com o "tempo do jogador", juntei com xor vários contadores do jogo
(quadros, sorteio do jogo, contador de menu). Dois atrasos diferentes no menu (5 e 37 quadros) deram **a mesma semente**:
os contadores andam juntos (o sorteio do jogo roda uma vez por quadro, como o contador de quadros) e o xor das
diferenças se cancelou. Conserto: somar uma parte, passar o xorshift, somar a próxima, passar de novo. Teste que pegou:
sementes de 4 atrasos diferentes por núcleo têm de ser todas diferentes. E deixe uma porta para semente fixa
(variável de RAM que o jogo nunca escreve, `MO_FIXA`) e um modelo do sorteio em Python: o teste confere a sequência
inteira de fases da ROM contra o modelo, nos dois núcleos.

## Fim de fase pela RAM esbarra em caminhos do original: fase bônus e cenas que esperam botão (ZAMN, 20/12/2026)

Num modo com fases sorteadas, o atalho de fim de fase pela RAM caiu em dois caminhos que o teste não previa: (1) o
robô passava pelo pegável de fase bônus e o original carregava a bônus no lugar da fase sorteada (a sequência "errava"
o modelo); (2) o fim da fase $30 tem uma cena de ~5000 quadros que só anda com botão, e o tempo-limite de 5000 quadros
estourava. Antes de culpar o código novo, rode a mesma transição na ROM original (`ROM_ORIG`) e meça; e deixe o teste
reconhecer o caminho do original (fase bônus = dados da fase diferentes dos da tabela) em vez de esconder a diferença.

## Remendo de imediato em instrução com deslocamento: o imediato vem antes (ZAMN, 20/12/2026)

Para esconder um objeto do menu, a seção 5 trocou o Y de `move.w #$C8,($6,a0)` gravando `$1C0` em `instrução+4`. Nessa
instrução (`317C iiii dddd`) o **imediato vem antes do deslocamento**: o remendo caiu no deslocamento, o jogo passou a
gravar `$C8` em `($1C0,a0)` (memória de outro objeto) e o Y ficou 0 — o OPTIONS aparecia cortado no alto da tela, e
nenhum teste de RAM pegou porque o menu ainda funcionava. Ao remendar operando de instrução, confira no `mdis` do build
que a instrução inteira ficou como você queria (não só que o relatório do `mdpatch` mostra a faixa), e numa tela fixa
liste os sprites na VRAM: entradas com Y perto de 0 ou de 512 são objetos que "deviam estar fora".

## MD+ (MegaSD): o que dá para testar sem o hardware (ZAMN, 20/12/2026)

- Patch "MD+ Compatible" de terceiros pode não ter código MD+ nenhum: o do Roguelike do ZAMN só mudava o próprio código
  de lugar para conviver com outro hack. Busque `$3F7FA`/`$3F7FE` (e `$CD54`) nos bytes antes de concluir algo.
- Protocolo (o mesmo da Xeno Crisis DE em `roms/`): `$CD54` em `$3F7FA`, comando em `$3F7FE`, `$0000` em `$3F7FA`;
  `$12nn` faixa em laço, `$11nn` uma vez, `$13xx` pausa, `$14xx` retoma. Escrita em ROM é ignorada sem MegaSD.
- O **`mdtrace --watch 3F7FE:2:w` pega escrita em endereço de ROM**: dá para conferir o momento e o valor de cada
  comando. Uma montagem só de teste que liga o MD+ sem detectar (`-D MDPLUS_FORCA=1`) e contadores na RAM (`MP_NCMD`,
  `MP_ULT`) deixam o `mdtest` conferir música por música; a ROM de entrega tem de escrever só a sonda do boot.
- "Sem MD+ nada muda" é o passo a passo do `teste_base` com a referência montada sem o módulo e o mod com ele.
- Num driver GEMS, separar música de efeito pelo **número de canais** da sequência no banco (`gemsinit` recebe os 4
  bancos; o de sequências é uma tabela little-endian, 1º byte de cada uma = canais): 5+ canais = música ou jingle.
  Jingle que toca por cima da música (ou depois de "para tudo") fica no FM; só as músicas em laço vão para o CD.
- A detecção (ID "RATE" em `$3F7F6` com a janela aberta) veio de memória da documentação: marque como não conferida em
  hardware; se estiver errada, o efeito é só não ligar o MD+.
- **Só faça MD+ com um pacote de áudio do jogo** (seção 10 do ZAMN, decisão de design): sem as faixas, num MegaSD a
  música FM some (o comando `$12nn` corta o FM e o CD não tem o que tocar). Sem pacote, nada de MD+.

## Rotina do mod chamada de dentro do MontaSprites: liste todo `jsr`/`bsr` para fora da faixa protegida (ZAMN, 20/12/2026)

O "radar faltando" raro da seção 7 (5 quadros em 43 mil, tabela de sprites da VRAM só com o HUD e a 1ª peça) era um
gancho de 10 bytes (`XPeca`, o X 0 das peças dos objetos fixos) chamado **de dentro** do MontaSprites, mas com o código
fora das faixas que o envio da V-int confere (PC interrompido no MontaSprites, nas `Pecas`, no HUD → não manda a
tabela). A V-int que caía nele mandava a lista pela metade. Procedimento que achou em minutos o que a seção 7 não
achou medindo: `mdis` do **build** na faixa protegida, filtrar `jsr`/`bsr`/`jmp` com destino absoluto fora dela, e para
cada destino perguntar "roda no meio da montagem?". Corrigido: 0 em 43.200 quadros. Vale para qualquer proteção por
faixa de PC (cópia de tabela na V-int, "não interromper aqui"): **todo gancho novo dentro da rotina protegida entra na
lista de faixas**, ou fica dentro de uma faixa já protegida.

## Rodízio de sprites: começo andando pela fase áurea, não metade sim, metade não (ZAMN, 20/12/2026)

Com a lista cheia, começar o passeio no meio um quadro sim, um não só ajuda quando sobra menos da metade na linha.
Começar no nó `fase × n / 256`, com a fase somando 158 (256 × 0,618) a cada quadro, espalha os começos pela lista
toda: uma peça no fim de uma multidão não fica mais presa no "lado perdedor" das duas ordens. Custa um `mulu` e o passeio
até o começo (já se contava a lista). Na fase 16 em 2P (núcleo normal), a mesma peça sumida seguida caiu de 14/36 para
7/29 quadros nas mesmas sementes (as corridas divergem um pouco, compare totais). Não mexe na lista que a colisão usa.

## Plano de 64 colunas numa tela H32 do Wide: confira se a tela escreve o plano fora da fila de DMA (ZAMN, 20/12/2026)

A conversão da seção 7 refaz os DMAs da fila (`$1A96`) no formato de 64 colunas; o que a tela escreve **direto na VDP**
(ou por outro caminho de DMA) continua no formato de 32 e sai **dobrado**: a linha r do plano de 32 vira a linha r/2 do
de 64, nas colunas 32-63 quando r é ímpar. No CONTROL OPTIONS do ZAMN o desenho do controle subiu para cima do título.
Antes de dar a tela por convertida, imprima o mapa do plano (`#` para célula não vazia) nas 64 colunas: conteúdo nas
colunas 32-63 de um plano em modo "vazio" é o sinal. Tela assim fica com o plano de 32 (pendência) ou ganha a
conversão também no outro caminho. Para a tela inteira, o teste guarda isso: "plano A em modo vazio só com a célula
vazia nas colunas 32-63, em todo quadro da tela".

## Hack alheio para comparar: BPS também serve; ache a fase pelos ponteiros que andam (ZAMN, 20/12/2026)

- O "IPS" do Escape The House! veio em **BPS** (o readme manda usar Floating BPS). Extraia só o patch e o readme para
  uma pasta nova (`ref/ips/<hack>/`), aplique com `mdtool.py aplicar` e compare; nada roda.
- Diff com 27 mil bytes em 5 mil faixas é quase tudo **dado deslocado**: o hack inseriu bytes e tudo depois andou. Leia
  a tabela de ponteiros das fases (`$296B0` no ZAMN) nas duas ROMs: o deslocamento muda onde a inserção aconteceu, e a
  fase cujo bloco cresceu é a mexida (ali, a fase 1: mapa, início dos jogadores e 24 itens em vez de 10). Nenhum código
  mudar a variável da fase confirma que ele não troca de fase.
- Código novo dele vem num `jmp` para a expansão: desmonte o destino (`mdis` na ROM aplicada). A meta de 20.000 pontos
  era um `cmpi.w #$4E20` com `bge` na **palavra baixa** de um long: falha de 32.768 a 65.535. Ao refazer, compare o long.

## Passada longa sem crash: robô de 6 botões nos dois controles, em todas as fases e modos (ZAMN, 20/12/2026)

`testes/teste_longo.py`: robô ao acaso com o controle de 6 botões (anda, atira, usa e troca arma e item, segura C,
START de vez em quando = pausa e escolhas no menu), o controle 2 entrando e jogando, nas 49 fases e nos 3 modos, nos
dois núcleos, a 100% e a 500%. Só confere o que quebra: tela de erro, laço parado mais de 30 s de jogo, V-int parada. É
barato (12 processos, poucos minutos) e passa por caminhos que nenhum teste dirigido escolhe (game over no meio do
menu, P2 entrando na porta, recomeço durante a pausa). Use o controle de 6 botões nele: o resto da bateria usa o de 3.

## Sentinela de RAM livre também no fim do jogo, na ROM original (ZAMN, 20/12/2026)

A RAM "que o jogo nunca escreve" foi medida nas fases; o fim do jogo (cena final, créditos, registro de nome, recordes)
ficou de fora até a seção 10. Teste próprio (`teste_ram.py`): na ROM **original**, encha a faixa de `$A5` depois do
boot, passe pelo fim (com pontos para o registro de nome) até voltar ao título, e confira a faixa intacta. Junto, um
caso estático: todo `NOME equ $FFFFxxxx` do patch dentro da faixa (pega variável nova posta fora por engano).

## Rotina do jogo trocada pelo mod: liste todos os chamadores, e confira a tela em todo quadro (Castle of Illusion, 20/12/2026)
- O mod trocou o redesenho do TRIES (`$9BE4`) pelo texto STAGE pensando só na carga da fase, mas o jogo chamava a mesma
  rotina no começo da morte (dano e buraco), com o HUD já deslocado pelo Wide: "22-1" durante a morte. Antes de trocar
  uma rotina, liste quem a chama, também por `jsr/bsr (d16,pc)` (no Castle quase todo `jsr` curto é relativo ao PC, e a
  busca só por `jsr abs.l` não acha nenhum).
- O teste conferia o HUD só depois da recarga, e matava pelo bit de morto, sem passar pelo dano: um defeito que dura a
  animação inteira não aparece. Texto de tela do mod se confere em **todo quadro** do caminho, e o caminho de morte do
  teste tem de ser o do jogador (dano de verdade, buraco de verdade), não só o atalho pela RAM.

## Mudança "só no andar e pular" esbarra em mecânicas que mexem nos mesmos bits (Castle of Illusion, 20/12/2026)
- A gelatina da 2-2 zera os bits do pulo (`$F406`) e trava o tempo de segurar (`$F405`) a cada quadro; o corte do pulo
  do controle novo lia esses mesmos bits e cortava todo pulo ali. Os testes de controle e de saltos críticos não
  passaram por ela (o robô dos saltos sai parado, e a gelatina é bloco animado, gravado no mapa só quando à vista).
- Antes de dar um controle novo por pronto, procure quem mais grava as variáveis que ele lê (`$F405`/`$F406`: pousos,
  gelatina, espinho) e meça cada caso contra o original com um robô que tente todas as cadências (aqui: só toques e
  toques com o último seguro), não só uma.
- Conserto restrito ao caso: marca "estava na gelatina" pela própria colisão e só ali muda o comportamento; prova de
  que o resto não mudou = montagem sem o conserto (`-D SEM_GELATINA`) e o mesmo robô em várias fases, comparando a RAM
  quadro a quadro pelo contador de quadros do jogo.
- Bloco animado só vira chão/gelatina no mapa da RAM quando a câmera chega: teletransporte num teste espera a câmera
  assentar antes (senão o Mickey cai através).

## Sprites a mais no Wide: o limite de 320 px de sprite por linha continua (Castle of Illusion, 20/12/2026)
- Moldura/pillarbox feita de sprites gasta o orçamento de pixels de sprite de **toda** linha que cobre (4 colunas de
  24 px = 96 px). O VDP desenha no máximo 320 px de sprite por linha em H40, e o núcleo Wide mantém isso: numa cena com
  muitos sprites (o fim do arco-íris do Castle, 288 px numa linha) os últimos da lista somem, em degraus.
- Antes de pôr sprites fixos numa tela, some as larguras por linha da lista do jogo (tabela da RAM ou `$A800` da VRAM)
  no pior quadro. Se não couber, cubra pelo plano: colunas que só aparecem pela volta do plano podem virar tile preto
  com prioridade, sem custo de sprite.
- Teste que pega: a vista de 320 do meio do Wide tem de ser igual, pixel a pixel, à tela do núcleo normal em todo
  quadro (descontando os quadros em que os dois núcleos já diferem com a ROM original).

## Transição se aprova vendo o filme, não a RAM (Xeno Crisis, 24/12/2026)

- A bateria da v0.3 à v0.6 passava inteira, e quem pede o mod chamou o mod de "nosso pior projeto": no Wide a cortina entre
  telas não cobria as laterais, e a troca de área do Infinity montava a sala à vista, com os tiles errados. Os testes
  pulavam os subestados da troca (a exceção "área nova") ou só comparavam depois da tela pronta.
- **Como aplicar:** todo mod que mexe em tela ou pula uma tela do jogo: filmar cada troca no núcleo Wide (um quadro a
  cada 6, folha de contato com tela/subestado) ao lado do original no núcleo normal, e olhar. Pular uma tela do jogo
  leva junto o que ela fazia: cortina, fade, layout da VDP, rolagem. Exceção num teste visual pede olhar o trecho.
- **O teste que pega:** julgar a imagem célula a célula. Em cada quadro da troca, cada célula de 8 x 8 é a tela anterior,
  a cortina ou a tela nova final; o resto é defeito. As folgas (sprite que anda, bloco cortado pelo feixe) têm teto e
  saem no laudo. Modelo: `projetos/xeno-crisis/testes/teste_visual.py`.
- **HUD desenhado no plano durante a rolagem:** rolagem e HUD têm de ir no mesmo VBlank, pelo mesmo dono. Se a V-int
  atrasa, adiar os dois juntos (o quadro repetido não se nota; o HUD fora do lugar, sim).
- **Tremor de tela é outro dono da rolagem:** quem sincroniza rolagem e HUD tem de tratar também a rotina do tremor. Em
  teste de transição, forçar o tremor (escrever na RAM dele) em toda transição.
- **Medir também o vizinho do HUD:** a métrica olhava só os painéis e dava zero com restos do placar na borda da arena.
- **O compilador duplica trechos:** antes de dar um gancho por completo, procurar outras cópias do mesmo código na ROM
  (busca pelos bytes). No Xeno Crisis a gravação da rolagem vertical tinha duas, e a que rodava era a outra.
- **Contador V no VBlank é ambíguo:** em NTSC vai a `$EA` e volta a `$E5`. Para saber se ainda dá tempo, só `$E0-$E4`.
- **Limite de pixels num teste esconde defeito pequeno:** procurar a imagem que aparece e volta, não a que muda muito.
- **Tiles do mod dentro da tabela de rolagem** (livre com rolagem de tela inteira) viram lixo na tela seguinte, se ela
  rola por linha: zerar ao sair, depois de parar a V-int que os reenvia.
- **Forçar estado num teste cria defeito que não existe:** o placar do chefe forçado numa sala comum quebrava a parede
  também no original. Antes de consertar, chegar à tela jogando e comparar com a ROM base.
- **Montagem de comparação (`-D SEM_x`) quebra calada** quando um arquivo passa a citar símbolo de outro: rodar o teste
  que a usa logo depois de criar a dependência.
- **Quem escreve na VRAM:** `mdtrace ROM --watch C00000:8:w --max 3000000 --log arq` e agrupar por quadro e PC no Python:
  acha em um minuto a escrita direta na VDP que não passa por fila nem por rotina conhecida (a moldura do chefe).
- **"Nunca lido" e "nunca escrito" só valem para as telas percorridas** (v0.8): a faixa de ROM e a de RAM do mod eram do
  final e dos créditos, que nenhuma das 16 execuções alcançou; o Wide travava ao zerar o jogo desde a v0.1. Antes de tomar
  uma faixa, zerar o jogo em todos os modos, em 1P e 2P, no núcleo alvo. Banco fixo por cima de dados: repousar numa cópia
  limpa e ligar o banco do mod só durante a chamada.
- **Varrer também os modos e finais raros** (Boss Rush, final ruim): os dois últimos defeitos da v0.7 estavam lá, com a
  bateria inteira passando.

## Mudar o passo de uma rotina que espera "igual a zero" (Beyond Oasis, 24/12/2026)

Acelerar um contador que o jogo compara por igualdade (`tst`/`beq`) só é seguro se todo caminho cair no valor exato. No texto
rápido o passo era 4, ou 12 com botão preso, e os dois dividem 12; mas trocar de um para o outro no meio da linha pulava o zero e
a rotina passava a desenhar fora do buffer. Escolher o passo só no começo do ciclo. Teste: um aperto de 1 quadro em **cada** quadro
do ciclo; apertos ao acaso só acharam o defeito em 1 de 9 sessões de 20 minutos.

## Savestate da versão anterior: jogar bem não prova nada (Zero Tolerance, 24/12/2026)

O savestate da v0.8 rodou ~4.500 quadros iguais na v0.9 e só travou no fim de jogo: a pilha guardava um retorno
para o código do mod, que mudou de lugar. Antes de entregar, procurar na RAM do estado os longs que caem no código
novo e vêm logo depois de um `jsr`/`bsr`, trocar pelo endereço da ROM nova e testar até o fim de jogo e o título.
Exemplo e formato do arquivo: `projetos/zero-tolerance/NOTAS.md`, "Savestate de uma versão na outra".
