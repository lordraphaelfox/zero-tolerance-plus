; ---------------------------------------------------------------------------
; Passo 3: co-op local em tela dividida vertical (dois jogadores, 200 px cada).
;
; Entra pelo item "2 PLAYERS" do título (START / 2 PLAYERS / OPTIONS). O modo
; por cabo do jogo original some do mod ($FF0016 nunca sai de 0; a linha dele no
; menu de opções virou "Controls", ver main.asm).
; Plano, decisões de design e riscos: roteiro interno (não publicado) ("Passo 3"). Endereços: NOTAS.md.
; ---------------------------------------------------------------------------

COOP            equ $FFFF40             ; w: <> 0 = jogo em co-op (gravado no título)
PAD2            equ $FFFF42             ; b: controle 2 como $FF802E (U D L R B C A START)
PAD2_6          equ $FFFF43             ; b: como $FF802F (Z Y X MODE, bit 4 = 6 botões)
PAD2_ANT        equ $FFFF44             ; b: PAD2 do quadro anterior
PAD2_6ANT       equ $FFFF45
VID_ULT         equ $FFFF7C             ; 2 w: vida desenhada na caixa 99 de cada jogador
VIDA_T2         equ $5D8                ; 2 tiles ($BB00, depois da SAT de 80 sprites): vida do jogador 2
ATIVO           equ $FFFF46             ; w: jogador cujo estado está na RAM do jogo (0 = 1, 1 = 2)
AV1             equ $FFFF48             ; l: objeto avatar do jogador 1 (visto na vista 2); 0 = nenhum
AV2             equ $FFFF4C             ; l: avatar do jogador 2 (visto na vista 1)
JOG2_PASSOS     equ $FFFF50             ; w: passos do jogador 2 (para os testes)
PC_BUF          equ $FFF500             ; 50 palavras: uma linha do plano B na ordem da tela (PainelCoop)
PC_OUT          equ $FFF564             ; 50 palavras: a linha nova
PC_BOX          equ $FFF5C8             ; 3 linhas x (caixa 60: 4 + 4 vazias, caixa 99 em +24)
PAUSA2          equ $FFFF52
T2_SLOT         equ $7BC                ; tiles dos espaços 1-3 do inventário do jogador 2 ($F780, 48)
T2_ARMA         equ $59C                ; tiles da arma na mão do jogador 2 ($B380, 21)
HUD2_INIT       equ $FFFF5C             ; w: <> 0 = redesenhar espaços e arma do jogador 2 na vez dele
CEU_ULT         equ $FFFF60             ; 2 w: 1ª coluna do panorama desenhada em cada metade ($FFFF = refazer)
P2CHAR          equ $FFFF64             ; w: personagem escolhida pelo jogador 2 no início
NOVO2           equ $FFFF66             ; w: <> 0 = jogo novo: o 2 recebe o inventário inicial
MORTE2          equ $FFFF68             ; w: <> 0 = o jogador 2 morreu: a sequência de morte roda com ele
FORA            equ $FFFF6A             ; w: bit 0 = jogador 1 sem personagens, bit 1 = jogador 2
LISTA           equ $FF28EC             ; 5 b: personagens disponíveis (0 = morta ou em uso no co-op)
CARD_MASC       equ $FFF910             ; 171 b: tiles da ficha do 1 que aparecem no corte
CARD_SLOT       equ $FFF9C0             ; 171 w: tile da VRAM dado a cada tile da ficha do 2
POOL_P          equ $FFF900             ; l: par atual do banco de tiles livres
POOL_N          equ $FFF904             ; w: tiles que restam no par
POOL_T          equ $FFF906             ; w: próximo tile do par
POOL_J          equ $FFF908             ; w: próximo tile da ficha do 1 a testar
ESP_DIR         equ $FFFF70             ; 2 w: por jogador, saída em que espera (1 sobe, 2 desce, 3 fim do andar)
ESP_T           equ $FFFF74             ; 2 w: INI_PASSOS da última tentativa (espera vale por 3 passos)
ELEV_SALVO      equ $FFFF78             ; w: altura do elevador/escada ($FF116E) antes da célula do passo
HUD_INI         equ $FFFF54             ; l: sprites de $ECE2 do jogador 1 (início e fim na lista)
HUD_FIM         equ $FFFF58             ; w: <> 0 = o jogador 2 pausou (mapa dele, controle 2 manda)
DONO_TAB        equ $FFF400             ; 64 palavras: por vaga do pool de objetos, (passo << 8) | dono
OBJ_POOL        equ $FF11E8             ; pool de objetos (64 x $4C bytes, alocador em $13466)
P2_BUF          equ $FFF000             ; estado do jogador que está fora da RAM do jogo (ver TabTroca)
MSG_BUF         equ $FF0FFA             ; (A6-$7006): buffer de mensagem do modo cabo
AV_DESENHO      equ $16B74              ; desenho do avatar do modo cabo
AV_NADA         equ $13298              ; rts
TIT_CURSOR      equ -$778E              ; (A6) = $FF0872: 0 escondido, 1 START, 2 2 PLAYERS, 3 OPTIONS

TILE_2P         equ $430                ; tiles do texto "2 PLAYERS" na VRAM do título (16)

        ; --- título ---------------------------------------------------------
        hookjmp $1C9E0, TituloEscolha, 8        ; cmpi.w #2,(-$778E,A6) / beq $1CA2A
        hookjmp $1D3D0, TituloCursor, 60        ; cima/baixo (só 1 e 2 no original)
        hookjmp $1D304, TituloDesenho, 8        ; move.w #3,D7 / lea ($1D4D6,PC),A0
        ; --- controle 2 -----------------------------------------------------
        hook    $8F0, LeControle2, 6            ; jsr $C5C26 (solta o Z80) no fim de $804
        ; --- segundo jogador ------------------------------------------------
        hookjmp $12FC, InicioAndar, 8           ; tst.w (-$56EE,A6) / beq $13A2 (modo cabo)
        hookjmp $1648, PausaStart, 22           ; btst #7,PAD / beq / btst #7,PAD_ANT / bne / bset #0,(-$792A)
        hook    $1678, PausaTela, 8             ; bsr $2CEC (tela de pausa) / clr.w (-$56EA,A6)
        hook    $16D4, BlocoFim, 30
        hookjmp $E8C6, MapaDesenho, 8
        hookjmp $EA92, MapaDesenho2, 8          ; idem, com o detector
        hookjmp $E930, PontoMapa, 8             ; ponto azul do parceiro no mapa
        hookjmp $1E204, AvisoTexto, 6           ; lea ($1E04C,PC),A0 / clr.w D0 (texto do aviso no painel)
        hookjmp $1E148, AvisoApaga, 6           ; movea.l #$C00000,A4 (apaga o aviso)
        hookjmp $1470, CeuTopo, 6               ; move.w (-$71FC,A6),D2 / neg.w D2 (céu pelo ângulo)
        hookjmp $C6A16, CarimboSel, 6           ; lea $CA0B2.l,A0 (carimbo DECEASED da seleção)
        hookjmp $E10, SelecaoInicio, 8          ; bsr $102C / bra $976 (depois da seleção do jogador 1)
        hook    $13D2, InvInicio, 8             ; clr.w (-$6FCC,A6) / jsr ($F2A,PC) (inventário do andar pronto)
        hookjmp $1742, MorteVerifica, 8         ; cmpi.w #1,(-$721C,A6) / bhi $177E
        hookjmp $17C0, MorteLista, 24           ; or das 5 personagens / beq $19D8 (game over)
        hookjmp $19D0, MorteFim, 8              ; clr.w (-$56EA,A6) / bra $1442 (fim da sequência de morte)
        hookjmp $B4E4, CelulaEscada, 8          ; cmpi.b #$12,D3 / bcc $B4EC / rts
        hookjmp $B7EC, AndarSobe, 10            ; movem.l D0-D1/A0-A1,-(A7) / cmpi.w #2,(-$58E4,A6)
        hookjmp $B862, AndarDesce, 10
        hookjmp $E634, SaidaAndar, 8            ; move.w #1,(-$58DE,A6) / rts (célula de saída)
        hook    $744, DmaFila, 8                ; movea.l (-$7FCA,A6),A3 / move.w #$9300,D3
        hook    $10A7A, EspacoInv, 6            ; movea.l #$C00000,A4 (desenha um espaço do inventário)
        hook    $10B0C, EndEspaco, 8             ; lsl #8 / lsl #1 / addi #$9600 (número do espaço)
        hook    $10BE2, EndEspaco, 8             ; lsl #8 / lsl #1 / addi #$9600 (número do espaço)
        hook    $10CD0, EndEspaco, 8             ; lsl #8 / lsl #1 / addi #$9600 (número do espaço)
        hook    $10DCA, EndEspaco, 8             ; lsl #8 / lsl #1 / addi #$9600 (número do espaço)
        hook    $10EB6, EndEspaco, 8             ; lsl #8 / lsl #1 / addi #$9600 (número do espaço)
        hook    $10FA2, EndEspaco, 8             ; lsl #8 / lsl #1 / addi #$9600 (número do espaço)
        hook    $124E8, EndEspaco, 8             ; lsl #8 / lsl #1 / addi #$9600 (número do espaço)
        hook    $128CE, EndEspaco, 8             ; lsl #8 / lsl #1 / addi #$9600 (número do espaço)

        novo
; --- título ------------------------------------------------------------------
TituloEscolha:
        clr.w   (COOP).l
        cmpi.w  #3,(TIT_CURSOR,a6)
        beq.s   .opcoes
        cmpi.w  #2,(TIT_CURSOR,a6)
        bne.s   .jogo
        move.w  #1,(COOP).l
.jogo:  jmp     ($1C9E8).l
.opcoes:
        jmp     ($1CA2A).l

; cima/baixo apertados agora movem o cursor entre 1 e 3 (com o menu visível)
TituloCursor:
        tst.w   (TIT_CURSOR,a6)
        beq.s   .fim
        btst    #0,(PAD,a6)
        beq.s   .baixo
        btst    #0,(PAD_ANT,a6)
        bne.s   .baixo
        cmpi.w  #1,(TIT_CURSOR,a6)
        bls.s   .baixo
        subq.w  #1,(TIT_CURSOR,a6)
.baixo: btst    #1,(PAD,a6)
        beq.s   .fim
        btst    #1,(PAD_ANT,a6)
        bne.s   .fim
        cmpi.w  #3,(TIT_CURSOR,a6)
        bcc.s   .fim
        addq.w  #1,(TIT_CURSOR,a6)
.fim:   jmp     ($1D144).l

; sprites do menu: START, 2 PLAYERS (novo) e OPTIONS (24 px mais abaixo)
TituloDesenho:
        bsr.s   Tiles2P
        move.w  #6,d7
        lea     (TabTitulo).l,a0
        jmp     ($1D30C).l

