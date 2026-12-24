# Zero Tolerance (Zero Tolerance Plus)

## ROM base

- Arquivo No-Intro: Zero Tolerance (USA, Europe) (Rev A) (em C:\Roms como .md; o .ips ao lado NÃO é aplicado)
- CRC32: 23F603F5   SHA-1: d6d9733a619ba6be0dd76591d8dec621e4fdc17e
- Tamanho: 2 MiB ($000000-$1FFFFF), sem SRAM declarada   Região: JUE
- Entry $000200, VBlank $000AA2, HBlank $000BAC, SSP $00FFF000
- Disassembly pública: (link ou "não há")

## Objetivo do mod

Ritmo fixo com overclock, controle moderno, widescreen de 400 px, co-op em tela dividida,
Steve Mode, troca de arma nos dois sentidos, PLUS e crédito na abertura. O save ainda não.

## RAM (68000, $FF0000–$FFFFFF)

O jogo endereça quase toda a RAM por **A6 = $FF8000** (`(-$7FFE,A6)` = `$FF0002`). O Ghidra não
resolve esses acessos: para achar quem usa um endereço, procure o deslocamento na disassembly
linear (`unidasm -arch m68000` da ROM inteira, grep por `-$56ea,A6`) ou use `mdtrace --watch`.

| Endereço | Tamanho | O que é | Como achei |
|---|---|---|---|
| $FF0000 | w | Contador de VBlank (+1 por VBlank, $AA2). As esperas do laço comparam com ele ($14B6, $151C, $15E8, $1A34) | disassembly do VBlank; trace do laço |
| $FF0002 | w | Pedido de DMA do framebuffer: o laço grava 2 ao fechar um quadro ($146A, também $141C e $57200/$57466 fora do jogo); cada VBlank manda uma metade e desce 1. Por isso o quadro mínimo é 2 VBlanks (teto 30 fps) | `mdtrace --watch FF0002:2:w` |
| $FF0EB6 | w | Contador de quadros de lógica (+1 por volta do laço, em $23C2). No jogo, sobe igual aos quadros desenhados | `mdtest`: RAM a 60 quadros de distância; watch: escrito em $23C2 a cada 5 VBlanks a 100% |
| $FFBE5C | w | Palavra de script de animação, +2 por quadro de lógica no 1º andar (escrita em $23F8). Serve de marcador de "3D rodando" | mesma varredura |
| $FF2916 | w | VBlanks desde que foi zerado ($143E, $167C, $19D0); $168C compara com 180 (3 s reais) quando `$FF2912` ≠ 0; $1C244 soma 30. Tempo real, não muda com trava de fps | disassembly do VBlank + grep `-$56ea,A6` |
| $FF08CC | w | Contagem regressiva por VBlank de uma fila de comandos em `$FF088C` (pares duração/comando, executados por $D796 via $1E2BC/$1E2E2). Tempo real | grep `-$7734,A6` |
| $FF2718 | w | Contagem regressiva por VBlank (gravada com 15 ou 20 em dezenas de pontos, $A78E, $12158...). Nenhum leitor achado fora do VBlank | grep `-$58e8,A6` |
| $FF1072 | w | Valor de rolagem/efeito decrementado no VBlank (3 por VBlank ou $110) e escrito na VSRAM. Tempo real | disassembly do VBlank |
| $FF0DE5 | b | Vida do jogador (100 = cheia) | `mdtest`: byte que só desce enquanto apanha |
| $FF0DEC / $FF0DEE | w / w | **Posição mestra do jogador** X / Y em 1/256 de célula (Y desce ao andar para cima). `$FF0DE8`/`$FF0DEA` = outro ponto (à frente). Escrever aqui teletransporta (testado no MAME) | busca do valor célula*256+fração na RAM |
| $FF0E06 / $FF0E0A | w / w | Jogador: célula X / fração X (0-255), derivadas da mestra a cada quadro (escrever aqui não adianta) | `mdtest` andando e parado |
| $FF0E08 / $FF0E0C | w / w | Jogador: célula Y / fração Y (andar para cima: célula desce, fração sobe; `$FF0E10` = 255 - fração) | idem |
| $FF0E14, $FF0E18 | w | $8000 + célula*32 + ... (índice do jogador no mapa, muda de 32 por célula Y) | idem |
| $FF24E8 / $FF24EA | w / l | Lista de objetos (inimigos, tiros deles, efeitos): quantidade e ponteiro do primeiro. Objeto: +$00 próximo, +$12 tratador, +$1F espera em passos antes de chamar o tratador, +$20/+$22 X/Y (mesma escala do jogador), +$32. Os tiros do jogador **não** estão na lista | trace do MAME com a RAM copiada do mdtest (ver diário) |
| $FF119C | | Objeto do próprio jogador (recebe a posição a cada quadro em $131F4) | disassembly de $131E8 |
| $FF0014 | w | Opções que sobrevivem ao zerador $BD2: bit 0 música, 1 e 3 lidos pelo som ($C61A4/$C61C6/$C6284), 2 efeitos; o boot frio grava $000F em $6CC (só quando `$FF0004` = 0). **Mod: bit 8 = controle moderno, bit 9 = Steve Mode** (o boot do mod grava $030F; o sound test troca por $000F e devolve) | disassembly do menu de opções e dos leitores |
| $FF0016 | w | Players: 0 = um, 1 = "Two (via Cable)" (só o menu de opções grava) | menu de opções |
| $FF802E | b | Controle (já invertido, 1 = apertado): bits 0-7 = cima, baixo, esq, dir, B, C, A, START | disassembly de $804 (lê $A10003 nas fases TH do 6 botões) |
| $FF802F | b | Controle de 6 botões: bits 0-3 = Z, Y, X, MODE; bit 4 = 1 se o controle é de 6 botões (0 no de 3). O jogo original não usa | idem; único "leitor" em $1DE18 é dado, não código |
| $FF8032 / $FF8033 | b / b | $FF802E / $FF802F do quadro anterior (copiado em $81C) | idem |
| $FF06DC | w | (-$7924, A6; antes anotado errado como $FF86DC) Demo da abertura: 0 = jogo normal; ≠ 0 gravando/tocando (o $D36 troca o controle pelo gravado) | disassembly de $D36 |
| $FF0E04 | w | Ângulo do jogador, 0-$1FF; `$FF0E00/$FF0E02` = seno/cosseno da tabela $8124 | $DC7A |
| $FF0E1A | w | Altura do jogador: > 0 no ar (pulo), < 0 agachado (aí $DC16 divide os alvos de andar e strafe por 2: agachado anda a 1/2); `$FF0E20` = velocidade do pulo (9 ao pular, -2 por quadro) | $DB58, $DBF4 |
| $FF0E1C / $FF0E24 | w / w | Alvo da altura (-$10 = agachado, -$1C forçado por $FF0DE2) / quadros até levantar (30, -1 por quadro; no 0 zera o alvo) | $DB80, $DBE2 |
| $FF0E7E / $FF0E80 | w / w | Giro atual / alvo (esq -$10, dir +$10; aproxima 1/8 por quadro, ao soltar 1/2) | $DB96, $DC3C |
| $FF0E82 / $FF0E84 | w / w | Andar atual / alvo (+$28 cima, -$14 baixo; personagem `$FF1030` = 3: +$2D/-$23; 1/16 por quadro) | $DBB2, $DCA0 |
| $FF0E86 / $FF0E88 | w / w | Strafe atual / alvo (±$28, só com A seguro no original). O motor soma andar e strafe ($DD7E): diagonal sai 1,4x | $DB14, $DCD8 |
| $FF1030 | w | Personagem (3 = o mais rápido para frente/trás) | $DBB8 |
| $FF2704 | w | Menu de opções: item do cursor (0 Password, 1 Players, 2 Music, 3 Voice, 4 Sound Test, 5 Exit; no mod 1 = Controls e, com o Steve Mode, 2 Steve Mode ... 6 Exit). Fora do menu o som usa o mesmo endereço ($E082) | $10B120 |
| $FF0873 | b | Cursor do título: 1 = START, 2 = OPTIONS | diff de RAM no título |
| $FFFF00 / $FFFF02 | w / w | Mod: `INI_DEVIDO` (próximo passo da lista, em 1/4 de VBlank) / `INI_PASSOS` (contador para testes). Na faixa $FFFE00-$FFFF0F só o boot escreve (zeradores em $25C e $BEA, quadros 1 e 12); nada lê nem escreve do título ao 1º andar | `mdtrace --watch FFFF00:16:rw --watch FFFE00:256:w`, 3800 quadros |
| $FF3926-$FF6125 | 10 KB | **Framebuffer do 3D**: 320 tiles (32 colunas de tile × 10), 256×80 px. DMA em duas metades de $A00 palavras: $FF3926 → VRAM $0020 e $FF4D26 → VRAM $1420 (VBlank $AEE/$B74) | disassembly do VBlank |
| $FF8E74 | w | Raio atual do laço de raios ($BB00/$BB28), 0..$80 | disassembly de $BAD0 |
| $FF8E68 | w | Coluna inicial do trecho de parede que está sendo desenhado (limite $80; a partir de $40 espera `$FF0002` = 0, a 2ª metade do DMA) | $CCC8, $D5E0 |
| $FF6126 | 256 | z-buffer: uma palavra por coluna (128), altura da parede; 0 = coluna não desenhada ($7F92 preenche essas). $FF6196/$FF61A6 = colunas do centro (mira, efeitos) | decomp de $7F92 e $B9D2 (zera); `lea (-$1EDA,A6)` com A6 = $FF8000 |
| $FFF000-$FFFFFF | 4 KiB | Acima da pilha (SSP $FFF000): ficou zero do boot ao jogo em 7200 quadros. **Candidato** a RAM do mod; falta o procedimento de `docs/licoes.md` (zeradores, `faixa`, sentinelas) | `mdtest`: 120 cópias da RAM |

