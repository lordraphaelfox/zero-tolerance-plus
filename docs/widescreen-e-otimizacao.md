# Widescreen e otimização: roteiro para todo mod

Todo mod tem vista larga e cumpre o critério de velocidade do `CLAUDE.md`. Este guia junta o que
Urban Strike (US), Zero Tolerance (ZT), The Immortal (IM), X-Men 2 (XM), Landstalker (LS) e Castle of Illusion (CI) ensinaram, na ordem de uso.
Detalhe de cada jogo: `projetos/<jogo>/NOTAS.md`. Outras lições: `licoes.md`.

## 1. Fatos do núcleo (não medir de novo)

**Genesis Plus GX Wide**, 10 colunas extras (padrão): 400 px, 40 de cada lado.

| Fato | Valor |
|---|---|
| Objeto do mundo na tela | `tela x = mundo x - câmera + 40` (a foto também começa 40 px antes) |
| Sprite (X de hardware) | `tela x = X - 88` (no núcleo normal, `X - 128`) |
| X de sprite | 9 bits: fora de 0-511 dá a volta e surge do outro lado. X = 0 mascara os sprites seguintes da linha |
| Sprites por linha | 25 (normal: 20); o bit 6 do status liga ao passar disso. Tabela: 80 |
| Pixels de sprite por linha | continua ~320 no Wide (CI: com 352 px na linha o fim do crédito sumia). Conta a largura inteira do sprite, espaços e transparência inclusos: sprite só sobre as letras (CI `gerar_titulo.py`), e some a moldura preta das telas fixas |
| Camada de janela | reg. 17 = 0 e janela horizontal; vertical sai errada. Desenha 42 células (x 32-367): a célula 0 cai em x = 32, e tela feita para 320 sai 8 px à esquerda do centro. Copie tudo uma célula à direita e tape as pontas (x 0-31 e 368-399) com sprites pretos (LS) |
| Plano de 64 colunas | 512 px, só 112 de sobra sobre os 400: o streamer tem de preencher os dois lados |
| DMA em H40 | ~7,6 KB por VBlank; passar disso custa um VBlank inteiro por quadro |
| Overclock | só vale ~80-150 quadros depois do boot **e de cada `load_state`**: aquecer 150-300 antes de medir |
| `STOP` com overclock | o núcleo ainda executa algumas instruções depois dele |
| Frameskip `auto` | quadro pulado não é desenhado e não liga colisão nem excesso de sprites |
| Troca H32 → H40 no VBlank | o núcleo passa a informar 1024 px (lixo à direita) até a próxima troca; trocar com o feixe nas linhas 32-191 (Ranger X, `licoes.md`). Confira `md._video[1]` = 400 no jogo inteiro |
| Rolagem vertical por coluna (reg. 11 bit 2) | a VSRAM tem 20 colunas de 16 px; no Wide a faixa esquerda usa a coluna 0 e a direita a coluna 19 (Alien Soldier, fase 16) |
| H32 | trocado para H32 no meio da imagem, sai com 336 px (os 256 no meio, 40 de cada lado); no VBlank informa 256 e desenha a partir do x = 40, cortando 40 px à direita (Ranger X, `licoes.md`). Plano de 32 colunas repete a tela nas faixas: plano de 64 refazendo os DMAs da fila (ZAMN seção 7, `licoes.md`) |

Quem pede o mod joga no aparelho de teste e no PC com o Wide a 400-500%. Frameskip foi desligado em 15/12/2026, mas o
mod tem de aguentar ligado: outros jogadores usam a própria configuração.

## 2. Antes de codar: três perguntas