; sobe os tiles de "2 PLAYERS" se ainda não estão na VRAM (o título recarrega
; os gráficos ao voltar da demo)
Tiles2P:
        movem.l d0-d1/a0-a1,-(sp)
        move.w  sr,-(sp)
        move.w  #$2700,sr
        lea     ($C00000).l,a1
        move.l  #(((TILE_2P*32)&$3FFF)<<16)|((TILE_2P*32)>>14),(4,a1)   ; leitura
        lea     (Tiles2PDados).l,a0
        move.l  (a1),d0
        cmp.l   (a0),d0
        bne.s   .sobe
        move.l  #((((TILE_2P+15)*32+28)&$3FFF)<<16)|(((TILE_2P+15)*32+28)>>14),(4,a1)
        move.l  (a1),d0
        cmp.l   (Tiles2PDados+15*32+28).l,d0
        beq.s   .fim
.sobe:  move.l  #$40000000|(((TILE_2P*32)&$3FFF)<<16)|((TILE_2P*32)>>14),(4,a1)
        move.w  #16*8-1,d1
.l:     move.l  (a0)+,(a1)
        dbra    d1,.l
.fim:   move.w  (sp)+,sr
        movem.l (sp)+,d0-d1/a0-a1
        rts

; y, tamanho (link preenchido pelo jogo), tile, x (como a tabela $1D4D6)
TabTitulo:
        dc.w    $110,$900,$840D,$110            ; START
        dc.w    $110,$500,$8413,$128
        dc.w    $128,$100,$8000|TILE_2P,$110    ; 2
        dc.w    $128,$D00,$8000|(TILE_2P+2),$120 ; PLAY
        dc.w    $128,$900,$8000|(TILE_2P+10),$140 ; ERS
        dc.w    $140,$D00,$8417,$110            ; OPTIONS
        dc.w    $140,$900,$841F,$130

        align   4
Tiles2PDados:
        include "titulo2p.inc"

; --- duas vistas ---------------------------------------------------------------
; A tela larga do passo 2 (framebuffer de 200 colunas, DMA e mapa de tiles) fica
; igual: a vista 1 usa as colunas 0-99 (parte 1 do DMA) e a vista 2 as 100-199
; (parte 2). Cada uma tem 100 colunas, centro 50 e a mesma distância focal
; (~76° de campo, `TabAng100`). Antes da vista 2 espera o DMA do quadro anterior
; acabar (a parte 2 é a dela).
DesenhoCoop:
        movem.l d0-d1/a0,-(sp)
        bsr.w   MapaVista
        move.w  #1,(WIDE_DMA).l
        moveq   #0,d0
        bsr.w   ModoMetade
        move.l  (AV1).l,d0              ; o próprio avatar não aparece na própria vista
        beq.s   .a2
        movea.l d0,a0
        move.l  #AV_NADA,($E,a0)
.a2:    move.l  (AV2).l,d0
        beq.s   .a3
        movea.l d0,a0
        move.l  #AV_DESENHO,($E,a0)
        btst    #1,(FORA+1).l           ; o 2 saiu: o avatar dele some
        beq.s   .a3
        move.l  #AV_NADA,($E,a0)
.a3:    movem.l (sp)+,d0-d1/a0
        btst    #0,(FORA+1).l
        beq.s   .desenha
        moveq   #0,d0
        bra.w   GameOver
.desenha:
        jsr     ($B9A6).l               ; a vista 2 sai em BlocoFim, com o jogador 2
        moveq   #0,d0
        bra.w   AvisoEspera

; d0 = 0 (vista 1) ou 1 (vista 2): parâmetros da vista e seno/cosseno escalados
ModoMetade:
        move.w  #50,(VIS_C).l
        move.w  #100,(VIS_N).l
        move.w  #99,(VIS_ULT).l
        move.l  #TabAng100,(VIS_TAB).l
        tst.w   d0
        bne.s   .v2
        move.w  #100,(VIS_DMAC).l       ; tudo na parte 1 do DMA: não espera
        clr.w   (VIS_COL0).l
        move.l  #ZBUF,(VIS_Z).l
        bra.w   TrigEscala
.v2:    clr.w   (VIS_DMAC).l
        move.w  #100,(VIS_COL0).l
        move.l  #ZBUF+200,(VIS_Z).l
        bra.w   TrigEscala

; --- segundo jogador --------------------------------------------------------------
; O estado de um jogador (posição, ângulo, movimento, vida, armas, personagem,
; objeto do jogador, ritmo dos passos) fica nas faixas de TabTroca, escolhidas
; medindo o que muda quando só o jogador age (andar, girar, atirar, trocar arma,
; pular, agachar). $FF0EB8-$FF102F é do mundo: listas de portas e gatilhos
; ($FF0EC6), buffer de mensagem ($FF0FFA), mapa ($FF1024) e andar ($FF1028); o do jogador
; que não está jogando agora fica em P2_BUF, na mesma ordem. TrocaJogador troca
; as duas cópias. Por quadro: jogador 1 normal (controle, objetos, vista 1, fim);
; em BlocoFim troca para o 2, roda passo, vista 2 e fim com o controle 2, e
; destroca.
TabTroca:
        dc.l    R1_INI
        dc.w    ($FF0EB6-R1_INI)/2-1    ; movimento, vida, posição... até o contador $FF0EB6
        dc.l    $FF1030
        dc.w    ($FF10A2-$FF1030)/2-1   ; personagem, armas, munição (até a lista da vista)
        dc.l    $FF116E
        dc.w    3-1                     ; altura do olhar ($FF116E/$FF1170) e $FF1172
        dc.l    $FF119C
        dc.w    $44/2-1                 ; objeto do jogador
        dc.l    JOG_VB
        dc.w    4-1                     ; ritmo dos passos (JOG_VB, JOG_ACC, JOG_PEND, JOG_PASSOS)
        dc.l    0

R1_INI          equ $FF0DDE
R2_P2           equ $FF0EB6-R1_INI      ; R2 ($FF1030) no buffer do jogador 2
P2_OBJ_OFS      equ ($FF0EB6-R1_INI)+($FF10A2-$FF1030)+6    ; onde o objeto do jogador fica em P2_BUF

TrocaJogador:
        movem.l d0-d1/a0-a2,-(sp)
        ori.w   #2,(ATIVO).l            ; bit 1 = trocando (para os testes não lerem no meio)
        lea     (TabTroca).l,a2
        lea     (P2_BUF).l,a1
.faixa: move.l  (a2)+,d0
        beq.s   .fim
        movea.l d0,a0
        move.w  (a2)+,d1
.w:     move.w  (a0),d0
        move.w  (a1),(a0)+
        move.w  d0,(a1)+
        dbra    d1,.w
        bra.s   .faixa
.fim:   eori.w  #3,(ATIVO).l
        movem.l (sp)+,d0-d1/a0-a2
        rts

; Início do andar (no lugar do teste do modo cabo, que nunca liga): no co-op o
; jogador 2 nasce como cópia do 1, os dois a meia célula do início (como o modo
; cabo fazia), e cada um ganha um avatar visível na vista do outro.
InicioAndar:
        tst.w   (COOP).l
        beq.w   .orig
        movem.l d0-d1/a0-a2,-(sp)
        tst.w   (NOVO2).l               ; parte nova do jogo: o 2 guarda personagem,
        bne.s   .novo                   ; inventário e vida (R2 e $FF0DE4)
        lea     (P2_BUF+R2_P2).l,a0
        lea     (CARD_SLOT).l,a1
        move.w  #($FF10A2-$FF1030)/2-1,d0
.g:     move.w  (a0)+,(a1)+
        dbra    d0,.g
        move.w  (P2_BUF+$FF0DE4-R1_INI).l,(a1)
.novo:  clr.w   (ATIVO).l
        lea     (TabTroca).l,a2         ; P2_BUF = cópia do estado do jogador 1
        lea     (P2_BUF).l,a1
.faixa: move.l  (a2)+,d0
        beq.s   .copiou
        movea.l d0,a0
        move.w  (a2)+,d1
.w:     move.w  (a0)+,(a1)+
        dbra    d1,.w
        bra.s   .faixa
.copiou:
        move.w  ($FF0DEC).l,d0
        addi.w  #$40,($FF0DEC).l
        subi.w  #$40,d0
        move.w  d0,(P2_BUF+$FF0DEC-R1_INI).l
        tst.w   (NOVO2).l
        bne.s   .av
        lea     (CARD_SLOT).l,a0
        lea     (P2_BUF+R2_P2).l,a1
        move.w  #($FF10A2-$FF1030)/2-1,d0
.r:     move.w  (a0)+,(a1)+
        dbra    d0,.r
        move.w  (a0),(P2_BUF+$FF0DE4-R1_INI).l
.av:    clr.w   (JOG2_PASSOS).l
        clr.l   (ESP_DIR).l
        moveq   #1,d0
        bsr.s   NovoAvatar
        move.l  a0,(AV1).l
        moveq   #2,d0
        bsr.s   NovoAvatar
        move.l  a0,(AV2).l
        movem.l (sp)+,d0-d1/a0-a2
        jmp     ($13A2).l
.orig:  tst.w   (-$56EE,a6)
        beq.s   .semcabo
        jmp     ($1304).l
.semcabo:
        jmp     ($13A2).l

; d0 = id -> a0 = objeto avatar (mensagem 4 do modo cabo, $1C826), ou 0
NovoAvatar:
        lea     (MSG_BUF).l,a0
        move.b  #4,(a0)+
        move.b  d0,(a0)+
        move.w  ($FF0DEC).l,(a0)+
        move.w  ($FF0DEE).l,(a0)+
        move.b  #$E0,(a0)+
        move.b  #$FA,(a0)+
        move.b  ($FF1029).l,(a0)+
        move.b  #$0D,(a0)+
        clr.l   (a0)+
        lea     (MSG_BUF+1).l,a0
        jsr     ($1C826).l              ; a0 = objeto novo (0 se a lista está cheia)
        rts

; Atualiza o avatar do jogador ativo (d0 = id) com a mensagem $0C que o modo cabo
; mandava a cada quadro ($1C43C monta: posição, seno/cosseno, altura, animação).
AtualizaAvatar:
        movem.l d0-d7/a0-a5,-(sp)
        move.w  d0,-(sp)
        jsr     ($1C43C).l              ; monta em MSG_BUF e põe na fila do cabo (fica lá)
        move.w  (sp)+,d0
        lea     (MSG_BUF+1).l,a0
        move.b  d0,(a0)
        move.w  d0,-(sp)
        jsr     ($1C74A).l
        move.w  (sp)+,d0
        lea     (AV1).l,a0
        cmpi.w  #1,d0
        beq.s   .av
        lea     (AV2).l,a0