## ROM: rotinas e dados

| Endereço | O que é | Observação |
|---|---|---|
| $000AA2 | VBlank: +1 em $FF0000 e $FF2916, -1 em $FF08CC e $FF2718, DMA de metade do framebuffer se $FF0002 ≠ 0 (tela desligada durante o DMA), conversa com o Z80 ($C5BB6/$C5BF4) | |
| $00102C | `LacoPrincipal` (Ghidra): inicializa o andar e roda o laço do jogo | |
| $001618-$0016xx | Início da volta: $79A (envia lista ao VDP), `LeControles` $D36, `PassoQuadroLogico` $23C2, pausa (START), $DAB8, lógica, desenho... | trace do mdtrace |
| $00146A | `move.w #2,(-$7FFE,A6)`: fecha o quadro e pede o DMA. **Ponto do trava-fps** (6 bytes, cabe um `jsr`) | |
| $0015E8 | Espera 1 VBlank depois do pedido (metade 1 do DMA). $14B6 e $151C são esperas iguais num caminho alternativo (rolagem horizontal) | |
| $001A34 | `EsperaVBlank` genérica | |
| $0023C2 | `PassoQuadroLogico`: +1 em $FF0EB6 e roda os scripts de animação (tabela em A6+$3CD6, destino A6-$1C3A) | uma vez por quadro de lógica |
| $0131E8 | **Passo dos objetos**: atualiza o objeto do jogador e percorre a lista `$FF24EA` chamando o tratador de cada um (`jsr (A1)` em $13286). Uma vez por quadro de lógica, chamada de $16B0. Ponto do gancho "inimigos a ritmo fixo" (INI_PASSO = 18, 13,3 passos/s desde 12/12/2026; era 14 = 17,1): $13224 (6 bytes, `move.w (-$5B18,A6),D7` + `bne`) | máscara de pulos no mdtest + trace |
| $0182FC | Tratador do inimigo do 1º andar (move em $14624/$14628: `add.w D0,($20,A0)`) | |
| $015AC4 | Tratador de objeto curto que nasce perto do inimigo (tiro ou efeito dele) | |
| $000804 | Lê o controle (3 e 6 botões) para $FF802E/$FF802F, guardando o anterior em $FF8032 | chamada por $D36 e pelos menus |
| $000BD2 | Zerador de RAM: $FF0018 até a pilha e $FFF000-$FFFFFF. Roda no boot e em todo `jmp $976` (reinício depois do fim de jogo: $E14, $E70, $1AC0, vetor de exceção $A98). Só $FF0000-$FF0017 sobrevive | por isso a opção do mod mora em $FF0014 |
| $00DAB8 | **Controle do jogador.** C apertado: troca arma ($1125E). Sem A: esq/dir = alvo de giro, cima/baixo = alvo de andar. Com A seguro: esq/dir = strafe; A+cima (um dos dois apertado agora, sem esq/dir) = pulo; A+baixo = agacha (30 quadros depois de soltar levanta). Depois ($DBE2) suaviza os alvos e move. B atira em $11C32 (apertado) e $124BA/$128B4 (seguro); START pausa em $1648 | disassembly |
| $00DAFA | Gancho do passo 1 (`btst #6` A + `beq $DB8E`, 10 bytes): clássico refaz e segue; moderno grava os alvos e pula para $DBE2 | |
| $012BDA | Arremesso: cima +2, baixo -2, direita -1 na distância/direção (lê o direcional cru) | |
| $10B11A | Menu de opções (laço em $10B120; textos em $10B710; desenho $10B3D2/$10B4EE; ação por item $10B5B2; cursor $10B4C8). Texto por $C6AA4 (D0 = posição na plane, A0 = string ASCII) | strings achadas na ROM |
| $00B9D2 | **Desenho do 3D (raycaster)**: prepara, laço de raios em $BAD0-$BB4C (65 raios, um a cada 2 colunas; ou 129 em $BB28), chama $BC90 por raio; depois $7F92 (colunas vazias), $9D72 e `jmp $1329A` (objetos). Perfil: raios = 98% do desenho | perfilador com HV counter (passo 2) |
| $009124 | Tabela de 129 ângulos (palavras, -64..64 de 512 = 90° de campo), espaçada por tangente; somada ao ângulo do jogador | |
| $00BC90 | Um raio: anda pelas células do mapa (32×32) e desenha os trechos de parede ($9226, $CCxx/$D5xx) | |
| $007F92 | Preenche as colunas que nenhum trecho desenhou (z-buffer $FF6126 = 0) | |
| $00B9A6 | Desenho do 3D (pulado, o jogo sobe para 90 quadros de lógica e os inimigos quase param: só agem quando vistos?) | máscara de pulos |
| $000D36 | `LeControles` (porta $A10003, 3 e 6 botões) | uma vez por quadro de lógica |
| $0C5BB6 | Trava/libera o Z80 para trocar comando de som ($A01B20) | a música roda no Z80 |

## Texto

- Tabela de caracteres: `texto.tbl`
- Onde ficam os textos / ponteiros:

## Gráficos

- Formato (cru 4bpp / Nemesis / Kosinski / próprio):
- Paletas:

## Espaço livre na ROM

## Ritmo do jogo (passo 0, 11/12/2026)

- Um quadro de lógica por quadro desenhado: o laço faz lógica + desenho no framebuffer, pede
  o DMA ($146A) e espera. O DMA leva 2 VBlanks, então o jogo nunca passa de 30 fps; abaixo
  disso ele demora o que a CPU deixar (5-8 VBlanks a 100%).
- **Tudo anda por quadro de lógica, sem delta de tempo:** andando para cima, a sequência de
  posições por quadro de lógica é a mesma a 100% e a 400% (acelera 3, 6, 9... até ~38 por
  quadro). Velocidade real = passo × fps. Nenhuma leitura de "VBlanks desde o último quadro"
  foi achada no laço.