1. **Como o jogo monta a tela?** Decide o custo e o caminho:

   | Tipo | Exemplo | O que deu trabalho |
   |---|---|---|
   | Scroll com janela de 512 px já desenhada | US | Pouco: deslocar limites da câmera e retângulos de objetos |
   | Scroll com streamer de colunas | XM | ~150 constantes de largura, streamer, câmera, chefes |
   | Vista em células montada por quadro, com moldura | IM | Buffers de RAM maiores, nametable, moldura, máscara |
   | Framebuffer por software (3D) | ZT | Tudo: CPU e DMA crescem com a largura; há teto de fps |
   | Salas fixas de 320 px montadas de peças ou de desenho pronto | XC | Arena mais larga exige arte que não existe: medir em Python antes (`licoes.md`, "refaça as salas em Python"); no XC só ~1 sala em 7 passou |

2. **Cabe?** RAM dos buffers novos (canário, ver `licoes.md` "RAM do mod"), tiles na VRAM (medir o pior
   momento: no IM a conta de um slot por célula dizia que faltava, e sobraram 182) e DMA por VBlank.
3. **Quanto custa?** Perfilador com o HV counter e simulação da CPU e do DMA extras (`licoes.md`, "Custo
   antes de implementar"). Só vale a pena em vista desenhada por software. No ZT mostrou o teto de
   ~20 fps antes de escrever a vista; leve a escolha a quem pede o mod nessa hora.

## 3. Arquitetura do patch

- `patch/wide.asm` separado, com `-D SEM_WIDE=1` montando sem ele: é o que os testes "igual ao
  original" comparam.
- **Um build para os dois núcleos** (modelo: XM). No boot, detecta o Wide e põe a margem M (0 ou 40)
  na RAM; cada constante de largura vira variável `base + mult*M`. M = 0 devolve o original, e o mesmo
  BPS serve a todos. Só vale se toda mudança couber nesse esquema; o IM e o ZT são só para o Wide.
- **Detecção: macros `SondaWide` e `SondaWideDados`** de `ferramentas/asm/nucleo.inc`, não reescrever.
  Já resolvem três falhas reais: o MAME contar colisão fora da tela, o Frameskip pular os quadros da sonda
  e o reset no meio da fase. O jogo só dá o gancho no boot (antes de ele iniciar a VDP) e 3 bytes de RAM.
  `MargemWide` preenche M e a tabela de variáveis de largura. Exemplo mínimo:
  `ferramentas/testes/nucleo_sonic.asm`; completo: `DetectaWide`, em `x-men-2/patch/wide.asm`.
  A sonda usa mais quadros no boot e isso muda sorteios: fixe o personagem/semente nos testes.
- **ROM cheia (4 MiB) e sorteio que lê o contador HV** (XC): código novo num banco SSF2 que é cópia de uma janela,
  e os ganchos do Wide escritos só nessa cópia, que fica fixa na janela só no Wide. Com M = 0 nenhum byte executado
  muda, nem um ciclo (`licoes.md`, "ROM cheia" e "Gancho no laço com M = 0").
- **Constantes de largura por gerador, não à mão** (modelo: `x-men-2/patch/gerar_wide.py`): acha o padrão
  de bytes, confere e emite remendos do mesmo tamanho. `cmpi.w #K,Dn` vira `cmp.w (VAR).w,Dn` sem gancho.

## 4. Lista do que depende da largura

Procure cada item; todos já apareceram em algum mod.

- [ ] Constantes: 320/$140, 160/$A0, $1C0, $60, 40/$28 colunas, e as variações com folga (336, 352...)
- [ ] Limites da câmera: parar M px antes de cada borda da fase; fase mais estreita que a vista = centrar.
      Cada eixo em separado, e medindo o que está desenhado: o mapa pode ter sobras longe da sala (origem de portas que abrem), e o que
      abre durante o jogo tem de entrar na medida. Tabela por sala no build, sem RAM. Modelo: `landstalker/testes/salas_centro.py` e
      `teste_centro.py`. A trava de distância do 2P deixa de valer no eixo em que a câmera está parada
- [ ] Streamer: distância desenhada dos dois lados; modo "faixa estreita" desligado
- [ ] Coluna a mais para o scroll fino (1-8 px mostram a coluna seguinte)
- [ ] Corte de sprites, e os que dão a volta (zerar o y de quem sai de 0-511)
- [ ] Nascer, ativar, desativar e sumir objetos: nada pode nascer dentro das faixas novas
- [ ] Inimigo fora da tela original: decidir se atira (no US o tiro ficou preso ao retângulo original)
- [ ] **Scripts e chefes que esperam `câmera >= X`**: a câmera agora para 40 px antes e o jogo trava
      esperando (Magneto, XM). Buscar toda comparação com a posição da câmera
- [ ] Entradas "deslizando da borda", tiros, mira, raios e efeitos que usam a largura da tela
- [ ] HUD nas bordas novas; barra de mensagem (camada de janela)
- [ ] Telas fixas (logos, título, menus, mapa, game over, créditos): medir as faixas **por cor**, não
      olhar uma a uma. Saídas: preto, ou espelho das 5 colunas da borda (`EspelhoFaixas`, XM; foi o que
      quem pede o mod pediu lá). Sala de jogo com cenário de verdade nas faixas não se espelha.
      **Espelho só em figura (parede, piso, céu): onde a borda tem texto ou HUD, a faixa fica preta** (licoes.md, 19/12/2026).
- [ ] Gráfico pré-carregado fora dos 320 px, que agora aparece
- [ ] **Redesenho de bloco por evento** (porta, ponte, baú que muda o mapa): a rotina que copia o bloco da RAM para a VRAM
      tem a sua própria janela de colunas, e o mod (ou o patch de terceiros) que alargou o streamer esquece dela. Na borda
      esquerda a coluna da câmera pode dar a volta (−1 vira largura − 1) e o bloco inteiro é descartado (Beyond Oasis,
      `$DC26`, sala `$0701`). Teste: andar até o gatilho e comparar o plano da VRAM com o mapa da RAM
- [ ] Som posicionado (lado e volume de quem está fora da tela) também usa a largura (Beyond Oasis `$12442`)
- [ ] Moldura que escondia sprites na borda: sem ela, conferir o X mínimo e o máximo na lista de sprites
- [ ] Posições novas do mod por fórmula da largura, nunca número solto
- [ ] Multiplayer: distância máxima entre jogadores cabe nos 400

**Limites que a rotina seguinte supõe:** ao adiantar ou mover o ponto do streamer, prenda o valor ao mapa.
Negativo num `dbra` parou o jogo por até 64 s (CloneA5, XM).

## 5. Otimização: em que ordem atacar

1. **Meça o laço principal, não o VBlank** (o contador de VBlank sobe 60/s mesmo com o jogo a 30). Ache um
   contador que sobe por volta do laço. Aqueça o overclock. Modelos: `urban-strike/patch/medir_lentidao.py`,
   `x-men-2/testes/teste_velocidade.py`.
   **A média engana: meça a pior volta.** No Castle of Illusion (CI) a média era 60 em todas as fases e o widescreen já
   deixava voltas a 2 linhas do fim do quadro, com V-ints perdidas de vez em quando. Folga = 224 menos o contador V
   (`$C00008`) na entrada da espera; para achar quem gasta, um amostrador do PC pela H-int a cada 4 linhas, só na
   montagem de medição (CI `patch/otimo.asm`, `PERFIL=4`; modelo do Landstalker: marcas por rotina).
2. **Separe de quem é a lentidão**: do jogo (o laço perde passadas), do DMA (passa de ~7,6 KB), ou do
   **emulador/aparelho** (laço a 60 e mesmo assim engasga). No XM era o terceiro caso: o laço
   estava cheio e a suspeita foi para frameskip, taxa do monitor e custo de emulação. Rode também o original.
3. **Corrida com a V-int em overclock:** jogo que espera o bit VB do status, e não uma flag da V-int, corta
   sprites a 400-500%. Procure esse laço em todo jogo novo. Correção: a macro
   `EsperaVBlank` (`nucleo.inc`), que também dorme.
4. **Espera do VBlank com `STOP`** (dezenas de esperas espalhadas: ache-as por padrão de bytes e gere os ganchos, como
   `beyond-oasis/patch/gerar_esperas.py` → `esperas.inc`; 148 laços de uma instrução): -29 a -44% do tempo de emulação a 500%, sem mudar o jogo. É o maior ganho
   por esforço para o aparelho de teste, e está pronto em `nucleo.inc`. Escolha pela espera do jogo:
   - **flag que a V-int muda** (`tst.b FLAG` em laço, como no Sonic 1): `EsperaFlag FLAG, beq.s, $2300`;
   - **bit VB do status** (X-Men 2): `EsperaVBlank`. Confira antes se a cópia do registrador 1 na RAM marca a
     tela ligada: com a tela desligada o bit VB fica sempre ligado e a espera por ele trava.
   No Sonic 1, a 500%: -34 a -41% com `EsperaFlag`.
   Espera num lugar que não dá para remendar (janela fixa do SSF2, ou ciclo a mais que muda o sorteio): pegue-a com
   uma H-int armada logo antes dela (XC, `licoes.md`, "Espera do VBlank em janela sem banco").
5. **Tela: escreva só o que mudou.** Sentinelas lidas da VRAM dizem se o jogo redesenhou (ZT); dica e
   HUD só quando o valor muda (IM).
6. **Lista de sprites e DMA no VBlank:** trocada no meio da tela, pisca (ZT, `patch/sat.asm`).
7. **Objetos:** carregar só perto da tela rende mais que cortar inimigos (US, NEW+).
8. **Ritmo fixo quando o fps varia:** N passos de lógica por quadro desenhado, por acumulador de VBlanks
   (ZT); passo adaptativo em 2P, que volta ao original quando a CPU não dá conta (XM, `PassoInicio` e
   `PassoFim`). Exigir duas passadas estouradas seguidas antes de reduzir: uma só era carregamento.
   Antes, confira se a lógica anda por quadro ou por tempo.

9. **Cópias de bloco e laços de sprite:** `movem` em blocos de 8 longs e laço de peças com contadores em registradores
   (CI: −50% nas duas, RAM igual quadro a quadro; o teste compara com `OTIMO=0` pelo contador do laço, a 400%).
10. **Meça o código do próprio mod primeiro.** No QuackShot (QS) quase todo o custo do widescreen era um gancho da seção 1:
   as pontas do HUD remontadas em sprites a cada quadro (32 células lidas da VRAM e 16-32 sprites) custavam 17 linhas
   por volta. Com cache (assinatura das células; refaz só quando mudam) caiu para ~3. Medição por rotina do laço
   (`PERFIL=2`), por tipo de objeto (`PERFIL=3`) e por sub-rotina do jogador (`PERFIL=4`): `quackshot/patch/otimiza.asm`.

11. **Meta: 60 quadros/s na tela sem acelerar o jogo (regra geral, decidida em 19/12/2026).** Jogo com lógica a 60
   que perde voltas: otimize até não perder. Jogo cuja lógica roda a 30 Hz: depois das otimizações, ganha o **quadro
   intermediário interpolado** (Ranger X, RX, `patch/interpola.asm`, v0.3): a lógica fica a 30, e a V-int do meio,
   que no original só conta, mostra rolagem e sprites a meio caminho entre a volta anterior e a atual. Só sai quando
   a lógica acaba antes da V-int do meio: no RX, 100% a 400-500%, quase nunca a 100% (lá o caminho é otimizar a
   lógica). Passo a passo, armadilhas (streamer de plano, escrita fora do VBlank) e testes: `licoes.md`, "Jogo a 30 Hz:
   quadro intermediário".

12. **Custo do mod perto do VBlank: mude o trabalho de lugar antes de encurtá-lo** (Xeno Crisis, XC, v0.5). Volta que
   acaba perto da linha 224 perde o quadro por poucas linhas; o que o mod faz no fim da volta ou na V-int custa
   ~0,6 voltas/s por linha. Ordem que deu certo: (a) o trabalho do mod na H-int que pega a espera (tempo morto), com
   saída para quando a V-int vem antes; (b) depois da V-int, sair da espera sem ler o bit VB de novo; (c) V-int com
   caminho curto quando nada mudou e envios grandes em rodízio; (d) só então encurtar as rotinas (laço desenrolado,
   descarte do caso comum na primeira comparação). XC 2P: 51 → 57,9 voltas/s (o jogo, 59,7). Medição por A/B do mesmo
   estado com bits que desligam partes: `licoes.md`, "Custo do mod perto da linha 224".

13. **Volta que passa poucas linhas da V-int: não espere a seguinte** (Zombies Ate My Neighbors, ZAMN, seção 1). A espera
   que apaga a flag ao entrar transforma "5 linhas atrasada" em "um quadro perdido". Se a V-int já veio durante a volta
   (e a linha está no VBlank ou bem antes do fim da tela), siga na hora: continua uma volta por V-int. Proteja o envio
   da lista de sprites na V-int pelo PC interrompido. ZAMN fase 25 2P: pior segundo 34 → 53 só com isso; com o laço de
   peças de sprite reescrito, 56 e 49 de 49 fases a 60 cheio. `zombies-ate-my-neighbors/patch/otimiza.asm`; detalhes
   em `licoes.md`, "Volta que termina logo depois da V-int".
14. **Controle de 6 botões com overclock:** detecção do tipo de controle com espera de laço fixo falha a ≥200%
   (ZAMN: nenhum botão responde). Espere por linhas do contador V. Teste com `pad=6` em todo jogo novo.

Não rendeu: esconder sprites fora da vista para baixar o total por linha (XM, 0 linhas a menos).

## 6. Testes obrigatórios

| Teste | Modelo |
|---|---|
| `SEM_WIDE` (ou M = 0) igual ao original | US `teste_1p.py` |
| Miolo da vista larga igual à base na mesma câmera, e faixas com o mapa certo até a VRAM | IM `teste_wide.py` + `wide.py` |
| Todas as fases e chefes: X dos sprites, objeto nascendo na faixa, passo da câmera | XM `teste_wide.py` |
| Todas as salas andando ao acaso, nomes dos planos e pixels contra o mapa montado em Python, e defeitos de propósito | LS `teste_wide.py` + `wide_ref.py` |
| Detecção: boot, reset no meio da fase, Frameskip, 100/400/500%, dois núcleos, MAME | XM `teste_sonda.py` |
| Velocidade a 100/400/500%, com o original ao lado | XM `teste_velocidade.py`, IM `teste_velocidade.py` |
| RAM igual ao original **passo a passo** quando o mod muda o tempo dentro do quadro (gancho segura cada volta até a linha 0, RAM copiada, mesma entrada, defeito de propósito) | ZAMN `teste_base.py` |
| Controle de 6 botões a 100/200/400/500% nos dois núcleos | ZAMN `teste_6botoes_oc.py` |
| Glitch de overclock: mesma entrada por **passada da lógica**, comparar RAM, VRAM e tela | XM `caca_overclock.py` |
| Biblioteca `nucleo.inc`, depois de mexer nela | `ferramentas/testes/teste_nucleo.py`, e o XM tem de sair idêntico |
| `STOP`: nunca dorme para sempre; uma ROM com o defeito de propósito tem de falhar | XM `teste_dorme.py` |
| Entrada em cada fase sem parada longa, inclusive fora de ordem e em 2P | XM `teste_carga.py` |
| Jogada longa do boot ao final num processo só (gatilhos de saída e chefe pela RAM, o resto pelo jogo), nos dois núcleos e a 100/400/500% | CI `jornada.py` |
| MAME com controle de 3 botões: título, fase, pausa, morte, e o `STOP` acordado pela V-int no trace | CI `mame_fechamento.py` |
| Quadro intermediário (jogo a 30 Hz): rolagem e sprites do meio entre os vizinhos, 60 mudanças/s, planos contra o mapa nos quadros do meio, RAM do jogo igual à do build sem, custo a 100/200/400/500% | RX `teste_interpola.py` |
| Caos longo em cada modo (1P/2P, dois núcleos, 100/400%): rajadas de botões, mortes, saídas e **o jogo seguinte**, com canário da pilha e a RAM do mod conferida | XC `teste_caos.py` |

- **Atlas do original** (Alien Soldier `teste_faixas.py` + `wide.py`): o original anda pela fase no núcleo normal e grava
  cada célula do plano que a vista de 320 mostrou, por coordenada do mundo; o mod faz o mesmo caminho no Wide e as
  células das faixas são conferidas contra esse atlas ("sem" = o original nunca mostrou). Prova o streamer sem montar o
  mapa em Python e serve em jogo com fases de formato próprio. Guarde **todos** os valores vistos por célula (onde o jogo
  não redesenha, o original mostra sobra do anel), conte o erro só nas amostras em que o miolo bate (senão o jogo
  divergiu, não o streamer), e procure a constante do streamer (`#$158` etc.) em imediatos na ROM inteira: o Alien
  Soldier tinha mais dois streamers (um com outra variável de câmera, outro num objeto que varre o plano), que só a
  busca achou.
- **M = 0 com otimização de espera:** o `STOP` (e a sonda) mudam o quadro em que a carga feita no laço principal
  termina; compare o mod com a montagem só da detecção, volta a volta da lógica (entrada indexada pela volta, não pelo
  quadro), e a base sem nada com o original (Alien Soldier `teste_m0.py`).
- Varredura de sala que confere sprites: leia a lista de sprites da **VRAM** (a SAT), não a cópia da RAM, que pode estar
  no meio da remontagem quando o quadro termina (Beyond Oasis, `salas.sprites_vram`).
- O passeio ao acaso não garante chegar a um gatilho: defeito achado por ele vira uma conferência determinística
  (teleporte + andar até o ponto), como a `$0701` do `beyond-oasis/testes/teste_wide.py`.
- Espere estado do jogo, nunca número de quadro: com overclock tudo muda de quadro.
- A 100% a lógica diverge do original por tempo, não por defeito: compare igualdade de 300% para cima.
- O `mdtest` não mostra Frameskip, shader nem taxa do monitor. "Engasga" no aparelho com laço a 60 no teste:
  peça o savestate e confira a configuração do RetroArch antes de mexer na ROM.

## 7. Ordem sugerida num jogo novo

1. Procurar disassembly ou port público (o port do XM já listava os pontos de largura).
2. Achar o contador do laço, a espera do VBlank, a câmera, a lista de sprites e o streamer. Anotar no NOTAS.
3. Medir o original a 100/400/500% nos dois núcleos: é a base de toda comparação.
4. Corrigir a espera do VBlank (corrida e `STOP`) e testar sozinha, antes do widescreen.
5. Detecção e margem M; constantes pelo gerador; streamer e câmera; objetos; HUD; telas fixas.
6. Bateria da seção 6. Só então as novidades do mod, já desenhadas para os 400 px.
7. O que este jogo ensinou de novo volta para este guia.

## Nascimento de inimigos: medir, não só apagar (Alien Soldier v0.4)
Alargar o limite de **apagar** objetos não basta: o de **criar** costuma ficar na borda dos 320 px, e o inimigo surge do
nada dentro da faixa. Procurar câmera + `$140` na lista da fase e `move.w #X,$10(An)` com X em `$1C0-$1E8` ou `$58-$80`.
Conferir com teste: por quadro, todo slot que passa de 0 a um tipo de inimigo com X dentro da faixa é falha (modelo:
`projetos/alien-soldier/testes/teste_nasce.py`). E sprite que cai sobre a janela (cursor de HUD) precisa de -8 no Wide: a
janela começa em x = 32, os sprites em x = 40.