.av:    movea.l (a0),a0
        move.l  a0,d0
        beq.s   .x
        andi.w  #~$C8,(4,a0)            ; a mira ($167B0) não escolhe o parceiro: sem fogo amigo
        move.b  ($FF1029).l,($32,a0)    ; andar atual: o desenho ($132AE) pula objeto de outro andar
.x:     movem.l (sp)+,d0-d7/a0-a5
        rts

; START de qualquer controle pausa (no 1P, só o 1, como no original)
PausaStart:
        btst    #7,(PAD,a6)
        beq.s   .p2
        btst    #7,(PAD_ANT,a6)
        beq.s   .pausa
.p2:    tst.w   (COOP).l
        beq.s   .nao
        btst    #7,(PAD2).l
        beq.s   .nao
        btst    #7,(PAD2_ANT).l
        bne.s   .nao
        move.w  #1,(PAUSA2).l
.pausa: bset    #0,(-$792A,a6)
        jmp     ($165E).l
.nao:   jmp     ($1672).l

; tela de pausa (mapa): com o jogador 2 na RAM do jogo se foi ele quem pausou
PausaTela:
        tst.w   (PAUSA2).l
        bne.s   .dois
        jsr     ($2CEC).l
        bra.s   .fim
.dois:  jsr     (TrocaJogador).l
        move.w  (PAD2).l,(PAD,a6)       ; vira PAD_ANT na 1ª leitura: o START que pausou não despausa
        jsr     ($2CEC).l
        jsr     (TrocaJogador).l
        clr.w   (PAUSA2).l
        jsr     (PainelRefaz).l         ; a pausa redesenhou o painel com a ficha do 2
.fim:   clr.w   (-$56EA,a6)
        rts

; Redesenha a vida do jogador ativo na caixa 99 ($D98E, tile escolhido pela VidaTile)
; quando mudou desde o último desenho: cobre o começo do jogo, a volta do jogador,
; painel refeito e mudanças de vida que o jogo não redesenha.
VidaCheca:
        movem.l d0-d1/a0,-(sp)
        move.w  (ATIVO).l,d0
        andi.w  #1,d0
        add.w   d0,d0
        lea     (VID_ULT).l,a0
        move.w  (-$721C,a6),d1
        cmp.w   (a0,d0.w),d1
        beq.s   .x
        move.w  d1,(a0,d0.w)
        jsr     ($D98E).l
.x:     movem.l (sp)+,d0-d1/a0
        rts

; No lugar de jsr $E816/$ECE2/$ECC0/$B35C/$13182 (câmera, sprites do HUD,
; gatilhos do mapa, centro da vista).
BlocoFim:
        tst.w   (COOP).l
        bne.s   .coop
        ifndef  SEM_STEVE
        jsr     (SteveQuadro).l         ; Steve Mode: regeneração e pistola (steve.asm)
        endif
        ifndef  SEM_LIMPO
        jsr     (LimpoUm).l             ; FLOOR CLEAR / GO TO EXIT na vista larga (limpo.asm)
        endif
        jsr     ($E816).l
        jsr     ($ECE2).l
        jsr     ($ECC0).l
        jsr     ($B35C).l
        jmp     ($13182).l
.coop:  moveq   #0,d0
        btst    #0,(FORA+1).l
        beq.s   .h0
        move.l  (-$7FC2,a6),(HUD_INI).l ; fora do jogo: sem HUD (faixa vazia para a metade 2)
        move.l  (-$7FC2,a6),(HUD_FIM).l
        bra.s   .h1
.h0:    bsr.w   HudMetade               ; radar, caixas e arma do jogador 1 na metade 1
.h1:
        ifndef  SEM_STEVE
        jsr     (SteveQuadro).l         ; Steve Mode do jogador 1
        endif
        bsr.w   VidaCheca               ; vida do 1 na caixa 99 da metade 1
        jsr     ($ECC0).l
        jsr     ($B35C).l
        jsr     ($13182).l
        moveq   #1,d0
        bsr.w   AtualizaAvatar
        bsr.w   TrocaJogador
        ifndef  SEM_STEVE
        jsr     (SteveQuadro).l         ; Steve Mode do jogador 2
        endif
        bsr.w   VidaCheca               ; vida do 2 nos tiles dele
        move.w  (PAD,a6),-(sp)          ; o jogador 2 joga com o controle 2
        move.w  (PAD_ANT,a6),-(sp)
        move.w  (PAD2).l,(PAD,a6)
        move.w  (PAD2_ANT).l,(PAD_ANT,a6)
        move.w  (JOG_PASSOS).l,-(sp)
        jsr     (PassoJogador).l
        move.w  (JOG_PASSOS).l,d0
        sub.w   (sp)+,d0
        add.w   d0,(JOG2_PASSOS).l
        bsr.w   ObjJogador
        moveq   #2,d0
        bsr.w   AtualizaAvatar
        bsr.w   ForcaFundo              ; colunas de fundo pela altura do jogador 2
.esp:   tst.w   (-$7FFE,a6)             ; a vista 2 está na parte 2 do DMA
        bne.s   .esp
        moveq   #1,d0
        bsr.w   ModoMetade
        movea.l (AV2).l,a0
        move.l  a0,d0
        beq.s   .a1
        move.l  #AV_NADA,($E,a0)
.a1:    movea.l (AV1).l,a0
        move.l  a0,d0
        beq.s   .a2
        move.l  #AV_DESENHO,($E,a0)
        btst    #0,(FORA+1).l
        beq.s   .a2
        move.l  #AV_NADA,($E,a0)
.a2:    btst    #1,(FORA+1).l
        beq.s   .a2d
        moveq   #1,d0
        bsr.w   GameOver
        bra.s   .a2f
.a2d:   jsr     ($B9A6).l
        moveq   #1,d0
        bsr.w   AvisoEspera
.a2f:
        tst.w   (HUD2_INIT).l           ; painel redesenhado: espaços e arma do 2 nos tiles dele
        beq.s   .a3
        clr.w   (HUD2_INIT).l
        jsr     ($10A56).l
        bsr.w   FichaP2
        moveq   #0,d0
        move.b  (-$6FB0,a6),d0
        bmi.s   .a3
        jsr     ($11C76).l
.a3:    moveq   #1,d0
        btst    #1,(FORA+1).l
        bne.s   .h2
        bsr.w   HudMetade               ; o tiro do jogador 2 sai daqui ($ECE2 -> $11C2C)
.h2:    bsr.w   FaixaSprites
        jsr     ($ECC0).l
        jsr     ($B35C).l
        jsr     ($13182).l
        bsr.w   MorteConta2
        move.w  (sp)+,(PAD_ANT,a6)
        move.w  (sp)+,(PAD,a6)
        bsr.w   TrocaJogador
        bra.w   ForcaFundo              ; colunas de fundo de volta às do jogador 1

; --- inimigos: cada objeto com o jogador mais perto ---------------------------------
; Os tratadores dos objetos leem a posição e a vida do jogador direto na RAM. No
; co-op o passo dos objetos ($1322C) roda em duas passadas: com o jogador 1 ativo,
; só os objetos mais perto dele (ou à mesma distância); depois troca para o 2 e
; roda os dele. O dono é decidido uma vez por passo (DONO_TAB, marcado com o
; contador de passos INI_PASSOS); objeto criado na passada 1 é decidido na 2.
; Entra com o objeto do jogador 1 já atualizado; o do 2 vem de BlocoFim.
ObjetosCoop:
        moveq   #0,d6                   ; passada do jogador 1
        bsr.s   .passada
        bsr.w   TrocaJogador
        moveq   #1,d6
        bsr.s   .passada
        bra.w   TrocaJogador
; igual a $1322C-$13298, com o dono conferido antes do tratador; d6 = passada
.passada:
        move.w  (OBJ_QTD_A6,a6),d7
        beq.s   .vazia
        subq.w  #1,d7
        movea.l (-$5B16,a6),a0
.obj:   move.l  (a0),-(sp)
        move.w  ($20,a0),($26,a0)
        move.w  ($22,a0),($28,a0)
        tst.w   ($20,a0)
        bmi.s   .fora
        tst.w   ($22,a0)
        bmi.s   .fora
        cmpi.w  #$2000,($20,a0)
        bcc.s   .fora
        cmpi.w  #$2000,($22,a0)
        bcc.s   .fora
        tst.b   ($32,a0)
        bmi.s   .fora
        cmpi.b  #$F,($32,a0)
        bls.s   .dentro
.fora:  move.w  ($4,a0),d0
        andi.w  #$20,d0
        bne.s   .dentro
        tst.w   d6
        bne.s   .prox                   ; já tratado na passada 1
        jsr     ($13554).l
        bra.s   .prox
.dentro:
        bsr.s   Dono
        cmp.b   d6,d0
        bne.s   .prox
        subq.b  #1,($1F,a0)
        bpl.s   .prox
        movea.l ($12,a0),a1
        movem.w d6-d7,-(sp)
        jsr     (a1)
        movem.w (sp)+,d6-d7
.prox:  movea.l (sp)+,a0
        cmpa.l  #0,a0
        beq.s   .vazia
        dbra    d7,.obj
.vazia: rts

; a0 = objeto -> d0.b = dono neste passo (0 = jogador 1, 1 = jogador 2); empate fica
; com o 1. Usa d1-d4/a1-a2.
Dono:
        move.l  a0,d1
        subi.l  #OBJ_POOL,d1
        bcs.s   .um                     ; fora do pool: jogador 1
        divu.w  #$4C,d1
        cmpi.w  #64,d1
        bcc.s   .um
        add.w   d1,d1
        lea     (DONO_TAB).l,a1
        adda.w  d1,a1
        move.b  (INI_PASSOS+1).l,d2
        cmp.b   (a1),d2
        bne.s   .decide
        move.b  (1,a1),d0
        rts
.decide:
        move.b  d2,(a1)
        ; distância (maior eixo) ao jogador 1 e ao 2, pelos objetos dos jogadores
        moveq   #0,d0
        move.w  ($20,a0),d1
        move.w  ($22,a0),d2
        tst.w   d6                      ; o jogador 1 está em OBJ_JOG na passada 1, em P2 na 2
        bne.s   .p2ativo
        bsr.s   .dist1
        move.w  d3,-(sp)
        bsr.s   .dist2
        bra.s   .compara
.p2ativo:
        bsr.s   .dist1b
        move.w  d3,-(sp)
        bsr.s   .dist2b
.compara:
        move.w  (sp)+,d4                ; d4 = distância ao 1, d3 = ao 2
        btst    #0,(FORA+1).l           ; quem saiu do jogo não é perseguido
        bne.s   .dono2
        btst    #1,(FORA+1).l
        bne.s   .grava
        cmp.w   d4,d3
        bcc.s   .grava
.dono2: moveq   #1,d0
.grava: move.b  d0,(1,a1)
        rts
.um:    moveq   #0,d0
        rts