- O que é tempo real (VBlank) e não muda com trava: $FF2916 (3 s), fila $FF08CC, $FF2718,
  $FF1072, a música (Z80).
- **Armadilha de medição:** o Genesis Plus GX só aplica o overclock uns 80-150 quadros depois do
  boot ou do `load_state` (a 400% os primeiros 80 quadros saíram iguais aos de 100%). Medir só
  depois de aquecer. `testes/medir_fps.py` já faz isso.
- Tela de seleção depois de morrer: sem 3D, ~250-460 quadros sem pedido de DMA (descontada).

## Tela (passo 2, 11/12/2026)

- VDP em jogo: reg 1 = $64/$74 (DMA ligado só no VBlank do framebuffer), reg 12 = $81 (H40), plano A $E000, plano B $C000, janela $E000, SAT $B800, HScroll $BC00, planos 64×32. Lido do savestate (regs logo depois da VSRAM).
- A vista 3D é 256×80 no meio do painel; o painel é HUD fixo. O laço principal também escreve VSRAM e uma coluna de tiles do plano de fundo a cada giro ($1470-$15E6: o fundo rola com o ângulo).
- VRAM sem uso em jogo (zero em 12 amostras): $9C00-$9FFF, $AC60-$AE5F, $B380-$B7FF, $B880-$BBFF, $BC20-$BFFF, $CDE0-$DFFF, $F000-$FDFF.
- No núcleo Wide sem mudança nenhuma: lateral esquerda preta, direita mostra o fundo de estrelas.
- Custo do desenho e veredito do widescreen: o roteiro interno (não publicado), "Passo 2". Perfilador e simulações ficaram fora do projeto (descartáveis): gancho em $16CE lendo o HV counter ($C00008) + contador de VBlank antes/depois de `jsr $B9A6`, e marcas em $BB4E e nos `jmp $1329A`.

### Vista larga: o que o mod mudou (passo 2, `patch/wide.asm`)

- **Parâmetros da vista** em $FFFF10-$FFFF24: centro (VIS_C), colunas (VIS_N), última (VIS_ULT), coluna em que o desenho espera o DMA (VIS_DMAC), primeira coluna no framebuffer (VIS_COL0), z-buffer (VIS_Z), tabela de ângulos (VIS_TAB), seno/cosseno escalados por 64/VIS_C (VIS_S00/S02). `ModoOriginal` (128 colunas, z-buffer e tabela do jogo) vale do boot (gancho no fim do zerador $BEA) até o 1º quadro de jogo; `ModoLargo` (200 colunas) liga em $16CE antes do `jsr $B9A6`. A abertura ($5711E) usa o mesmo desenhista com as contas originais. Para o co-op: duas vistas = trocar esses parâmetros entre as duas chamadas do desenho.
- **Framebuffer**: colunas 0-127 no original ($FF3926), 128-199 em $FFC700 (5760 bytes); z-buffer largo em $FFDD80 (400 bytes). Endereço de coluna em `EnderecoCol`; passos de coluna de tile cruzam de um bloco para o outro (`PassoCol`, `PassoSpr`).
- **Raios**: tabela de 200 ângulos (`TabAng200`, `patch/gerar_wide.py`, mesma fórmula da $9124: trunc(atan((i-c)/64)·256/π)), ~115° de campo. Câmera ($C9D6/$CA2A) com seno/cosseno escalados, projeção das paredes x/(z>>6)·VIS_C/64 + VIS_C ($CA86/$CAB4/$CB1A/$CBDE), recorte direito VIS_ULT ($CB32/$CC7A), limites e endereço dos trechos ($CCDC/$D5F4, $CD26/$D622), colunas vazias ($7F92), z-buffer ($B9F6).
- **Objetos**: projeção coluna = x/z + VIS_C em $132FC e $11392 (inimigos, tiros), $16840 e $12EF2 (mira); desenhistas de sprite $EDA0 e $EFCA: corte $80/$7F → VIS_N/VIS_ULT ($EDAC, $EEBC, $F00A; ganchos `hookjmp` que cobrem também o desvio condicional), z-buffer ($EDFC, $EE96, $EFF0), endereço ($EE5E), passos ($EF32, $EFB0, $F080, $F0F4, e $D05E nas paredes). Colunas do centro: $1266A, $167C4, $10A08/$10A10, $131A2. $12062 também projeta, mas usa só |x/z| para distância: não mexi.
- **VRAM**: tiles das colunas 128-199 em $D000 (12 colunas de tile) e $F000 (6), áreas sem uso. DMA no VBlank em 4 pedaços ($AEE, $B74): 8000 bytes na parte 1, o resto (2240 + 3840 + 1920) na parte 2; WIDE_DMA ($FFFF26) liga no 1º quadro largo, DMA_LARGO ($FFFF28) guarda o valor da parte 1 para a parte 2 do mesmo quadro (sem isso a parte 2 de um quadro apagava o sinal antes da parte 1 do seguinte e as colunas 64-99 sumiam).
- **Mapa da vista** no plano B, 50×10 (colunas 59-63 e 0-44, linhas 5-14): `MapaVista` só regrava quando duas sentinelas ($C280 = $8033, $C74E) saíram do lugar, ou seja, quando o jogo redesenhou o painel. Antes disso copia as **caixas laterais** do painel (colunas 0-3 e 36-39, linhas 5-14, que a vista cobre) para as margens largas de baixo (linhas 16-25, colunas 60-63 e 40-43).
- **Contador de inimigos** da caixa esquerda: só `$1E00E` escreve (VRAM $C482, tiles $E58E + dígito, chamado por $57E0C quando o número muda). Gancho em $1E028 escreve na caixa nova e guarda os tiles em $FFFF2A/$FFFF2C para a cópia das caixas regravar. O "99" da caixa direita é a **vida**: `$D98E` (chamada no dano $D8EE, nos itens $11BC6/$11BD4 e em $2ABC) faz (vida×100−1)/100, escolhe a cor pela faixa (>80, >60, >40, >20) e desenha os dois dígitos (fonte em $16E618, 32 bytes por dígito) no tile da célula $C4CA do plano B e no seguinte. Na vista larga essa célula é da vista: `VidaTile` (gancho em $D998) entrega o tile $395 direto. Gravar a vida na RAM não redesenha a caixa.
- **Jogador em ritmo fixo**: um passo = `$DAB8` (controle e movimento) + `$EC1C` (balanço da câmera, tirado do laço em $16C2). `PassoJogador` (gancho em $1680) dá 28 passos/s por acumulador de VBlanks (até 3 por quadro); quadro com mais de 4 VBlanks dá 1 passo sem recuperar (a 100% fica como o original). Passos extras veem PAD_ANT = PAD (sem botão novo); botões apertados em quadro sem passo ficam em $FFFF32 e valem no passo seguinte. Demo da abertura e $FFFF38 <> 0 (testes): 1 passo por quadro. Contador de passos em $FFFF34.
- Medido no núcleo Wide: a vista larga custa 8-10 VBlanks por quadro a 100% (era 5-6) e 3 a 400%.

## Co-op (passo 3, 11/12/2026, `patch/coop.asm`)

Achados do jogo que o co-op usa (o código e as variáveis novas estão comentados no `coop.asm`):