; d3 = maior eixo de (d1,d2) - (x,y) no endereço dado
.dist1: lea     ($FF119C+$20).l,a2      ; jogador 1 ativo
        bra.s   .dist
.dist2: lea     (P2_BUF+P2_OBJ_OFS+$20).l,a2
        bra.s   .dist
.dist2b: lea    ($FF119C+$20).l,a2      ; passada 2: o jogador 2 está na RAM do jogo
        bsr.s   .dist
        rts
.dist1b: lea    (P2_BUF+P2_OBJ_OFS+$20).l,a2
.dist:  move.w  d1,d3
        sub.w   (a2)+,d3
        bpl.s   .dx
        neg.w   d3
.dx:    move.w  d2,d4
        sub.w   (a2),d4
        bpl.s   .dy
        neg.w   d4
.dy:    cmp.w   d4,d3
        bcc.s   .ok
        move.w  d4,d3
.ok:    rts

; Objeto do jogador ativo ($FF119C) com a posição dele, como o início do passo
; dos objetos ($131E8-$13222) faz para o jogador 1 a cada quadro.
ObjJogador:
        andi.w  #$1FFF,(-$7214,a6)
        andi.w  #$1FFF,(-$7212,a6)
        lea     (-$6E64,a6),a0
        move.w  (-$71E6,a6),($24,a0)
        move.w  (-$7214,a6),($20,a0)
        move.w  (-$7212,a6),($22,a0)
        move.w  (-$7200,a6),($2A,a0)
        move.w  (-$71FE,a6),($2C,a0)
        move.b  (-$6FD7,a6),($32,a0)
        move.l  #$D800,($A,a0)
        rts

; $D49A só refaz as colunas de fundo (FUNDO_COL) quando a altura muda; com dois
; jogadores elas são de quem desenhou por último: força refazer.
ForcaFundo:
        move.w  (-$71E6,a6),d0
        not.w   d0
        move.w  d0,(-$71E2,a6)
        jmp     ($D49A).l

; --- controle 2 ----------------------------------------------------------------
; Mesma leitura de $804 na porta 2 ($A10005). O controle da porta ($A1000B) é
; regravado a cada vez: o código do cabo do jogo o deixa em modo serial. Só no co-op. Porta vazia que lê "tudo apertado" (cima+baixo ou
; esquerda+direita juntos) vale nada apertado.
LeControle2:
        tst.w   (COOP).l
        beq.w   .fim
        movem.l d0-d4/a0-a1,-(sp)
        move.b  #$40,($A1000B).l        ; TH como saída (o código do cabo do jogo muda)
        lea     ($A10005).l,a1
        lea     (PAD2).l,a0
        move.w  (a0),(PAD2_ANT).l
        move.b  #$40,(a1)
        nop
        nop
        nop
        move.b  (a1),d0                 ; TH=1: C B R L D U
        move.b  #0,(a1)
        nop
        nop
        nop
        move.b  (a1),d1                 ; TH=0: START A 0 0 D U
        move.b  #$40,(a1)
        nop
        nop
        nop
        move.b  #0,(a1)
        nop
        nop
        nop
        move.b  #$40,(a1)
        nop
        nop
        nop
        move.b  #0,(a1)
        nop
        nop
        nop
        move.b  (a1),d3                 ; 3º TH=0: 0 0 0 0 no 6 botões
        move.b  #$40,(a1)
        nop
        nop
        nop
        move.b  (a1),d4                 ; 4º TH=1: C B MODE X Y Z
        move.b  #0,(a1)
        nop
        nop
        nop
        move.b  (a1),d2                 ; 4º TH=0: 1 1 1 1 no 6 botões
        move.b  #$40,(a1)
        andi.w  #$F,d3
        andi.w  #$F,d2
        eor.w   d3,d2
        cmpi.w  #$F,d2
        beq.s   .seis
        move.w  #$FF,d4                 ; 3 botões: nada de X/Y/Z, bit 4 = 0
        bra.s   .tres
.seis:  bclr    #4,d4
.tres:  asl.w   #2,d1
        andi.w  #$3F,d0
        andi.w  #$C0,d1
        or.w    d1,d0
        not.w   d0
        not.w   d4
        move.b  d0,d1                   ; plausível?
        andi.b  #3,d1
        cmpi.b  #3,d1
        beq.s   .vazia
        move.b  d0,d1
        andi.b  #$C,d1
        cmpi.b  #$C,d1
        bne.s   .grava
.vazia: moveq   #0,d0
        moveq   #0,d4
.grava: move.b  d0,(a0)+
        move.b  d4,(a0)
        tst.w   (PAUSA2).l              ; na tela de pausa do jogador 2, o controle 2 manda
        beq.s   .sai
        move.w  (PAD2).l,(PAD,a6)
.sai:   movem.l (sp)+,d0-d4/a0-a1
.fim:   jmp     ($C5C26).l

; --- sprites do HUD por metade ------------------------------------------------
; d0 = metade. $E816 (mapa e radar) e $ECE2 (caixas do painel, máscaras, arma e
; tiro) põem sprites na lista em -$7FC2 com X de 1P; aqui cada um vai para o seu
; lugar na metade (layout de PainelCoop).
HudMetade:
        move.w  d0,-(sp)
        move.l  (-$7FC2,a6),-(sp)
        jsr     ($E816).l
        movea.l (sp)+,a0
        move.w  (sp),d1
        bsr.s   .radar
        move.l  (-$7FC2,a6),-(sp)
        jsr     ($ECE2).l
        movea.l (sp)+,a0
        move.w  (sp)+,d1
        bne.s   .dois
        move.l  a0,(HUD_INI).l
        move.l  (-$7FC2,a6),(HUD_FIM).l
        bra.s   .painel
.dois:  bsr.s   .painel
; ordem final: radar e caixas dos dois, máscaras (X = 0/1, escondem o que vem
; depois nas linhas do painel) e as armas. As máscaras do 1 somem e a arma do 1
; vai para o fim.
        movea.l (HUD_INI).l,a0
.m0:    cmpa.l  (HUD_FIM).l,a0
        bcc.s   .mx
        move.w  (4,a0),d0
        andi.w  #$7FF,d0
        cmpi.w  #1,d0                   ; máscara: tile 1 em X = 0/1
        bne.s   .m1
        move.w  #$80+260,(a0)
        bra.s   .m2
.m1:    move.w  (4,a0),d0
        andi.w  #$7FF,d0
        cmpi.w  #$500,d0
        bcs.s   .m2
        movea.l (-$7FC2,a6),a1          ; copia no fim com o elo seguinte
        move.l  (a0),(a1)
        move.l  (4,a0),(4,a1)
        move.w  (-$7FBE,a6),d0
        move.b  d0,(3,a1)
        addq.w  #1,(-$7FBE,a6)
        addq.l  #8,(-$7FC2,a6)
        move.w  #$80+260,(a0)
.m2:    addq.l  #8,a0
        bra.s   .m0
.mx:    rts
; radar: o mapa saiu das telas 18-27 para 2-11 da metade: -128 + 200*metade
.radar: move.w  #-128,d2
        tst.w   d1
        beq.s   .r0
        addi.w  #200,d2
.r0:    cmpa.l  (-$7FC2,a6),a0
        bcc.s   .rx
        add.w   d2,(6,a0)
        addq.l  #8,a0
        bra.s   .r0
.rx:    rts
; caixas de cima (tiles $4B0/$4C0/$4F0): telas 16-36 -> 4-24 da metade; janelas
; $4D0/$4E0 ficam fora (somem); arma ($500): centro da vista da metade; máscaras
; (X <= 1) ficam
.painel:
        move.l  a0,-(sp)
        bsr.s   .lugar
        movea.l (sp)+,a0
        tst.w   d1
        bne.w   .tiles2
        rts
.lugar: move.w  #-96,d2                 ; caixas
        move.w  #-100,d3                ; arma
        tst.w   d1
        beq.s   .p0
        addi.w  #200,d2
        addi.w  #200,d3
.p0:    cmpa.l  (-$7FC2,a6),a0
        bcc.s   .px
        move.w  (4,a0),d0
        andi.w  #$7FF,d0
        cmpi.w  #1,d0
        beq.s   .prox
        cmpi.w  #$500,d0
        bcs.s   .naoarma
        add.w   d3,(6,a0)
        bra.s   .prox
.naoarma:
        cmpi.w  #$4B0,d0                ; espaços do inventário: carrossel com o
        bcs.s   .prox                   ; escolhido no meio (X 40/88/144/200/248);
        cmpi.w  #128+40,(6,a0)          ; na metade cabem os três do meio
        beq.s   .some
        cmpi.w  #128+248,(6,a0)
        beq.s   .some
        add.w   d2,(6,a0)
        bra.s   .prox
.some:  move.w  #$80+260,(a0)           ; abaixo da tela
.prox:  addq.l  #8,a0
        bra.s   .p0
.px:    rts
; jogador 2: os sprites dos espaços 1-3 e da arma usam os tiles dele
.tiles2:
        movem.l d0/a0,-(sp)
.t0:    cmpa.l  (-$7FC2,a6),a0
        bcc.s   .tx
        move.w  (4,a0),d0
        andi.w  #$7FF,d0
        cmpi.w  #$500,d0
        bcs.s   .t1
        cmpi.w  #$515,d0
        bcc.s   .t2
        addi.w  #T2_ARMA-$500,(4,a0)
        bra.s   .t2
.t1:    cmpi.w  #$4B0,d0
        bcs.s   .t2
        cmpi.w  #$4E0,d0
        bcc.s   .t2
        addi.w  #T2_SLOT-$4B0,(4,a0)
.t2:    addq.l  #8,a0
        bra.s   .t0
.tx:    movem.l (sp)+,d0/a0
        rts

; fila de DMA ($744): no co-op, com o jogador 2 na RAM, os gráficos da arma na
; mão ($A000, 21 tiles) vão para os tiles dele
DmaFila:
        tst.w   (COOP).l
        beq.s   .x
        btst    #0,(ATIVO+1).l
        beq.s   .x
        cmpi.w  #$A000,d5
        bcs.s   .x
        cmpi.w  #$A000+21*32,d5
        bcc.s   .x
        addi.w  #T2_ARMA*32-$A000,d5
.x:     movea.l (-$7FCA,a6),a3
        move.w  #$9300,d3
        rts

; número (munição, %) de um espaço do inventário: oito rotinas fazem d0 = espaço * $200
; + $9600. No co-op, com o jogador 2 na RAM, vai para os tiles dele (como EspacoInv);
; sem isso o número do 2 era desenhado no espaço do 1.
EndEspaco:
        lsl.w   #8,d0
        add.w   d0,d0
        tst.w   (COOP).l
        beq.s   .um
        btst    #0,(ATIVO+1).l
        beq.s   .um
        cmpi.w  #3*$200,d0
        bcc.s   .fora
        addi.w  #T2_SLOT*32,d0
        rts
.fora:  addi.w  #$9C00-3*$200,d0
        rts
.um:    addi.w  #$9600,d0
        rts

; um espaço do inventário ($10A7A, a0 = entrada em $FF1036 + 4*espaço): no co-op
; o endereço na VRAM sai do espaço e do jogador (o original só segue em frente)
EspacoInv:
        movea.l #$C00000,a4
        tst.w   (COOP).l
        beq.s   .x
        movem.l d0-d1,-(sp)
        move.l  a0,d0
        subi.l  #$FF1036,d0
        lsr.w   #2,d0                   ; espaço 0-4
        moveq   #9,d1
        lsl.w   d1,d0                   ; * $200
        btst    #0,(ATIVO+1).l
        bne.s   .dois
        addi.w  #$9600,d0
        bra.s   .cmd
.dois:  cmpi.w  #3*$200,d0
        bcc.s   .fora
        addi.w  #T2_SLOT*32,d0
        bra.s   .cmd
.fora:  addi.w  #$9C00-3*$200,d0        ; 4 e 5 do jogador 2: lugar dos 4 e 5 do 1 (escondidos)
.cmd:   move.w  d0,d1
        andi.w  #$3FFF,d1
        ori.w   #$4000,d1
        swap    d1
        move.w  d0,d1
        rol.w   #2,d1
        andi.w  #3,d1
        move.l  d1,(4,a4)
        movem.l (sp)+,d0-d1
.x:     rts