- **Título**: cursor em -$778E (A6) = $FF0872 (0 escondido, 1 START, 2 2 PLAYERS, 3 OPTIONS); escolha em $1C9E0, cima/baixo em $1D3D0, sprites do menu em $1D304. Modo por cabo: $FF0016 (nunca sai de 0 no mod).
- **Controle 2**: a mesma leitura de $804 na porta $A10005; o código do cabo deixa $A1000B em modo serial, então o mod regrava o controle da porta a cada leitura. Porta vazia lê "tudo apertado".
- **Estado do jogador** trocado por quadro (`TabTroca`): $FF0DDE-$FF0EB5 (posição, ângulo, vida $FF0DE5, morte -$721E, células), $FF1030-$FF10A1 (personagem em $FF1030 = -$6FD0, inventário, armas, munição), $FF116E (6 bytes: altura e passo de escada/elevador) e o objeto do jogador $FF119C ($44 bytes). $FF0EB8-$FF102F é do mundo: portas e gatilhos ($FF0EC6), mensagem do cabo ($FF0FFA), ponteiro do mapa $FF1024 e andar $FF1028.
- **Objetos**: pool em $FF11E8 (64 × $4C, alocador $13466); passo dos objetos $1322C; o início dele ($131E8-$13222) copia a posição do jogador para o objeto $FF119C. Os tratadores leem a posição do jogador direto ($FF0DEC, 139 leituras).
- **Avatar do parceiro**: o do modo cabo (tipo $0D, criado por $1C826, desenhado por $16B74, estado montado em $1C43C), chamado direto sem cabo. Nascimento ±$40 do início do andar ($1304).
- **Seleção de personagem** $C6362: laço que bloqueia o jogo. A1 = $13298, controle em $FF002E/$FF0032, cursor = personagem em -$6FD0. Só confirma se a personagem está em $FF28EC (5 bytes, 1 = disponível). Ao abrir grava $E082 em $FF2704 (os testes usam isso). Chamada por $E0A (começo do jogo) e $1802 (morte).
- **Começo do jogo**: $E00 clr -$6FD0 → jsr $C6362 → bsr $102C → bra $976.
- **Inventário**: cada início de andar monta o inventário a partir da tabela da equipe (-$570F/-$570A, $13A2-$13D0); $E78 guarda e $EB6 recarrega.
- **Morte** ($1742-$19D4): vida (-$721C) ≤ 1 conta -$721E até 30 → $1788: $C62E8, apaga a personagem em $FF28EC, OU das 5 (0 → game over em $19D8, que volta ao título). Senão $E78, seleção, recarga ($C6156 e outras), célula de início (classe $77; x = (i&31)<<8+$80), $EB6, desenho; termina em $19D0 clr.w (-$56EA) / $19D4 bra $1442. **Não recarrega o mapa**: inimigos mortos ficam mortos.
- **Ficha da personagem**: tabela $2CC8[personagem] → imagem; cabeçalho com nº de tiles, deslocamento dos tiles ($188), largura 16, altura 12, mapa (flags 0) e os tiles crus. Desenhada por $1F72 com d0 = $80A0 (tile $405), d1 = $C830 (plano B linha 16, coluna 24), d2 = $30, d3 = $E000. O corte do co-op (colunas 0-11 da imagem) tem ~127-133 tiles diferentes.
- **Mapa do painel** $E816: câmera em -$7218/-$7216 (presa entre $500 e $1B00), redesenha as células só quando o jogador muda de célula ($E8A6 → $E930). Com o detector (-$6F9E ≥ 0) vai por $EA34/$EA92, redesenha a cada quadro e põe sprites de inimigo (classes $29-$2B e $65-$6B; y = $10A+8·linha, x = $EA+8·coluna, tile d5+5). Ponto do jogador: $E966, y = $12E + (y − célula da câmera)/32, x = $10E + ..., tile da tabela $E956 (animado por -$714A, $E34F...). O tile $34F na paleta 2 sai azul (ponto do parceiro).
- **Escadas e elevadores**: despacho por célula $B4E4 (classes ≥ $12, tabela $B51A), chamado de **dentro do desenho** $B9A6 (em $BAE6), não do movimento. Elevador: $E6EC/$E74C põem -$6E90 = ±1, a subida/descida anima em $B768/$B7AA por -$6E92 ±$40 ($FF116E). $B7EC sobe um andar e $B862 desce, os dois seguem em $B8FC. Os mapas de todos os andares ficam na RAM em $FF7CD6 + andar·$400.
- **Fim da parte**: célula de saída (classe $81, tratador $E634) grava -$58DE = 1 → $1A40 → fade $1CBC → parte seguinte ($102C, $976). Parte atual em -$58E4. Tabela de tratadores por classe em $E420 (despacho $E3C4/$E3F8).
- **Andar 1 da parte 1**: elevador na célula (15,4), classe $56; início em (15,29).
- **Framebuffer** (do passo 2): FB_A $FF3926 (colunas 0-127), FB_B $FFC700 (128-199); uma coluna de tile = 4 colunas × 80 linhas = 320 bytes, um byte = um pixel dobrado. Paleta 0: cor 15 preta, 12 clara.
- **Céu**: $1470-$15E6 escreve a coluna do panorama pelo ângulo; precisa de a4 = $C00000 ao entrar em $15E8.
- **Número de um espaço do inventário** (munição, %): oito rotinas fazem d0 = espaço × $200 + $9600 ($10B0C, $10BE2, $10CD0, $10DCA, $10EB6, $10FA2, $124E8, $128CE: `lsl #8 / lsl #1 / addi #$9600`); `EndEspaco` desvia para os tiles do jogador 2 quando ele está ativo. Registros do inventário em $FF1036 + 4 × espaço (byte 1 = tipo, byte 2 = quantidade); a ordem do carrossel em $FF104A (5 bytes). Arma alvo $FF1051 sai da tabela $11C1C pelo tipo (pistola 8, shotgun 12); a pistola tem 6 tiros e some ao zerar, como no original.
- **Vida do jogador 2** na caixa 99 da metade 2: tiles $5D8/$5D9 (VRAM $BB00, depois da SAT de 80 sprites), escolhidos pela `VidaTile` quando o 2 está ativo; `VidaCheca` (no `BlocoFim`) redesenha quando a vida muda, com a última desenhada em `VID_ULT` ($FFFF7C, 2 w); o `PainelCoop` aponta as células (3,21)/(3,22) para esses tiles.
- **VRAM usada pelo co-op**: espaços 1-3 do inventário do 2 em $F780 (tiles $7BC+), arma na mão do 2 em $B380 (tiles $59C+), ficha do 2 em tiles livres (`PoolFicha`: $7EC, $5B1, $5E1, $563, $670, $6F8, $7F7 e os da ficha do 1 fora do corte).
- **Avisos do painel**: fila em -$7732 ($FF08CE, 16 ponteiros) e contador em -$76F2 ($FF090E); $1E0C2 põe na fila. O processador ($1E0FA, chamado em $1464) escreve 4 linhas de 9 caracteres no plano B ($CA04 = linha 20, coluna 2; fonte em $1E04C, a partir de $1E204), toca o som da lista que vem depois do texto ($1E288 → $D796) e, depois de -$76F0 quadros, apaga com o tile $E573 ($1E148). Textos em $1E5C2-$1E7EA. HEALTH CONDITION LOW sai de $D952 quando a vida (-$721C) é ≤ $32.
- **Paleta 0 muda no meio da tela** (degradês do céu e do chão): sprite que tem de ficar preto usa a paleta 3. Sprite de 1×4 usa 4 tiles seguidos na VRAM.
- **RAM do mod**: $FFF000-$FFF193 (P2_BUF), $FFF400 (DONO_TAB), $FFF500-$FFF628 (painel), $FFF900-$FFFB18 (banco de tiles e ficha), $FFFF40-$FFFF79. Pilha fica abaixo de $FFF000 (SSP). Referências estáticas a $FFF000+: só o zerador do boot ($BEA) e o reset ($FFFFF8). Sentinelas ($A5) nas faixas livres $FFF1A0-$FFF3EF, $FFF640-$FFF8EF, $FFFB20-$FFFEEF e $FFFF80-$FFFFEF intactas depois de 60 s de co-op com duas mortes.

## Steve Mode (item novo, 11/12/2026, `patch/steve.asm`)

- **Dano** `$D800` (entrada: D0 = distância; volta cedo se morrendo, -$721E ≠ 0, ou fora do
  alcance, D1 ≥ $400). D1 = 16 − dist/64, personagem 3 leva 3/4 e a 4 leva 1/2. Colete =
  `-$6F9C` (A6) = $FF1064: espaço do inventário do colete, -1 = sem. Com colete o dano vai todo
  para ele (`$10EAC`: munição do espaço − $100 por acerto) e a vida não cai. Sem colete:
  `$D85E` guarda a vida em -$721A ($FF0DE6, os avisos HEALTH comparam antes/depois em `$D940`)
  e `$D864` subtrai. `$D7DC` é um segundo caminho que protege com o item de `-$6F9A` em vez do
  colete (força -$6F9C = -1 e chama `$D800`). Todo dano passa por `$D800` (5 chamadores e um
  ponteiro em objeto). Achado lendo a disassembly linear a partir dos escritores de -$721C.
- **Ganchos**: `$D834` (`SteveAcerto`, acerto dentro do alcance, com ou sem colete: zera a
  contagem), `$D85E` (`SteveDano`, 10 bytes: subtrai D1 duas vezes; D1 fica intacto para o
  recuo), `$10B2A` (`StevePistola`, 8 bytes, dentro do gasto de munição `$10B00`).
- **Munição**: `$10B00` gasta um tiro do espaço `-$6FB6` (A6) = $FF104A (a arma na mão):
  registro em $FF1036 + 4 × espaço, palavra 0 = tipo, palavra 2 = munição × $100; o número
  mostrado é ((n − 1) >> 8) + 1, então $6300 = 99. Com ≤ $100 o espaço some (`$10B8C`). Tipo 8 =
  pistola (tabela $11C1C → arma 8, tratador `$12EAC`, que chama `$10B00`). Tabela de tratadores
  das armas em `$12A98` (15 entradas).
- **Por quadro**: `SteveQuadro`, uma vez por jogador com o estado dele na RAM do jogo (chamado
  pelo `BlocoFim` do co-op; sem co-op, gancho em `$16D4`). Tempo = diferença de VB_CONT desde o
  último quadro daquele jogador; quadro com mais de 20 VBlanks (pausa, seleção, troca de andar)
  não conta. Pistola fora de $6300: grava $6400 e chama `$10B00` com -$6FB6 trocado, o que
  desenha o 99 no espaço dela (no co-op, o `EndEspaco` manda para os tiles do 2).
- **Menu de opções** (7 linhas): cursor $FF2704 = 0 Password, 1 Controls, 2 Steve Mode, 3 Music,
  4 Voice, 5 Sound Test, 6 Exit. Linhas do plano a cada $100 a partir de $C314 (linha 6, coluna
  10); o original desenhava o Exit (item 5) uma linha abaixo (`$10B4C8` somava 1) e deixava a
  linha 16 vazia. Ação por item em `MenuDespacho` (no lugar de `$10B5B2`). Opção no bit 1 do byte
  $FF0014 (palavra: bit 9); o boot frio grava $030F.
- **RAM**: $FFFF80 `STV_VB` (2 w), $FFFF84 `STV_T` (2 w, VBlanks sem acerto, satura em 300),
  $FFFF88 `STV_ACC` (2 w, resto da regeneração em VBlanks × 100), $FFFF8C `STV_REGEN` (pontos
  regenerados, para testes). Na faixa que o passo 3 conferiu livre com sentinelas.

## Dois defeitos visuais da v0.8 (corrigidos na v0.9, 24/12/2026)

**Seta das opções 16 px abaixo do item** (os 7 itens; no original os 6 estão certos).
- Rotina do cursor `$10B4C8` (D3 = item): `cmpi.w #5,D3` / `bne $10B4D2` / `$10B4D0 addq.w #1,D3` /
  `lsl #4` / `addi #$B4` → y do sprite (tile $4AE, x 56). O `addq` só valia para o Exit do original.
- Causa: o `remendo $10B4C8, 8` do `steve.asm` trocava por `nop` a comparação e o desvio, mas deixava o
  `addq` de `$10B4D0`, que passou a rodar sempre. A ação segue `$FF2704` e batia com o **texto**; só a seta errava.
- Correção: `remendo $10B4C8, 10` com 5 `nop`. A seta fica em y = 52 + 16 × item (Exit em
  148, como no original). O `teste_steve.py menu` não pegou porque só lê `$FF2704`; a cena `seta` compara o sprite com o texto.
- Medir: SAT em VRAM $B800, sprite de tile $4AE; y − 4 = linha do texto (48 + 16 × item).

**"DECEASED" na personagem em uso pelo parceiro** (início do co-op e nas mortes de cada um).
- `$C6A16` carimba o mapa de tiles `$CA0B2` (40×28, tiles $3A3-$4AF, base $43A2) no plano A ($C000 ou
  $D000, conforme `$FF2704` = $E082 ou não). Chamada em `$C63D8` (abrir), `$C685E` (cima) e `$C68B8`
  (baixo), sempre que `$FF28EC`[personagem] ≠ 1. `$C64EE` usa a mesma lista para recusar a confirmação.
- Causa: `SelecaoInicio` e `MorteFim` (`coop.asm`) zeram `$FF28EC` também para "em uso", o mesmo valor
  de morta. É só visual: a do parceiro não pode ser escolhida, e a lista fica certa.
- Dá para separar sem RAM nova: a do parceiro é `P2_BUF+R2_P2` (nas mortes já está certa; na seleção
  inicial do 2, `SelecaoInicio` grava ali a do 1 antes do `jsr $C6362`). Não usar valor 2 na lista: `MorteLista` testa ≠ 0.
- Correção: `CarimboSel`, gancho em `$C6A16` (6 bytes) que, com COOP e personagem = a do parceiro, escreve
  "IN USE" por `$C6AA4` na linha 25 ($CCA0/$DCA0), livre abaixo da descrição; senão segue o carimbo original.
  Mortas continuam com DECEASED no 1P e no co-op. Teste: `teste_coop.py em_uso`.

## Savestate de uma versão na outra (24/12/2026)

Savestate da v0.8 carrega na v0.9 e joga igual, mas **trava no fim de jogo**: guarda endereços do código do mod,
que mudam de lugar a cada montagem. Endereços trocados nos savestates dele (v0.8 → v0.9):
- `$FFEFFC` (topo da pilha): retorno do `jsr $102C` no fim de `SelecaoInicio`, $201AD2 → $201B20. É o que travava.
- `$FFEFB8`: retorno de um `bsr`, $2025A0 → $2025EE (só num deles). `$FF087C`/`$FF0880`: `PlusFlash1`/`2`, + $4E.
- No arquivo: RZIP (byte 6: 1 = zlib, 2 = zstd) → RASTATE → bloco `MEM ` → RAM do 68000 no deslocamento 16, com
  os bytes trocados dentro de cada palavra. Conferir até o fim de jogo, o título e o co-op, não só alguns segundos.

## Regeneração do jogador 2 a 500%: era o teste (24/12/2026)

- `teste_steve.py coop` acusava o 2 regenerando em 143 VBlanks. `vida_de` olhava só o bit 0 do `ATIVO`; com o bit 1
  ligado (trocando) as vidas podem já estar trocadas, e a do 1, subindo, passava pela do 2 (`ATIVO` = 3, `STV_T` do 2 em
  144 de 300). A 500% 8 a 17 de cada 699 VBlanks caem no meio da troca; a 100% e 400%, nenhum nas medidas.
- Leitura certa: o 2 começa em 299-302 VBlanks, em 4 momentos diferentes e a 100, 400 e 500%. **Regra: não ler estado
  de jogador com `ATIVO` & 2.**
- Jogo ativo ao acaso (12 sessões de 7.000 VBlanks, 1P e co-op, 100/400/500%): nenhuma regeneração antes da hora.
  Subidas de vida antes dos 5 s são o kit médico (`$11BB2`: +20, ou +40 para a personagem 2; `STV_REGEN` não muda)
  ou personagem nova (0 → 100).