; mapa do radar ($E8C6: move.w #$C81A,D2 / movea.l (-$6FDC,A6),A0): no co-op
; desenha as 10x10 células na metade do jogador ativo, telas 2-11 de cada metade,
; linhas 17-26 (a metade 1 passa da coluna 63 do plano para a 0)
MapaDesenho:
        tst.w   (COOP).l
        bne.s   .coop
        move.w  #$C81A,d2
        movea.l (-$6FDC,a6),a0
        jmp     ($E8CE).l
.coop:  suba.l  a3,a3
        bsr.w   MapaCoop
        jmp     ($E930).l

; $E930 (todo quadro sem detector, mapa redesenhado ou não): ponto do parceiro antes do
; ponto do jogador
PontoMapa:
        movea.l (-$7FC2,a6),a2
        tst.w   (COOP).l
        beq.s   .o
        bsr.s   PontoParceiro
.o:     lea     ($E956).l,a0
        jmp     ($E938).l

; o mesmo com o detector no inventário ($EA34, (-$6F9E) >= 0): o mapa vem a cada
; quadro e as células de inimigo ganham um sprite piscando (d5 = tile, a2 = lista)
MapaDesenho2:
        tst.w   (COOP).l
        bne.s   .coop
        move.w  #$C81A,d2
        movea.l (-$6FDC,a6),a0
        jmp     ($EA9A).l
.coop:  addq.w  #5,d5
        movea.w #1,a3
        bsr.s   MapaCoop
        bsr.w   PontoParceiro
        jmp     ($EB38).l

; ponto azul do parceiro no mapa (decisão de design): o sprite do ponto do jogador
; ($E966: y = $12E + (y - célula do centro)/32, x = $10E + ...) com a posição do outro
; jogador (P2_BUF) e a paleta 2, que nos mesmos índices tem tons de azul. Fora do
; mapa (mais de 5 células) ou parceiro fora do jogo: nada. a2 = lista de sprites.
PontoParceiro:
        movem.l d0-d2,-(sp)
        move.w  (ATIVO).l,d0
        andi.w  #1,d0
        moveq   #2,d1
        lsr.w   d0,d1                   ; bit do parceiro: 2 se o ativo é o 1, 1 se é o 2
        move.w  (FORA).l,d0
        and.w   d1,d0
        bne.s   .x
        move.w  (P2_BUF+$FF0DEE-R1_INI).l,d0
        move.w  (-$7216,a6),d1
        clr.b   d1
        sub.w   d1,d0
        cmpi.w  #-$500,d0
        blt.s   .x
        cmpi.w  #$500,d0
        bge.s   .x
        move.w  (P2_BUF+$FF0DEC-R1_INI).l,d2
        move.w  (-$7218,a6),d1
        clr.b   d1
        sub.w   d1,d2
        cmpi.w  #-$500,d2
        blt.s   .x
        cmpi.w  #$500,d2
        bge.s   .x
        asr.w   #5,d0
        addi.w  #$12E,d0
        move.w  d0,(a2)+
        move.w  (-$7FBE,a6),(a2)+
        addq.w  #1,(-$7FBE,a6)
        move.w  #$C34F,(a2)+
        asr.w   #5,d2
        addi.w  #$10E,d2
        move.w  d2,(a2)+
.x:     movem.l (sp)+,d0-d2
        rts

; mapa 10x10 na metade do jogador ativo (colunas da tela 25*metade+2..+11, linhas 17-26)
MapaCoop:
        movea.l (-$6FDC,a6),a0          ; origem do mapa como no original ($E8CA-$E8E2)
        move.w  (-$7218,a6),d0
        asr.w   #8,d0
        subq.w  #5,d0
        adda.w  d0,a0
        move.w  (-$7216,a6),d0
        asr.w   #8,d0
        subq.w  #5,d0
        asl.w   #5,d0
        adda.w  d0,a0
        lea     (-$43A,a6),a5
        move.w  (ATIVO).l,d4
        andi.w  #1,d4
        mulu.w  #25,d4
        addq.w  #2,d4                   ; tela da 1ª coluna
        moveq   #17,d7                  ; linha do plano
.lin:   movea.l a0,a1
        move.w  d4,d2
        moveq   #10-1,d6
.cel:   move.w  d2,d0                   ; tela -> coluna do plano
        subq.w  #5,d0
        bcc.s   .c1
        addi.w  #64,d0
.c1:    move.w  d7,d1
        lsl.w   #6,d1
        add.w   d1,d0
        add.w   d0,d0
        addi.w  #$C000,d0
        move.w  d0,d1
        andi.w  #$3FFF,d1
        ori.w   #$4000,d1
        swap    d1
        move.w  d0,d1
        rol.w   #2,d1
        andi.w  #3,d1
        move.l  d1,($C00004).l
        clr.w   d0
        move.b  (a1)+,d0
        clr.w   d3
        move.b  (a5,d0.w),d3
        move.w  a3,d0
        beq.s   .des
        cmpi.b  #$29,d3                 ; detector: inimigo nas classes $29-$2B e $65-$6B
        bcs.s   .des
        cmpi.b  #$2B,d3
        bls.s   .spr
        cmpi.b  #$65,d3
        bcs.s   .des
        cmpi.b  #$6B,d3
        bhi.s   .des
.spr:   move.w  d7,d0                   ; y = $10A + 8*linha, x = $EA + 8*coluna (como o original)
        subi.w  #17,d0
        lsl.w   #3,d0
        addi.w  #$10A,d0
        move.w  d0,(a2)+
        move.w  (-$7FBE,a6),(a2)+
        addq.w  #1,(-$7FBE,a6)
        move.w  d5,(a2)+
        moveq   #9,d0
        sub.w   d6,d0
        lsl.w   #3,d0
        addi.w  #$EA,d0
        move.w  d0,(a2)+
.des:   jsr     ($E238).l
        addi.w  #$E347,d3
        move.w  d3,($C00000).l
        addq.w  #1,d2
        dbra    d6,.cel
        adda.w  #$20,a0
        addq.w  #1,d7
        cmpi.w  #27,d7
        bcs.w   .lin
        rts

; --- avisos do painel ($1E0C2: HEALTH CONDITION LOW, FLOOR SECURED...) ---------
; O original escreve 4 linhas de 9 caracteres no plano B (linhas 20-23, colunas
; 2-10), que no co-op são o mapa do jogador 1. Pedido em teste: no co-op o
; texto some (o som do aviso, que vem depois do texto, continua).
AvisoTexto:
        tst.w   (COOP).l
        bne.s   .coop
        lea     ($1E04C).l,a0
        clr.w   d0
        jmp     ($1E20A).l
.coop:  lea     (36,a1),a1              ; pula o texto: a1 = lista de sons ($1E288)
        jmp     ($1E288).l

AvisoApaga:
        tst.w   (COOP).l
        bne.s   .x
        movea.l #$C00000,a4
        jmp     ($1E14E).l
.x:     rts

; --- faixa preta entre as duas metades (pedido em teste) -----------------------
; 2 px (colunas 199-200 da tela) do alto do céu ao pé da vista (linhas 40-119):
; sprites de prioridade alta com o tile FAIXA_T (pixels 3-4 na cor 15 da paleta 3,
; preta). O tile sai do banco da ficha do 2 (folga mínima medida: 2 tiles).
FAIXA_T         equ $7FF                ; VRAM $FFE0
FaixaTile:
        move.w  sr,-(sp)
        move.w  #$2700,sr
        move.l  #VCMD(FAIXA_T*32)|$40000000,($C00004).l
        moveq   #8-1,d0
.t:     move.l  #$000FF000,($C00000).l
        dbra    d0,.t
        move.w  (sp)+,sr
        rts

FaixaSprites:
        movea.l (-$7FC2,a6),a0
        move.w  #128+40,d1              ; y da tela + 128
        moveq   #10-1,d2                ; 10 sprites 1 x 1 (sprite mais alto usaria tiles seguidos)
.s:     move.w  d1,(a0)+
        move.w  (-$7FBE,a6),(a0)+
        addq.w  #1,(-$7FBE,a6)
        move.w  #$E000|FAIXA_T,(a0)+
        move.w  #128+196-40,(a0)+       ; núcleo Wide: X 128 = coluna 40 da tela
        addq.w  #8,d1
        dbra    d2,.s
        move.l  a0,(-$7FC2,a6)
        rts

; --- seleção e morte no co-op (decisão de design: seleção original em tela cheia,
; o jogo pausa para os dois). A lista de personagens ($FF28EC) é uma só: a que um
; jogador usa fica 0 e some da lista do outro.

; personagem indisponível na seleção: a do parceiro ganha "IN USE" na linha livre
; abaixo da descrição; as mortas seguem com o carimbo DECEASED do jogo
CarimboSel:
        tst.w   (COOP).l
        beq.s   .morta
        move.w  ($FF1030).l,d0          ; cursor
        cmp.w   (P2_BUF+R2_P2).l,d0     ; personagem do parceiro
        bne.s   .morta
        move.w  #$CCA0,d0               ; plano A, linha 25, coluna 16
        cmpi.w  #$E082,($FF2704).l
        beq.s   .d
        move.w  #$DCA0,d0               ; a outra ficha (o jogo alterna as duas)
.d:     lea     (TxtUso).l,a0
        jmp     ($C6AA4).l              ; texto na fonte dos menus
.morta: lea     ($CA0B2).l,a0           ; o que o gancho cobriu
        jmp     ($C6A1C).l
TxtUso: dc.b    "IN USE",0
        align 2

; depois da seleção do jogador 1: a do 2, com o controle 2
SelecaoInicio:
        tst.w   (COOP).l
        beq.s   .o
        lea     (LISTA).l,a0
        move.w  (-$6FD0,a6),d0
        clr.b   (a0,d0.w)               ; a do 1 sai da lista
        move.w  d0,-(sp)
.n:     addq.w  #1,d0                   ; cursor do 2 na próxima disponível
        cmpi.w  #5,d0
        bcs.s   .t
        moveq   #0,d0
.t:     tst.b   (a0,d0.w)
        beq.s   .n
        move.w  d0,(-$6FD0,a6)
        move.w  #1,(PAUSA2).l
        move.w  (sp),(P2_BUF+R2_P2).l   ; a do parceiro (o 1), para o CarimboSel
        movea.l #$13298,a1
        jsr     ($C6362).l
        clr.w   (PAUSA2).l
        move.w  (-$6FD0,a6),d0
        move.w  d0,(P2CHAR).l
        lea     (LISTA).l,a0
        clr.b   (a0,d0.w)
        move.w  (sp)+,(-$6FD0,a6)
        move.w  #1,(NOVO2).l
        clr.w   (FORA).l
        clr.w   (MORTE2).l
.o:     jsr     ($102C).l
        jmp     ($976).l

; inventário do andar montado ($13A2-$13D0), no lugar de clr -$6FCC / jsr $F2A (kit
; da personagem). No co-op cada jogador tem o próprio inventário, como o 1P original:
; no jogo novo o 2 parte do inventário vazio (o do 1 antes do kit) com a personagem
; dele; a cada parte cada um ganha o kit da sua personagem ($F2A com o 2 na RAM).
InvInicio:
        tst.w   (COOP).l
        beq.s   .so1
        tst.w   (NOVO2).l
        beq.s   .so1
        movem.l d0/a0-a1,-(sp)
        lea     ($FF1032).l,a0
        lea     (P2_BUF+R2_P2+2).l,a1
        move.w  #($FF10A2-$FF1032)/2-1,d0
.c:     move.w  (a0)+,(a1)+
        dbra    d0,.c
        move.w  (P2CHAR).l,(P2_BUF+R2_P2).l
        movem.l (sp)+,d0/a0-a1
.so1:   clr.w   (-$6FCC,a6)
        jsr     ($F2A).l                ; kit do 1
        tst.w   (COOP).l
        beq.s   .x
        clr.w   (NOVO2).l
        btst    #1,(FORA+1).l
        bne.s   .x                      ; o 2 está fora do jogo
        jsr     (TrocaJogador).l
        clr.w   (-$6FCC,a6)
        jsr     ($F2A).l                ; kit do 2
        jsr     (TrocaJogador).l
        move.w  #1,(HUD2_INIT).l        ; espaços do 2 redesenhados na vez dele
.x:     rts

; contagem da morte do jogador 2 (como $1742-$1784), na vez dele
MorteConta2:
        btst    #1,(FORA+1).l
        bne.s   .x
        tst.w   (MORTE2).l
        bne.s   .x
        cmpi.w  #1,(-$721C,a6)
        bhi.s   .x
        addq.w  #1,(-$721E,a6)
        cmpi.w  #1,(-$721E,a6)
        bne.s   .c
        move.w  #$FFF,(-$6F8E,a6)
.c:     cmpi.w  #30,(-$721E,a6)
        bcs.s   .x
        move.w  #1,(MORTE2).l
.x:     rts

; fim do quadro: morte do 2 pendente roda a sequência original com ele na RAM;
; jogador 1 fora do jogo não morre de novo
MorteVerifica:
        tst.w   (COOP).l
        beq.s   .orig
        tst.w   (MORTE2).l
        beq.s   .p1
        jsr     (TrocaJogador).l
        move.w  #1,(PAUSA2).l           ; a seleção lê o controle 2
        jmp     ($1788).l
.p1:    btst    #0,(FORA+1).l
        beq.s   .orig
        jmp     ($1442).l
.orig:  cmpi.w  #1,(-$721C,a6)
        bhi.s   .vivo
        jmp     ($174A).l
.vivo:  jmp     ($177E).l

; sem personagem disponível: no co-op só esse jogador sai; game over com os dois fora
MorteLista:
        lea     (LISTA).l,a0
        move.b  (a0)+,d0
        or.b    (a0)+,d0
        or.b    (a0)+,d0
        or.b    (a0)+,d0
        or.b    (a0)+,d0
        beq.s   .nenhuma
        tst.w   (COOP).l
        beq.s   .seg
        lea     (LISTA).l,a0            ; cursor da seleção na próxima disponível
        move.w  (-$6FD0,a6),d0
.n:     addq.w  #1,d0
        cmpi.w  #5,d0
        bcs.s   .t
        moveq   #0,d0
.t:     tst.b   (a0,d0.w)
        beq.s   .n
        move.w  d0,(-$6FD0,a6)
.seg:   jmp     ($17D8).l
.nenhuma:
        tst.w   (COOP).l
        beq.s   .gameover
        moveq   #1,d1
        btst    #0,(ATIVO+1).l
        beq.s   .s
        moveq   #2,d1
.s:     or.w    d1,(FORA).l
        bsr.s   .volta
        cmpi.w  #3,(FORA).l
        beq.s   .gameover
        jmp     ($1442).l
.gameover:
        jmp     ($19D8).l
.volta: clr.w   (PAUSA2).l
        tst.w   (MORTE2).l
        beq.s   .v
        clr.w   (MORTE2).l
        jsr     (TrocaJogador).l
.v:     rts

; fim da sequência de morte: a personagem nova sai da lista; o 2 volta ao buffer
MorteFim:
        clr.w   (-$56EA,a6)
        tst.w   (COOP).l
        beq.s   .x
        lea     (LISTA).l,a0
        move.w  (-$6FD0,a6),d0
        clr.b   (a0,d0.w)
        bsr.s   MorteLista.volta
        bsr.s   PainelRefaz
.x:     jmp     ($1442).l

; a sequência de morte recarrega a tela (o painel volta ao desenho de 320 e a
; seleção pisou nos tiles dos espaços e das armas): a coluna 59 do plano B, que
; marca as linhas já convertidas, é zerada para o PainelCoop refazer tudo, e os
; espaços e a arma do jogador 1 são redesenhados (os do 2 vêm de HUD2_INIT)
PainelRefaz:
        movem.l d0-d7/a0-a5,-(sp)
        lea     ($2CC8).l,a0            ; ficha do 1 de volta ao painel (a do 2 pode ter ficado)
        move.w  (-$6FD0,a6),d0
        lsl.w   #2,d0
        movea.l (a0,d0.w),a0
        move.w  #$80A0,d0
        move.w  #$C830,d1
        move.w  #$30,d2
        move.w  #$E000,d3
        jsr     ($1F72).l
        movem.l (sp)+,d0-d7/a0-a5
        movem.l d0-d1/a0-a1,-(sp)
        lea     ($C00000).l,a1
        move.w  sr,-(sp)
        move.w  #$2700,sr
        move.w  #$8F80,(4,a1)
        move.l  #VCMD(PB(0,59))|$40000000,(4,a1)
        moveq   #28-1,d0
.z:     move.w  #0,(a1)
        dbra    d0,.z
        move.w  #$8F02,(4,a1)
        move.w  (sp)+,sr
        jsr     ($10A56).l
        moveq   #0,d0
        move.b  (-$6FB0,a6),d0
        bmi.s   .x
        jsr     ($11C76).l
.x:     move.w  #1,(HUD2_INIT).l
        movem.l (sp)+,d0-d1/a0-a1
        rts

; Z = 0 se o jogador na RAM ainda joga (co-op), <> 0 se saiu (sem personagens)
ForaAtivo:
        move.l  d0,-(sp)
        moveq   #0,d0
        tst.w   (COOP).l
        beq.s   .x
        move.w  (ATIVO).l,d0
        andi.w  #1,d0
        addq.w  #1,d0                   ; bit 0 ou bit 1
        and.w   (FORA).l,d0
.x:     movem.l (sp)+,d0                ; movem não mexe nas flags
        rts

; metade d0 de quem saiu do jogo: fundo preto e GAME OVER no framebuffer
; (cada coluna de tile = 4 colunas x 80 linhas, 320 bytes seguidos)
GameOver:
        movem.l d0-d7/a0-a2,-(sp)
        moveq   #-1,d1                  ; cor 15 da paleta 0 = preto opaco (a 0 deixa ver o céu)
        tst.w   d0
        bne.s   .m2
        lea     (FB_A).l,a0
        move.w  #25*80-1,d7
.c0:    move.l  d1,(a0)+
        dbra    d7,.c0
        moveq   #0,d5
        bra.s   .texto
.m2:    lea     (FB_A+25*320).l,a0
        move.w  #7*80-1,d7
.c1:    move.l  d1,(a0)+
        dbra    d7,.c1
        lea     (FB_B).l,a0
        move.w  #18*80-1,d7
.c2:    move.l  d1,(a0)+
        dbra    d7,.c2
        moveq   #100,d5
.texto: addi.w  #23,d5                  ; 9 letras de 6 colunas centradas em 100
        lea     (.gameover,pc),a1
        moveq   #33,d4
        bsr.s   .frase
        movem.l (sp)+,d0-d7/a0-a2
        rts
; a1 = frase (índices na fonte, $FF no fim), d5 = 1ª coluna, d4 = linha de cima
.frase: move.w  d4,-(sp)
.letra: moveq   #0,d0
        move.b  (a1)+,d0
        bmi.s   .fimf
        lea     (.fonte,pc),a2
        mulu.w  #7,d0
        adda.w  d0,a2
        moveq   #0,d6                   ; coluna da letra (bit 4 -> 0)
.col:   move.w  d5,d0
        bsr.s   .endcol
        move.w  (sp),d0
        lsl.w   #2,d0
        adda.w  d0,a0                   ; linha de cima
        moveq   #4,d3
        sub.w   d6,d3
        moveq   #7-1,d4
.lin:   move.b  (a2,d4.w),d2
        btst    d3,d2
        beq.s   .vazio
        move.w  d4,d2                   ; linha 2*d4 (de cima para baixo)
        lsl.w   #3,d2
        move.b  #$CC,(a0,d2.w)          ; cor 12 da paleta 0 (clara)
        move.b  #$CC,(4,a0,d2.w)
.vazio: dbra    d4,.lin
        addq.w  #1,d5
        addq.w  #1,d6
        cmpi.w  #5,d6
        bcs.s   .col
        addq.w  #1,d5                   ; espaço entre letras
        bra.s   .letra
.fimf:  move.w  (sp)+,d4
        rts
; d0 = coluna absoluta (0-199) -> a0 = linha 0 dela no framebuffer
.endcol:
        cmpi.w  #128,d0
        bcs.s   .ea
        subi.w  #128,d0
        lea     (FB_B).l,a0
        bra.s   .eb
.ea:    lea     (FB_A).l,a0
.eb:    move.w  d0,d1
        andi.w  #3,d1
        adda.w  d1,a0
        lsr.w   #2,d0
        mulu.w  #320,d0
        adda.l  d0,a0
        rts
.gameover:
        dc.b    0,1,2,3,7,4,5,3,6,$FF   ; G A M E _ O V E R
.espera1:
        dc.b    8,1,9,10,9,11,0,7,12,4,6,$FF    ; WAITING FOR
.espera2:
        dc.b    13,1,6,10,11,3,6,$FF    ; PARTNER
        align 2
.fonte: dc.b    %01110,%10001,%10000,%10111,%10001,%10001,%01110   ; G
        dc.b    %01110,%10001,%10001,%11111,%10001,%10001,%10001   ; A
        dc.b    %10001,%11011,%10101,%10101,%10001,%10001,%10001   ; M
        dc.b    %11111,%10000,%10000,%11110,%10000,%10000,%11111   ; E
        dc.b    %01110,%10001,%10001,%10001,%10001,%10001,%01110   ; O
        dc.b    %10001,%10001,%10001,%10001,%10001,%01010,%00100   ; V
        dc.b    %11110,%10001,%10001,%11110,%10100,%10010,%10001   ; R
        dc.b    0,0,0,0,0,0,0                                      ; espaço
        dc.b    %10001,%10001,%10001,%10101,%10101,%11011,%10001   ; W (8)
        dc.b    %01110,%00100,%00100,%00100,%00100,%00100,%01110   ; I
        dc.b    %11111,%00100,%00100,%00100,%00100,%00100,%00100   ; T
        dc.b    %10001,%11001,%10101,%10011,%10001,%10001,%10001   ; N
        dc.b    %11111,%10000,%10000,%11110,%10000,%10000,%10000   ; F (12)
        dc.b    %11110,%10001,%10001,%11110,%10000,%10000,%10000   ; P
        align 2

; --- saídas: o andar só muda com os dois na saída (decisão de design: quem chega
; primeiro para e espera). O mapa ($FF1024/$FF1028) é um só, então elevador, escada
; e célula de saída seguram quem chegou primeiro até o parceiro chegar à mesma.

CelulaEscada:
        move.w  (-$6E92,a6),(ELEV_SALVO).l
        cmpi.b  #$12,d3
        bcc.s   .seg
        rts
.seg:   jmp     ($B4EC).l

AndarSobe:
        tst.w   (COOP).l
        beq.s   .orig
        move.l  d0,-(sp)
        moveq   #1,d0
        bsr.s   Espera
        movem.l (sp)+,d0                ; movem não mexe nas flags
        bne.s   Segura
        pea     (PuxaParceiro).l        ; depois da troca do mapa, o parceiro vem junto
.orig:  movem.l d0-d1/a0-a1,-(sp)
        cmpi.w  #2,(-$58E4,a6)
        jmp     ($B7F6).l
AndarDesce:
        tst.w   (COOP).l
        beq.s   .orig
        move.l  d0,-(sp)
        moveq   #2,d0
        bsr.s   Espera
        movem.l (sp)+,d0
        bne.s   Segura
        pea     (PuxaParceiro).l
.orig:  movem.l d0-d1/a0-a1,-(sp)
        cmpi.w  #2,(-$58E4,a6)
        jmp     ($B86C).l
; o primeiro a chegar fica no ponto da troca: a altura volta à de antes do passo
Segura: move.w  (ELEV_SALVO).l,(-$6E92,a6)
        rts

SaidaAndar:
        tst.w   (COOP).l
        beq.s   .vai
        move.l  d0,-(sp)
        moveq   #3,d0
        bsr.s   Espera
        movem.l (sp)+,d0
        bne.s   .x
.vai:   move.w  #1,(-$58DE,a6)
.x:     rts

; d0 = saída. Z = 1: segue (1P, parceiro fora do jogo ou já esperando nesta saída);
; Z = 0: este jogador espera (fica marcado por 3 passos, renovados a cada tentativa)
Espera:
        tst.w   (COOP).l
        beq.s   .segue
        movem.l d1-d2/a0,-(sp)
        move.w  (ATIVO).l,d1
        andi.w  #1,d1                   ; eu
        moveq   #1,d2
        sub.w   d1,d2                   ; o parceiro
        btst    d2,(FORA+1).l
        bne.s   .vai
        lea     (ESP_DIR).l,a0
        add.w   d2,d2
        cmp.w   (a0,d2.w),d0
        bne.s   .espera
        move.w  (INI_PASSOS).l,d1
        sub.w   (ESP_T-ESP_DIR,a0,d2.w),d1
        cmpi.w  #3,d1
        bhi.s   .espera
.vai:   clr.l   (ESP_DIR).l
        movem.l (sp)+,d1-d2/a0
.segue: ori     #4,ccr                  ; Z = 1
        rts
.espera:
        move.w  (ATIVO).l,d1
        andi.w  #1,d1
        add.w   d1,d1
        move.w  d0,(a0,d1.w)
        move.w  (INI_PASSOS).l,(ESP_T-ESP_DIR,a0,d1.w)
        movem.l (sp)+,d1-d2/a0
        andi    #~4,ccr                 ; Z = 0
        rts

; o parceiro (sempre em P2_BUF) vai para a posição e a altura de quem passou
PuxaParceiro:
        tst.w   (COOP).l
        beq.s   .x
        move.l  d0,-(sp)
        move.w  (-$7214,a6),d0
        move.w  d0,(P2_BUF+$FF0DEC-R1_INI).l
        move.w  d0,(P2_BUF+P2_OBJ_OFS+$20).l
        move.w  (-$7212,a6),d0
        move.w  d0,(P2_BUF+$FF0DEE-R1_INI).l
        move.w  d0,(P2_BUF+P2_OBJ_OFS+$22).l
        move.l  ($FF116E).l,(P2_BUF+P2_OBJ_OFS-6).l
        move.w  ($FF1172).l,(P2_BUF+P2_OBJ_OFS-2).l
        move.l  (sp)+,d0
.x:     rts

; metade d0: "WAITING FOR / PARTNER" por cima da vista se o jogador dela espera
AvisoEspera:
        ifndef  SEM_LIMPO
        jsr     (LimpoMetade).l         ; FLOOR CLEAR / GO TO EXIT (limpo.asm)
        endif
        movem.l d0-d2/a0,-(sp)
        lea     (ESP_DIR).l,a0
        move.w  d0,d1
        add.w   d1,d1
        tst.w   (a0,d1.w)
        beq.s   .x
        move.w  (INI_PASSOS).l,d2
        sub.w   (ESP_T-ESP_DIR,a0,d1.w),d2
        cmpi.w  #3,d2
        bhi.s   .x
        movem.l d2-d7/a1-a2,-(sp)
        mulu.w  #100,d0
        move.w  d0,-(sp)
        move.w  d0,d5
        addi.w  #17,d5                  ; 11 letras centradas
        moveq   #24,d4
        lea     (GameOver.espera1,pc),a1
        bsr.w   GameOver.frase
        move.w  (sp)+,d5
        addi.w  #29,d5                  ; 7 letras
        moveq   #42,d4
        lea     (GameOver.espera2,pc),a1
        bsr.w   GameOver.frase
        movem.l (sp)+,d2-d7/a1-a2
.x:     movem.l (sp)+,d0-d2/a0
        rts

; --- ficha do jogador 2 -------------------------------------------------------
; A ficha ($2CC8[personagem]: n, desvio dos tiles, largura 16, altura 12, mapa,
; tiles crus) vai em $405 e no plano B linha 16, coluna 24; o corte do co-op mostra
; as colunas 0-11. A do 2 usa as mesmas células na metade dele (tela 38-49) e tiles
; tirados de um banco: as sobras livres da VRAM (PoolFicha) e, depois, os tiles da
; ficha do 1 que não aparecem no corte. Chamada na vez do 2, depois do PainelCoop.
FichaP2:
        movem.l d0-d7/a0-a5,-(sp)
        bsr.w   FaixaTile
        move.w  sr,-(sp)
        move.w  #$2700,sr
        lea     ($2CC8).l,a1
        move.w  (P2_BUF+R2_P2).l,d0     ; personagem do 1 (no buffer)
        bsr.w   .img
        movea.l a0,a3
        move.w  (-$6FD0,a6),d0
        bsr.w   .img
        movea.l a0,a2
        lea     (CARD_MASC).l,a4        ; tiles do 1 visíveis no corte
        moveq   #176/4-1,d0
.z1:    clr.l   (a4)+
        dbra    d0,.z1
        lea     (CARD_MASC).l,a4
        lea     (8,a3),a0
        moveq   #12-1,d7
.mr:    moveq   #12-1,d6
.mc:    move.w  (a0)+,d0
        andi.w  #$7FF,d0
        st      (a4,d0.w)
        dbra    d6,.mc
        addq.l  #8,a0
        dbra    d7,.mr
        lea     (CARD_SLOT).l,a5
        move.w  #172/2-1,d0
.z2:    clr.l   (a5)+
        dbra    d0,.z2
        lea     (CARD_SLOT).l,a5
        move.l  #PoolFicha,(POOL_P).l
        clr.w   (POOL_N).l
        clr.w   (POOL_J).l
        lea     (8,a2),a1               ; mapa do 2
        movea.l a2,a3
        adda.w  (2,a2),a3               ; tiles do 2
        lea     ($C00000).l,a2
        moveq   #0,d7                   ; linha da imagem
.lin:   moveq   #0,d6
.cel:   move.w  (a1)+,d2
        andi.w  #$7FF,d2
        move.w  d2,d3
        add.w   d3,d3
        move.w  (a5,d3.w),d0
        bne.s   .tem
        bsr.w   .prox
        tst.w   d0
        beq.s   .seg
        move.w  d0,(a5,d3.w)
        move.w  d0,d1                   ; tile: VRAM d0*32
        lsl.w   #5,d1
        bsr.w   .end
        move.w  d2,d1
        lsl.w   #5,d1
        lea     (a3,d1.w),a0
        moveq   #8-1,d1
.up:    move.l  (a0)+,(a2)
        dbra    d1,.up
        move.w  (a5,d3.w),d0
.tem:   move.w  d7,d1                   ; célula: linha 16+r, coluna do plano 33+c
        addi.w  #16,d1
        lsl.w   #6,d1
        add.w   d6,d1
        addi.w  #33,d1
        add.w   d1,d1
        addi.w  #$C000,d1
        move.w  d0,-(sp)
        bsr.w   .end
        move.w  (sp)+,d0
        ori.w   #$E000,d0
        move.w  d0,(a2)
.seg:   addq.w  #1,d6
        cmpi.w  #12,d6
        bcs.s   .cel
        addq.l  #8,a1
        addq.w  #1,d7
        cmpi.w  #12,d7
        bcs.s   .lin
        move.w  (sp)+,sr
        movem.l (sp)+,d0-d7/a0-a5
        rts
; d0 = personagem -> a0 = imagem da ficha
.img:   cmpi.w  #4,d0
        bls.s   .i1
        moveq   #0,d0
.i1:    lsl.w   #2,d0
        movea.l (a1,d0.w),a0
        rts
; d1 = endereço na VRAM -> comando de escrita
.end:   move.w  d1,d0
        andi.w  #$3FFF,d0
        ori.w   #$4000,d0
        swap    d0
        move.w  d1,d0
        rol.w   #2,d0
        andi.w  #3,d0
        move.l  d0,(4,a2)
        rts
; próximo tile livre do banco em d0 (0 = acabou)
.prox:  tst.w   (POOL_N).l
        beq.s   .par
        move.w  (POOL_T).l,d0
        addq.w  #1,(POOL_T).l
        subq.w  #1,(POOL_N).l
        rts
.par:   movea.l (POOL_P).l,a0
        move.w  (a0)+,d0
        beq.s   .din
        move.w  d0,(POOL_T).l
        move.w  (a0)+,(POOL_N).l
        move.l  a0,(POOL_P).l
        bra.s   .prox
.din:   move.w  (POOL_J).l,d0
.dl:    cmpi.w  #171,d0
        bcc.s   .fim
        tst.b   (a4,d0.w)
        beq.s   .livre
        addq.w  #1,d0
        bra.s   .dl
.livre: move.w  d0,d1
        addq.w  #1,d1
        move.w  d1,(POOL_J).l
        addi.w  #$405,d0
        rts
.fim:   moveq   #0,d0
        rts

; sobras da VRAM sem uso no co-op (início, quantidade)
PoolFicha:
        dc.w    $7EC,4                  ; $F780: depois dos espaços do 2
        dc.w    $5B1,15                 ; $B380: depois da arma do 2
        dc.w    $5E1,31                 ; $BC20 (hscroll de tela inteira usa só $BC00)
        dc.w    $563,16                 ; $AC60
        dc.w    $670,16                 ; $CE00
        dc.w    $6F8,8                  ; $DF00
        dc.w    $7F7,8                  ; $FEE0 ($FFE0 é a faixa entre as metades)
        dc.w    0

; --- céu por metade (decisão de design: gira em degraus de 8 px) -------------
; O plano A é um só e o hscroll rola a tela inteira; no co-op ele fica parado e
; cada metade copia do panorama (128 colunas x 16 linhas em (-$58E2), uma palavra
; por coluna, linhas a cada $100) as suas 25 colunas pelo ângulo do seu jogador.
; Coluna c da metade = panorama ((2*ângulo + 44) / 8 + c): o centro da metade vê
; o mesmo ponto que o centro da tela no 1P.
CeuTopo:
        tst.w   (COOP).l
        bne.s   .coop
        move.w  (-$71FC,a6),d2
        neg.w   d2
        jmp     ($1476).l
.coop:  move.w  sr,-(sp)
        move.w  #$2700,sr
        move.l  #$7C000002,($C00004).l  ; hscroll do plano A = 0
        move.w  #0,($C00000).l
        moveq   #0,d4
        move.w  (-$71FC,a6),d0
        bsr.s   .metade
        moveq   #1,d4
        move.w  (P2_BUF+$FF0E04-R1_INI).l,d0
        bsr.s   .metade
        move.w  (sp)+,sr
        movea.l #$C00000,a4             ; o original chega lá com A4 = porta do VDP ($147C)
        jmp     ($15E8).l               ; segue o original: VSRAM (altura e inclinação)
; d0 = ângulo, d4 = metade
.metade:
        add.w   d0,d0
        addi.w  #44,d0
        lsr.w   #3,d0
        andi.w  #127,d0                 ; 1ª coluna do panorama
        lea     (CEU_ULT).l,a1
        adda.w  d4,a1
        adda.w  d4,a1
        cmp.w   (a1),d0
        beq.s   .x
        move.w  d0,(a1)
        movem.l d0-d7/a0-a4,-(sp)
        lea     ($C00000).l,a4
        move.w  #$8F80,(4,a4)           ; auto-incremento de uma linha: escreve colunas
        move.w  d0,d5
        mulu.w  #25,d4
        move.w  d4,d6                   ; tela da 1ª coluna
        moveq   #25-1,d7
.col:   movea.l (-$58E2,a6),a0
        move.w  d5,d0
        add.w   d0,d0
        adda.w  d0,a0
        move.w  d6,d0                   ; tela -> coluna do plano A (como o B: tela 0 = coluna 59)
        subq.w  #5,d0
        andi.w  #63,d0
        add.w   d0,d0
        addi.w  #$E000,d0
        move.w  d0,d1
        andi.w  #$3FFF,d1
        ori.w   #$4000,d1
        swap    d1
        move.w  d0,d1
        rol.w   #2,d1
        andi.w  #3,d1
        move.l  d1,(4,a4)
        moveq   #16-1,d2
.lin:   move.w  (a0),(a4)
        lea     ($100,a0),a0
        dbra    d2,.lin
        addq.w  #1,d5
        andi.w  #127,d5
        addq.w  #1,d6
        dbra    d7,.col
        move.w  #$8F02,(4,a4)
        movem.l (sp)+,d0-d7/a0-a4
.x:     rts

; --- painel por metade (desenho combinado, correct.png) ----------------------
; Lê o painel largo do passo 2 (plano B, telas 0-49 = colunas 59-63 e 0-44) e
; regrava as linhas 0-4 e 15-27 com duas metades de 25 colunas:
;  em cima: caixas 60 e 99 empilhadas (4) + painel das telas 16-36 (janela, arma, colete);
;  embaixo: mapa (telas 16-27) + começo da ficha (telas 28-40).
; Chamado pela MapaVista quando o jogo redesenhou o painel (sr = $2700, a1 = VDP).
PainelCoop:
        movem.l d0-d4/a0-a3,-(sp)
        moveq   #19,d3                  ; caixas: linhas 19-21, telas 1-4 (60) e 45-48 (99)
.bx:    bsr.w   .le
        bne.s   .bxp                    ; linha já convertida: fica a cópia anterior
        move.w  d3,d0
        subi.w  #19,d0
        lsl.w   #3,d0
        lea     (PC_BOX).l,a3
        adda.w  d0,a3
        lea     (PC_BUF+2).l,a0
        move.l  (a0)+,(a3)
        move.l  (a0),(4,a3)
        lea     (PC_BUF+45*2).l,a0
        move.l  (a0)+,(24,a3)
        move.l  (a0),(28,a3)
.bxp:   addq.w  #1,d3
        cmpi.w  #22,d3
        bcs.s   .bx
        moveq   #0,d3                   ; linhas 0-4
.top:   bsr.w   .le
        bne.s   .topp
        lea     (PC_OUT).l,a2
        move.w  d3,d0
        add.w   d0,d0
        lea     (.tabbox,pc),a0
        move.w  (a0,d0.w),d0
        moveq   #1,d4
.th:    lea     (PC_BOX).l,a0
        adda.w  d0,a0
        move.l  (a0)+,(a2)+
        move.l  (a0),(a2)+
        lea     (PC_BUF+16*2).l,a0
        moveq   #21-1,d2
.t1:    move.w  (a0)+,(a2)+
        dbra    d2,.t1
        dbra    d4,.th
        bsr.w   .grava
.topp:  addq.w  #1,d3
        cmpi.w  #5,d3
        bcs.s   .top
        moveq   #15,d3                  ; linhas 15-27
.bot:   bsr.w   .le
        bne.s   .botp
        lea     (PC_OUT).l,a2
        moveq   #1,d4
.bh:    lea     (PC_BUF+16*2).l,a0
        moveq   #12-1,d2
.b1:    move.w  (a0)+,(a2)+
        dbra    d2,.b1
        lea     (PC_BUF+28*2).l,a0
        moveq   #13-1,d2
.b2:    move.w  (a0)+,(a2)+
        dbra    d2,.b2
        dbra    d4,.bh
        bsr.w   .grava
.botp:  addq.w  #1,d3
        cmpi.w  #28,d3
        bcs.s   .bot
        moveq   #-1,d0                  ; o mapa de cada um se redesenha na sua metade
        move.l  d0,($FF0E16).l
        move.l  d0,(P2_BUF+$FF0E16-R1_INI).l
        move.w  #1,(HUD2_INIT).l
        move.l  #-1,(CEU_ULT).l         ; o céu também se refaz
        move.l  #-1,(VID_ULT).l         ; e a vida dos dois na caixa 99
        move.l  #VCMD(PB(3,21))|$40000000,(4,a1)    ; caixa 99 da metade 2: tiles do jogador 2
        move.w  #$E000|VIDA_T2,(a1)
        move.w  #$E000|VIDA_T2+1,(a1)
        movem.l (sp)+,d0-d4/a0-a3
        rts
.tabbox: dc.w   0,8,24,32,40            ; 60 (borda de cima, número), 99 (cima, número, baixo)
; d3 = linha -> PC_BUF
.le:    lea     (PC_BUF).l,a0
        moveq   #0,d2
        bsr.s   .ender
        move.l  d1,(4,a1)
        moveq   #5-1,d2
.l1:    move.w  (a1),(a0)+
        dbra    d2,.l1
        moveq   #1,d2
        bsr.s   .ender
        move.l  d1,(4,a1)
        moveq   #45-1,d2
.l2:    move.w  (a1),(a0)+
        dbra    d2,.l2
        tst.w   (PC_BUF).l              ; Z = tela 0 vazia = linha ainda no layout largo
        rts
; PC_OUT -> linha d3
.grava: lea     (PC_OUT).l,a0
        moveq   #0,d2
        bsr.s   .ender
        ori.l   #$40000000,d1
        move.l  d1,(4,a1)
        moveq   #5-1,d2
.g1:    move.w  (a0)+,(a1)
        dbra    d2,.g1
        moveq   #1,d2
        bsr.s   .ender
        ori.l   #$40000000,d1
        move.l  d1,(4,a1)
        moveq   #45-1,d2
.g2:    move.w  (a0)+,(a1)
        dbra    d2,.g2
        rts
; d2 = 0: coluna 59 da linha d3; 1: coluna 0 -> d1 = comando de leitura
.ender: move.w  d3,d0
        lsl.w   #7,d0
        addi.w  #$C000,d0
        tst.w   d2
        bne.s   .e0
        addi.w  #59*2,d0
.e0:    move.w  d0,d1
        andi.w  #$3FFF,d1
        swap    d1
        move.w  d0,d1
        rol.w   #2,d1
        andi.w  #3,d1
        rts

        fimnovo