## Troca de arma nos dois sentidos (item novo, 12/12/2026, `patch/troca.asm`)

- Troca do jogo: `$DADA` (C apertado agora, dentro do `$DAB8`) → `$1125E`: som $6B por `$D760`,
  roda os 5 bytes do carrossel `-$6FB6` (A6) = $FF104A para a esquerda (o 2º vem para a frente) e
  `$11C02` pega a arma do espaço da frente (tipo do registro → tabela $11C1C → -$6FAF).
- `TrocaModerno` (chamada pelo `Moderno` do `main.asm` a cada passo do jogador): A apertado agora
  roda para a direita, com o mesmo som e `$11C02`. O pulo do moderno passou para o MODE (bit 3
  de $FF802F; no controle 2, de PAD2_6). Contador de testes `TROCA_CONT` = $FFFF8E (w).

## Kit por personagem (12/12/2026)

- `$F2A`: kit da personagem em $FF1030, tabela `$F98` (8 bytes por personagem: tipo.w, munição.w ×
  2; tipo 0 = nada). 0 = pistola 6 + tipo 3 × 10; 1 = pistola 6 + tipo 2 × 2; 2 = pistola 6 + tipo
  1 × 10; 3 = nada; 4 = tipo $C × 6 + tipo 1 × 10. Chamado no começo de cada parte (`$13D6`, depois
  de `$13A2` remontar o inventário guardado) e na personagem nova depois da morte (`$195C`, depois
  de `$EB6` herdar o inventário da morta). Pula o kit na parte 1 quando -$6FD8 = $F (caminho de
  `$F6C`). Fim em `$F66` (gancho `SteveKit`).
- `$11084`: põe um item (D0 = tipo, -$6FCC = munição; 0 = padrão da tabela `$11222`, teto em
  `$11240`); soma no espaço do mesmo tipo; com os 5 espaços cheios (-$6FB1 = 5) não põe (D7 = -1).
- Inventário guardado da equipe: tipos em -$570F (5 b, $FF28F1) e munições em -$570A; `$E78` guarda
  (na morte, `$17F8`, e no fim da parte, `$1AB8`), `$EB6` recarrega; o jogo novo zera (`$FEC`).
  -$6FB1 ($FF104F) = espaços usados. `$10A30` reinicia o carrossel ($01020304, 4).
- Co-op: `InvInicio` (coop.asm) dá o kit dos dois; no jogo novo o 2 parte do inventário vazio com a
  personagem dele (antes copiava o do 1).

## Fila de DMA e lista de sprites (12/12/2026, `patch/sat.asm`)

- **Fila de DMA**: pedidos de 14 bytes (regs $93-$97 + comando) a partir de $FF0544 (-$7ABC, A6);
  fim da fila em $FF0036 (-$7FCA). `$744` enfileira (D6 = palavras, D4 = origem, D5 = destino
  VRAM) e não escreve o -1; `$171E` escreve o -1 no fim, depois de enfileirar a SAT em `$1714`.
  `$79A` (começo da volta, com a tela ligada e sendo desenhada) manda tudo até o -1 e volta o
  ponteiro para $FF0544 sem escrever -1. Zerada também em `$11C8`.
- **Lista de sprites** (SAT): montada em $FF0044 durante o quadro (espaços do inventário $108FE,
  mapa $E978, $ECF6...), 11-14 sprites no 1P, vai para a VRAM $B800. Os espaços do inventário
  são 5 sprites 4×4 (tiles $4B0-$4FF, paleta 3) em y = 3, x = 40/88/144/200/248 (320 px).
- A 400% o `$79A` cai sempre nas linhas 32-34 da tela, e a troca da lista no meio do desenho
  faz o pé dos espaços piscar. `SatVBlank` (chamada pela `DmaParte1` do wide.asm, só no jogo)
  manda a fila no VBlank da parte 1 se ela está terminada (-1 no ponteiro), zera o ponteiro e
  escreve -1 em $FF0544; o `$79A` acha a fila vazia. Contador de testes `SAT_CONT` = $FFFF90 (w).
  Achado: diff de imagem quadro a quadro (`teste_sat.py`), `mdtrace --watch FF0044:112:w --bp
  079A --bp 146A` (a lista fica pronta antes do $146A) e a fila lida no `mdtest`.

## PLUS na abertura (item novo, 12/12/2026, `patch/plus.asm`)

- **Tela de título** $1D000: sobe a fonte do nome ($119A86: 143 tiles, cabeçalho nº/deslocamento)
  para a VRAM a partir do tile 1 e o resto do cenário; laço em $1D144 (um quadro por volta).
- **Nome**: mapa de tiles pronto em $119B8E, 128 colunas × 12 linhas, linha a cada $100 bytes;
  valor v desenha o tile v+1 (as flags de espelho vão junto). A cada 4 quadros ($1D1B8, contador
  -$76EC = $FF0914) $1D1CA escreve a coluna -$76EE/2 ($FF0912, em bytes) do mapa na coluna
  (-$76EE/2 + 42) & 127 do plano A ($E000, 128 × 32), linhas 0-11; a partir de $100 escreve
  colunas vazias. O plano A rola 2 px por quadro: -$76EA ($FF0916) desce 2 e vai para a tabela de
  rolagem por linha ($FF0938, DMA para $BC00). Linhas 13-27 dos planos A e B são o chão em
  perspectiva; a silhueta são 16 sprites.
- **Ciclo**: com -$76EA = -$560, $1D472 limpa as linhas 0-11 do plano A, zera os contadores e
  mostra o cursor START. Demo: -$7928 ($FF06D8) começa em $564 ($1D13A), desce 1 por quadro e no
  0 vai para a demo ($1D370) = duas passagens.
- **Letra**: miolo de índice 1 e contorno de 4 px que cresce com a distância (4, 7, 10, 13 nas
  retas; 3, 5, 7, 9, 11, 13 nas diagonais; cantos côncavos arredondados com 2 e 3). Paleta 0 em
  degradê alternado (índices vizinhos não são cores vizinhas). Miolos do original: Z 8, E 80, R
  152, O 224, T 360, O 432, L 520, E 584, R 648, A 720, N 792, C 864, E 952 (x em px), linhas 8-87;
  8 px entre letras, 56 px entre palavras.
- **Flashes do chão** ($1D4F6, por quadro): dois canais, cada um uma lista de durações (canal 1
  $1D584, contagem -$7788 = $FF0878; canal 2 $1D594, -$7786); o brilho acende nos últimos 64
  quadros de cada trecho e $7C16 segura escuro. No original acabam ~613/~573 quadros depois do
  início; ponteiros gravados em $1D108/$1D110 e no recomeço $1D492/$1D49A.
- **O mod**: `gerar_plus.py` monta P, U e S com pixels do R (barriga fechada por espelho, girada
  para o U, encurtada 8 linhas para o S) e do L (topo da haste, ponta da barra), juntados pelo
  menor índice, e gera `plus.inc` (mapa de 168 colunas e os tiles que não existem na fonte, nem
  espelhados: 33). Tiles novos na VRAM do título a partir de $440 ($8800, depois do "2 PLAYERS"
  do co-op em $430), subidos em $1D0F4. O laço da coluna ($1D1EC-$1D224) é refeito porque o
  original usa D5 = $100 como passo da linha **no mapa e no plano** (trocar só o $100 estraga o
  plano). Coluna escrita 48 à frente em vez de 42 ($1D1D0): fica fora dos 400 px do núcleo Wide.
  Ciclo em -$6D0, demo em $6D4, flashes com dois trechos a mais (+184 quadros).
- VRAM sem uso no título (zero no quadro 1440): $8600-$B7FF, $BA00-$BBFF.

## Crédito no rodapé do título (item novo, 12/12/2026, `patch/credito.asm`)

- **Fonte dos menus** (8×16): tabela $C7196, por caractere ASCII−32 duas palavras (tile de cima,
  tile de baixo, paleta 3); tiles crus na ROM em $11BB16 + tile × 32 (só existem na VRAM nas
  telas de menu). Paleta 3 das opções: 9 = traço claro, 8 = borda preta, D/E = sombra. Desenho
  em plano por $C6AA4 (D0 = célula, A0 = texto ASCII terminado em 0).
- **Paletas do título**: no laço do nome a paleta 0 é fixa (1 = branco das letras grandes,
  15 = preto); 1 a 3 piscam com os flashes do chão.
- **Lista de sprites do título**: montada no laço em $FF0044 (ponteiro -$7FC2 = $FF803E, próximo
  link -$7FBE = $FF8042), entradas de 8 bytes como na SAT; a silhueta são 16 sprites ($1D2BA) e o
  menu mais alguns ($1D2DA); $1D338 fecha a cadeia e $744 manda para $B800. A SAT da VRAM mostra
  a lista de 0 a 2 quadros depois (os testes toleram isso).
- **O mod**: gancho em $1D31C acrescenta 6 sprites de 4×2 (tiles $470-$49F, VRAM $8E00, subidos
  no 1º quadro de cada passagem, rolagem −2) quando a rolagem ≤ −28 (o Z chega aos 360 px do
  Wide); o recomeço zera a rolagem e o crédito some. `gerar_credito.py` gera `credito.inc`.

## Steve Mode mais lento (item novo, 12/12/2026, `patch/lento.asm`)

- `$DAB8` zera os três alvos (giro $FF0E80, andar $FF0E84, strafe $FF0E88) no começo de cada passo
  (`$DAEE`); o clássico e o `Moderno` os gravam e os dois seguem em `$DBE2`, que suaviza. Agachado
  (altura $FF0E1A < 0), `$DC16` divide andar e strafe por 2; o giro não muda.
- `LentoAlvos` (gancho `hook` de 6 bytes em `$DBE2`, só o `cmpi`; o `bne` de `$DBE8` usa as flags
  que a rotina refaz no fim): com o Steve Mode, giro ÷ 2, andar e strafe ÷ 3; clássico agachado
  × 2/9 (com o ÷ 2 do jogo = 1/9; o moderno já pré-escala 2/3). Alvos medidos: 40/40/16 → 13/13/8,
  agachado 4.

## Aviso FLOOR CLEAR (item novo, 12/12/2026, `patch/limpo.asm`)

- **Contagem de inimigos** `$57E0C`: objetos do andar -$58D6 ($FF272A) com flags `$14` + células do
  mapa do andar com classe de inimigo ($29-$2B, $65-$6B) ainda não ativadas; teto 99; resultado em
  -$58D2 ($FF272E), contador da caixa por `$1E00E` quando muda. Com 0 grava -$58D4 ($FF272C) = $E1
  (`$57EAC`) e põe "ZERO ENEMIES REMAINING" ($1E7B8) na fila de avisos; com -$58D4 ≠ 0 não conta
  mais. Chamada pelo laço a cada 64 quadros de lógica (`$1452`, `$FF0EB6 & $3F`), na troca de
  andar (`$B900`) e na morte dos inimigos (`$14AD8`, `$15698`, `$18532`...).
- `LimpoMarca` (gancho em `$57EAC`) liga o aviso por 300 VBlanks: `LIMPO_ATE` $FFFF92,
  `LIMPO_ON` $FFFF94, `LIMPO_CONT` $FFFF96 (testes). Desenho no framebuffer, fonte 5×7 própria
  (cópia do `GameOver.frase` do co-op): 1P por `LimpoUm` no `BlocoFim`, co-op por `LimpoMetade`
  no começo do `AvisoEspera` (pula a metade que espera numa saída).
- Cuidado: `move.w (sp)+,dN` mexe nas flags; para devolver Z de uma rotina, `movem.w`.

## Avatar do parceiro em outro andar (correção, 12/12/2026)

- O desenho dos objetos (`$132AE`) pula objeto cujo andar (+$32) não é o atual ($FF1029); a
  contagem de inimigos faz o mesmo. O avatar nascia com o andar do início e não mudava: no
  andar seguinte ninguém via o parceiro. `AtualizaAvatar` (coop.asm) grava $FF1029 em +$32 a cada
  quadro. Achado: objeto do avatar lido no mdtest depois do elevador e disassembly de `$1329A`.
- Mapas da parte 1 (RAM $FF7CD6 + andar × $400; classe = tabela $FF7BC6[byte]): elevadores por
  classe, tratadores em $E420: $56/$52/$5A sobem ($E6FE), $55/$51/$59 descem ($E69E), $57/$53/$5B
  os dois ($E75E), $54/$50/$58 a célula da porta ($E7D6); início do andar = classe $77.

## Armas: mira na vista larga e handgun no Steve Mode (12/12/2026, `wide.asm`, `patch/pistola.asm`)

- **Tipos de item** (ordem das mensagens "... COLLECTED" em $1E326-$1E5CB, conferida com handgun 8 e
  shotgun 12): 2 mine, 3 vest, 4 fire extinguisher, 5 fire suit, 6 flashlight, 7 hand grenade, 8
  handgun, 9 night vision, 10 laser aimed gun, 11 rocket launcher, 12 shotgun, 13 flame thrower, 14
  pulse laser, 15 scanner. Arma na mão = tabela $11C1C[tipo] em -$6FAF ($FF1051); tratador do tiro
  pela tabela $12A98 (2 $12BFE, 4 $12CFE, 7 $12E7C, 8 $12EAC, 10 $12F62, 11 $12FF4, 12 $1303C, 13
  $13024, 14 $130DE). -$6FA8 ($FF1058) ≠ 0 = arma ocupada (troca); gravar a arma a cada quadro
  prende esse valor em $20 e a arma não atira.
- **Mira**: `$167B0` acha o alvo (D1 = meia largura da janela, D2 = coluna de mira; devolve A1 =
  objeto ou 0). Chamada com D2 = -$71D8 + $40 em 9 pontos: $11DF6, $12574, $1271E, $1294E, $12D2A,
  $12EF2 (handgun), $12F96, $1307A (shotgun), $1311C. O widescreen só trocava o $40 pelo centro da
  vista em $12EF2; os outros 8 ficaram mirando a coluna 64 (à esquerda do centro de 100, à direita
  do de 50 no co-op) e só acertavam muito de perto. Agora os 9 usam `ColunaMira`. Achado com
  `teste_armas.py` (shotgun sem acerto na v0.6) e grep por `bsr $167b0` na disassembly linear.
- **Dano**: o tratador da arma chama o de acerto do inimigo (+$0A do objeto) com D0 = medida da
  distância e D3/D4 = jogador − inimigo. Dano = $400 − D0 na vida +$36 (morre abaixo de 0), empurrão
  = direção × (dano >> 3) em +$2A/+$2C. Handgun: D0 = dist²/512 (personagens 0 e 2: /1024); shotgun:
  dist (personagem 0: /2); extintor: dano fixo 24 até $12C. Inimigo do 1º andar ($182FC): 400 de
  vida, acerto em $187C8, morte em $184E4 (vira $186B8). 11 tratadores fazem `sub.w D0,($36,A0)`;
  5 têm a morte especial (dano ≥ $338 e morreu: `bsr $157CA` + `move.b (-$5910,A6),($30,A0)`;
  $157CA usa D0 = dano e D3/D4 = direção × 256 / (dist + 1) e cria o objeto $158CC).
- `PistolaAcerto` (gancho em $12F46, 6 bytes `movea.l ($A,A0),A1 / jsr (A1)`): com o Steve Mode,
  D0 = $400 − dano/11 (v0.8; era /6 na v0.7). Se o tratador empurrou (+$2A/+$2C mudaram), o empurrão
  é refeito na escala (dano/6) >> 3 em vez de (dano/11) >> 3; se o tiro matou e o dano original ≥ $338, refaz a morte especial quando o
  tratador a tem (procura `cmpi.w #$338,D0` até o `rts`). RAM: `PST_CONT` $FFFF98 (acertos
  enfraquecidos), `PST_ESPECIAL` $FFFF9A (mortes especiais refeitas), `PST_ESCALA` $FFFF9C (escala do último
  empurrão), só para os testes.

## Diário

- 2026-12-11: passo 0 (viabilidade do trava-fps). Ghidra importado e semeado com cobertura do
  boot ao 1º andar (582 funções). Laço, contadores e timers acima; medições e veredito em
  o roteiro interno (não publicado) ("Passo 0: viabilidade"). Prova de conceito descartável (gancho em $146A
  esperando N VBlanks desde o último pedido, variável em $FFFF00) ficou fora do projeto.
- 2026-12-11 (2): pedido em teste: inimigos no ritmo de 200% e o resto a 500%. Como achei o
  laço dos objetos: (1) ROM de teste com uma máscara em $FFFF10 que pula cada `jsr` do laço
  ($16B0-$16EC, $1452-$1464, $1680, $1642) e mdtest medindo o que para; (2) os inimigos não
  nasciam no MAME pelo caminho de entrada, nem com teletransporte; resolveu copiar a RAM
  inteira ($FF0000-$FFDFFF) do estado do mdtest para o MAME com `--escreve` (chamando
  `mdtrace.main([...])` do Python, a linha de comando não comporta) e aí `--watch`/`--trace`
  mostraram $14624 → $183FA → `jsr (A1)` em $13286 → $131E8. Prova de conceito descartável:
  `hookjmp $13224` que só deixa a lista rodar a cada 3,5 VBlanks (contagem em 1/4 de VBlank,
  sem recuperar atraso). Resultado no roteiro interno (não publicado).
- 2026-12-11 (3): versão de teste no `patch/main.asm` (mesmo gancho da PoC, `INI_PASSO = 14`).
  `testes/teste_inimigos.py`: 100% igual ao original, 400% e 500% com a lista a 17,1 passos/s,
  sem travar em 40 s de jogo.
- 2026-12-11 (4): passo 1, controle moderno. Mapa do controle: $804 lê a porta, $DAB8 aplica
  (ver tabelas). O jogo já tinha strafe (A+esq/dir), giro com suavização, pulo e agachar; o
  moderno só escreve os mesmos alvos que o original ($FF0E80/84/88, $FF0E1C/20) com outros
  botões, então velocidades e suavização são as do jogo. Menu de opções achado pelas strings
  ASCII ("Players:" em $10B71A) e lido na disassembly. A opção mora no bit 8 de $FF0014
  porque o zerador $BD2 (boot e reinício) limpa $FF0018 em diante e $FFF000-$FFFFFF.
  Observações para os testes: girar também desloca a posição (pivô fora do centro); andando
  rápido o jogo balança o ângulo ±2 e a altura ±1; a 100% um toque de 3 quadros pode cair
  entre duas leituras do controle (uma por quadro de lógica, 5-8 VBlanks), também no original.
- 2026-12-11 (5): agachado no moderno a 1/3 (pré-escala dos alvos por 171/256 antes da divisão
  por 2 do jogo). Medido: cruzeiro em pé 40/quadro de lógica (chega em ~25 quadros), agachado
  original 20, moderno 13.
- 2026-12-11 (6): passo 2, viabilidade do widescreen. Montagem da tela lida no VBlank e no laço; perfil do desenho com HV counter; custo de alargar simulado (CPU queimada na proporção + DMA alongado) e medido com `medir_fps.py`. Veredito: reprova no critério a 400% em qualquer largura; opções no roteiro interno (não publicado).
- 2026-12-11 (7): passo 2 feito, opção 2 escolhida (400 px, jogador a ~28 passos/s, a 100% um passo por quadro). Como achei o resto: os pontos de projeção dos objetos pelo padrão `addi.w #$40` depois de `divs` e `move.l #$10000,D5` na disassembly linear; os desenhistas de sprite pelos `lea (-$46DE,A6)` (framebuffer − 4) e `#$FF6126`; os leitores do centro do z-buffer pelos `-$1E5A,A6` e `#$FF6196`; o contador da caixa pelo único comando de VDP constante nessa faixa (`#$44820003`, grep por `#$4[2-7]xx0003`). A faixa vazia nas colunas 64-99 apareceu só na tela, com o framebuffer certo na RAM: era o DMA (sinal apagado entre as partes). Entrada no jogo nos testes por vida = 100 e $FF0E06 <> 0 (a taxa de $FFBE5C muda com a vista larga).
- 2026-12-11 (8): jogado em teste no núcleo Wide: movimento e fluidez aprovados, mas os inimigos estavam invisíveis (no mapa, atirando e tirando vida). Causa: o gancho em $EDAC era um `jsr` de 6 bytes em cima de `cmpi.w #$80,D1 / blt $EDB4`; o `blt` sumia e o `rts` de $EDB2 rodava sempre, então o desenhista de sprites nunca desenhava. Em $EEBC/$F00A o `sub.w D1,D7` depois do trecho coberto passava a rodar sempre. Trocados por `hookjmp` que refazem o desvio. Contador $FFFF3A (sprites que passaram do corte) e checagem no `teste_widescreen.py`.
- 2026-12-11 (9): passo 3, co-op em tela dividida, etapas 1-7, cada uma com cenas no `teste_coop.py` (12 cenas no fim). Endereços na seção "Co-op" acima. O crash do céu (address error com um jogador fora) veio do quadro de exceção do mdtest: PC $1616, lido por OCR em 3×; faltava a4 = $C00000 ao pular para $15E8.
- 2026-12-11 (10): teste jogando no passo 3. Os inimigos estavam rápidos demais a 400% no 2P porque o `BlocoFim` caía no `ObjetosCoop` (achado com contadores numa build de depuração: o endereço de retorno no início do `ObjetosCoop` era $16DA, que é o retorno do `BlocoFim`). Também: avisos sobre o mapa do 1, a ficha depois da pausa do 2 e a faixa entre as metades (roteiro interno, não publicado).
- 2026-12-11 (11): Steve Mode. Dano, colete e munição lidos na disassembly linear (escritores de
  -$721C e de -$6F9C; tabela de armas pelo `jsr (A0)` de `$12A90`). Menu de opções com 7 linhas.
- 2026-12-12 (12): troca de arma ao contrário no A do moderno, pulo no MODE. Rotina de troca lida a
  partir do `bsr $1125E` em `$DAEA`.
- 2026-12-12 (13): teste jogando: personagens 3 e 4 sem pistola no kit; co-op copiava o
  inventário do 1 para o 2. Kit lido a partir do `jsr ($F2A,PC)` de `$13D6`. Inimigos a 13,3 passos/s.
- 2026-12-12 (14): linha piscando no pé dos números de munição a 400%: a SAT ia ao VDP no meio da
  tela pelo `$79A`. Passou para o VBlank (`sat.asm`).
- 2026-12-12 (15): PLUS na abertura. Rotina do nome achada com `mdtrace --trace` de 2 quadros no
  título e a disassembly de $1D000; flashes do chão pelos ponteiros $1D584/$1D594 depois de ver o
  chão escuro com o PLUS na tela.
- 2026-12-12 (16): crédito no rodapé. Fonte dos menus achada pela rotina de texto $C6AA4 e pelos
  tiles lidos da VRAM na tela de opções, procurados na ROM.
- 2026-12-12 (17): Steve Mode mais lento, aviso FLOOR CLEAR e avatar no andar certo (seções acima).
- 2026-12-12 (18): shotgun sem matar (mira de 8 armas na coluna 64) e handgun ÷ 6 no Steve Mode (seção acima).
- 2026-12-12 (19): handgun ÷ 11 (5 tiros) no Steve Mode, empurrão mantido em 1/6.
