; ---------------------------------------------------------------------------
; Passo 2: widescreen (núcleo Genesis Plus GX Wide, 400 px).
;
; A vista 3D original tem 128 colunas de 2 px (256 px), centro na coluna 64 e
; campo de 90°. Aqui ela passa a ter VIS_N colunas (200 = 400 px) com centro
; VIS_C e a mesma distância focal: mais campo de visão (~115°), não esticada.
; Largura, centro e onde a vista fica no framebuffer são variáveis de RAM
; (VIS_*), para o co-op do passo 3 desenhar duas vistas de 100 colunas.
;
; O framebuffer cresce de 32 para 50 colunas de tile (16 KB). Não há 16 KB
; contíguos livres: as colunas de 0 a 127 ficam no lugar original (FB_A) e as de
; 128 a 199 num bloco novo (FB_B). Todo passo de uma coluna de tile para a
; seguinte confere se saiu do fim de FB_A.
;
; Projeção: o jogo projeta coluna = x*64/z + 64 e recorta nos planos x = ±z
; (45°). Aqui x é calculado já escalado por 64/VIS_C (seno e cosseno escalados),
; e assim o recorte do jogo cai em x = ±z*VIS_C/64; a coluna sai de
; q*VIS_C/64 + VIS_C, onde q é a conta original.
; Detalhes e endereços: NOTAS.md ("Widescreen").
; ---------------------------------------------------------------------------

FB_A            equ $FF3926             ; framebuffer original: colunas 0-127 (32 colunas de tile)
FB_A_FIM        equ $FF6126
FB_B            equ $FFC700             ; colunas 128-199 (18 colunas de tile, 5760 bytes)
ZBUF            equ $FFDD80             ; altura desenhada por coluna (200 palavras); era $FF6126
VRAM_B1         equ $D000               ; colunas de tile 32-43 (120 tiles)
VRAM_B2         equ $F000               ; colunas de tile 44-49 (60 tiles)
FUNDO_COL       equ $FF6226             ; duas colunas de fundo (chão/teto), 80 bytes cada

VIS_C           equ $FFFF10             ; w: centro da vista (colunas)
VIS_N           equ $FFFF12             ; w: colunas da vista
VIS_ULT         equ $FFFF14             ; w: VIS_N - 1
VIS_DMAC        equ $FFFF16             ; w: a partir desta coluna espera o DMA da 2ª parte
VIS_COL0        equ $FFFF18             ; w: coluna absoluta (no framebuffer) da coluna 0 da vista
VIS_Z           equ $FFFF1A             ; l: z-buffer da coluna 0 da vista
VIS_TAB         equ $FFFF1E             ; l: tabela de ângulos (VIS_N + 1 palavras)
VIS_S00         equ $FFFF22             ; w: $FF0E00 * 64 / VIS_C
VIS_S02         equ $FFFF24             ; w: $FF0E02 * 64 / VIS_C
WIDE_DMA        equ $FFFF26             ; w: <> 0 = o jogo já desenhou largo (liga no 1º quadro, desliga no boot)
CONT_D5         equ $FFFF2A             ; w: tiles do contador de inimigos (0 = nenhum ainda)
CONT_D6         equ $FFFF2C
JOG_VB          equ $FFFF2E             ; w: VB_CONT no último quadro do jogador
JOG_ACC         equ $FFFF30             ; w: acumulador do ritmo (VBlanks * JOG_RITMO)
JOG_PEND        equ $FFFF32             ; w: botões apertados em quadros sem passo
JOG_PASSOS      equ $FFFF34             ; w: passos do jogador dados (para os testes)
JOG_SALVA       equ $FFFF36             ; w: PAD_ANT guardado
JOG_UM          equ $FFFF38             ; w: <> 0 = 1 passo por quadro, como o original (só testes)
SPR_CONT        equ $FFFF3A             ; w: sprites que passaram do corte da direita (só testes)
JOG_RITMO       equ 28                  ; passos do jogador por segundo (como a 500% no original)
JOG_LENTO       equ 4                   ; quadro com mais VBlanks que isso: 1 passo, sem recuperar
JOG_MAX         equ 3                   ; teto de passos por quadro
DMA_LARGO       equ $FFFF28             ; w: WIDE_DMA copiado na parte 1 (a parte 2 segue a mesma)

TRIG0           equ $FF0E00             ; seno/cosseno do jogador (±256)
TRIG2           equ $FF0E02

; DMA de RAM para VRAM (A0 = $C00004), tudo constante
dmac    macro   origem,destino,bytes
        move.w  #$9300|(((bytes)/2)&$FF),(a0)
        move.w  #$9400|((((bytes)/2)>>8)&$FF),(a0)
        move.w  #$9500|(((origem)>>1)&$FF),(a0)
        move.w  #$9600|(((origem)>>9)&$FF),(a0)
        move.w  #$9700|(((origem)>>17)&$7F),(a0)
        move.w  #$4000|((destino)&$3FFF),(a0)
        move.w  #$0080|(((destino)>>14)&3),(a0)
        endm

        ; --- desenho: parâmetros a cada quadro ----------------------------
        hook    $16CE, DesenhoWide, 6           ; jsr $B9A6

        ; --- raios ---------------------------------------------------------
        hook    $BB04, RaioAngulo, 8            ; lea ($9124,PC),A0 / adda D0,A0 x2
        hook    $BB2C, RaioAngulo, 8
        hook    $BB1E, RaioLimite, 6            ; cmpi.w #$80,(-$718C,A6)
        hook    $BB46, RaioLimite, 6

        ; --- projeção das paredes -----------------------------------------
        hook    $C9D6, CameraX1, 14             ; x = dy*S00 - dx*S02 (era sem escala)
        hook    $CA2A, CameraX2, 14
        hook    $CA86, ProjA2, 8                ; addi.w #$40,D1 / move.w D1,($E,A2)
        hook    $CB1A, ProjA2, 8
        hook    $CAB4, ProjA3, 8                ; addi.w #$40,D1 / move.w D1,($E,A3)
        hook    $CBDE, ProjA3, 8
        hook    $CB32, RecorteDir, 6            ; move.w #$7F,($E,A3)
        hook    $CC7A, RecorteDir, 6

        ; --- trechos de parede: limites, endereço, passo de coluna ---------
        hookjmp $CCDC, Limites1, 42
        hookjmp $D5F4, Limites2, 42
        hookjmp $CD26, Coluna1, 56
        hookjmp $D622, Coluna2, 68
        hook    $CF20, PassoCol, 8              ; move.w #3,D0 / adda.w #$13C,A0
        hook    $D48A, PassoCol, 8
        hook    $D730, PassoCol, 8

        ; --- z-buffer e colunas vazias ---------------------------------------
        hookjmp $B9F6, LimpaZ, 46
        hookjmp $7F92, Preenche, 8

        ; --- objetos (inimigos, tiros, marcas): projeção e desenho ------------
        hook    $132FC, ProjObj, 10             ; addi.w #$40,D6 / move.l #$10000,D5
        hook    $11392, ProjObj, 10
        hook    $16840, ProjMira, 8             ; addi.w #$40,D6 / sub.w D2,D6 / move.w D5,D4
        hook    $12EF2, ColunaMira, 8           ; addi.w #$40,D2 / bsr $167B0
        ; as outras armas acham o alvo do mesmo jeito (12/12/2026: só a handgun estava
        ; aqui e as outras miravam a coluna 64, à esquerda do centro da vista larga)
        hook    $11DF6, ColunaMira, 8
        hook    $12574, ColunaMira, 8
        hook    $1271E, ColunaMira, 8
        hook    $1294E, ColunaMira, 8
        hook    $12D2A, ColunaMira, 8
        hook    $12F96, ColunaMira, 8
        hook    $1307A, ColunaMira, 8
        hook    $1311C, ColunaMira, 8
        hookjmp $EDAC, SprLimite, 8             ; cmpi.w #$80,D1 / blt $EDB4 / rts
        hook    $EDFC, SprZ, 6                  ; addi.l #$FF6126,D3
        hookjmp $EE5E, SprEndereco, 34
        hook    $EE96, SprEsq, 14               ; lea fb-4,A0 / adda D2,A0 / move.l #$FF6126,(-$6F66,A6)
        hook    $EFF0, SprEsq2, 12              ; lea fb-4,A0 / move.l #$FF6126,(-$6F66,A6)
        hookjmp $EEBC, SprDir1, 12              ; cmpi.w #$7F,D6 / bls $EEC8 / move.w #$7F,D7 / sub.w D1,D7
        hookjmp $F00A, SprDir2, 12              ; idem, volta em $F016
        hook    $EF32, PassoSpr, 6              ; adda.w #$13C,A0 / moveq #4,D3
        hook    $EFB0, PassoSpr, 6
        hook    $F080, PassoSpr, 6
        hook    $F0F4, PassoSpr, 6
        hook    $D05E, PassoCol, 8
        ; colunas do centro da vista (mira, efeitos)
        hook    $1266A, ZCentro1, 8             ; lea (-$1E5A,A6),A0 / move.w (A0,D0.w),D0
        hook    $167C4, ZCentro2, 10            ; move.w (-$1E5A,A6),D0 / move.w #$40,(-$6F98,A6)
        hook    $10A08, JanelaCentro1, 8        ; move.l #$FF6196,(-$6F96,A6)
        hook    $10A10, JanelaCentro2, 8        ; move.l #$FF61B6,(-$6F96,A6)
        hook    $131A2, JanelaCentro3, 6        ; move.l #$FF6196,D1

        ; --- modo original (abertura) x largo (jogo) --------------------------
        hookjmp $BEA, ZeraRamFim, 6
        ; --- jogador em ritmo fixo --------------------------------------------
        hook    $1680, PassoJogador, 6      ; jsr $DAB8 (controle e movimento do jogador)
        remendo $16C2, 6                    ; jsr $EC1C (balanço da câmera): vai para o passo
        nop
        nop
        nop
        fimremendo
        hookjmp $D998, VidaTile, 18             ; vida (caixa 99): tile fixo, não o do plano B em $C4CA
        hookjmp $1E028, ContadorInim, 34        ; contador de inimigos da caixa esquerda             ; fim do zerador de RAM do boot/reinício

        ; --- VBlank: DMA do framebuffer ---------------------------------------
        hook    $AEE, DmaParte1, 28
        hook    $B74, DmaParte2, 28

        novo
        align   2
        include "wide_tab.inc"

; --- desenho ---------------------------------------------------------------
DesenhoWide:
        if      TEM_COOP
        tst.w   (COOP).l
        bne.w   DesenhoCoop             ; passo 3: duas vistas de 100 colunas
        endif
        movem.l d0-d1/a0,-(sp)
        bsr.w   ModoLargo
        bsr.w   TrigEscala
        bsr.w   MapaVista
        move.w  #1,(WIDE_DMA).l
        movem.l (sp)+,d0-d1/a0
        jmp     ($B9A6).l

; Parâmetros da vista. O modo original (128 colunas, z-buffer e tabela do jogo)
; vale do boot até o primeiro quadro de jogo: a abertura ($5711E) usa o mesmo
; desenhista de trechos com as contas originais.
ModoLargo:
        move.w  #100,(VIS_C).l
        move.w  #200,(VIS_N).l
        move.w  #199,(VIS_ULT).l
        move.w  #100,(VIS_DMAC).l
        clr.w   (VIS_COL0).l
        move.l  #ZBUF,(VIS_Z).l
        move.l  #TabAng200,(VIS_TAB).l
        rts
ModoOriginal:
        clr.w   (WIDE_DMA).l
        clr.w   (CONT_D5).l
        move.w  #64,(VIS_C).l
        move.w  #128,(VIS_N).l
        move.w  #127,(VIS_ULT).l
        move.w  #64,(VIS_DMAC).l
        clr.w   (VIS_COL0).l
        move.l  #FB_A_FIM,(VIS_Z).l     ; z-buffer original ($FF6126)
        move.l  #$9124,(VIS_TAB).l
        move.l  d0,-(sp)
        bsr.s   TrigEscala
        move.l  (sp)+,d0
        rts

ZeraRamFim:
.l:     clr.l   (a1)+
        dbra    d7,.l
        bsr.s   ModoOriginal
        rts

; seno/cosseno escalados por 64/VIS_C (x' = x*64/C)
TrigEscala:
        move.w  (TRIG0).l,d0
        muls.w  #64,d0
        divs.w  (VIS_C).l,d0
        move.w  d0,(VIS_S00).l
        move.w  (TRIG2).l,d0
        muls.w  #64,d0
        divs.w  (VIS_C).l,d0
        move.w  d0,(VIS_S02).l
        rts

; Mapa de tiles da vista no plano B ($C000, 64 colunas): linhas 5-14, 50 colunas
; de tile a partir da coluna -5 do plano (x = 0 na tela larga).
; Mapa de tiles da vista no plano B (50x10, linhas 5-14). Só regrava quando o
; jogo redesenhou o plano (duas sentinelas fora do lugar): aí copia antes as
; caixas laterais do original (colunas 0-3 e 36-39) para as margens de baixo.
VCMD    function a,(((a)&$3FFF)<<16)|((a)>>14)
PB      function lin,col,$C000+(lin)*128+(col)*2
MapaVista:
        movem.l d0-d5/a1,-(sp)
        move.w  sr,-(sp)
        move.w  #$2700,sr
        lea     ($C00000).l,a1
        move.w  #$8F02,(4,a1)
        move.l  #VCMD(PB(5,0)),(4,a1)
        cmpi.w  #$8033,(a1)             ; coluna 5 da vista, linha 0
        bne.s   .refaz
        move.l  #VCMD(PB(14,39)),(4,a1)
        cmpi.w  #$8000+VRAM_B2/32+9,(a1) ; coluna 44, linha 9
        beq.w   .fim
.refaz: ; caixas: linha r, colunas 0-3 -> linha r+11, colunas 60-63; 36-39 -> 40-43
        moveq   #5,d3
.cx:    move.w  d3,d0
        lsl.w   #7,d0
        addi.w  #$C000,d0               ; PB(r,0)
        bsr.w   .le4
        addi.w  #11*128+60*2,d0
        bsr.w   .grava4
        subi.w  #11*128+60*2-36*2,d0    ; PB(r,36)
        bsr.w   .le4
        addi.w  #11*128+4*2,d0          ; PB(r+11,40)
        bsr.w   .grava4
        addq.w  #1,d3
        cmpi.w  #15,d3
        bcs.s   .cx
        tst.w   (CONT_D5).l
        beq.s   .semc
        move.l  #VCMD(PB(20,61))|$40000000,(4,a1)
        move.w  (CONT_D5).l,(a1)
        move.w  (CONT_D6).l,(a1)
.semc:
        ; vista: por linha, colunas 0-4 da vista nas colunas 59-63 do plano, 5-49 em 0-44
        moveq   #0,d3
.lin:   move.w  d3,d0
        addq.w  #5,d0
        lsl.w   #7,d0
        addi.w  #$C000+59*2,d0
        bsr.w   .cmd
        move.w  #$8001,d2
        add.w   d3,d2
        moveq   #0,d4
.col:   cmpi.w  #5,d4
        bne.s   .c1
        subi.w  #59*2,d0
        bsr.w   .cmd
.c1:    cmpi.w  #32,d4
        bne.s   .c2
        move.w  #$8000+VRAM_B1/32,d2
        add.w   d3,d2
.c2:    cmpi.w  #44,d4
        bne.s   .c3
        move.w  #$8000+VRAM_B2/32,d2
        add.w   d3,d2
.c3:    move.w  d2,(a1)
        addi.w  #10,d2
        addq.w  #1,d4
        cmpi.w  #50,d4
        bcs.s   .col
        addq.w  #1,d3
        cmpi.w  #10,d3
        bcs.s   .lin
        if TEM_COOP
        tst.w   (COOP).l
        beq.s   .fim
        jsr     (PainelCoop).l          ; co-op: painel de cima e de baixo por metade
        endif
.fim:   move.w  (sp)+,sr
        movem.l (sp)+,d0-d5/a1
        rts
; d0 = endereço na VRAM -> comando de escrita em (4,a1)
.cmd:   move.w  d0,d1
        andi.w  #$3FFF,d1
        ori.w   #$4000,d1
        swap    d1
        move.w  d0,d1
        rol.w   #2,d1
        andi.w  #3,d1
        move.l  d1,(4,a1)
        rts
.le4:   bsr.w   .cmd
        andi.l  #$BFFFFFFF,d1           ; leitura
        move.l  d1,(4,a1)
        move.w  (a1),d2
        swap    d2
        move.w  (a1),d2
        move.w  (a1),d4
        swap    d4
        move.w  (a1),d4
        rts
.grava4:
        bsr.w   .cmd
        swap    d2
        move.w  d2,(a1)
        swap    d2
        move.w  d2,(a1)
        swap    d4
        move.w  d4,(a1)
        swap    d4
        move.w  d4,(a1)
        rts

; contador de inimigos ($1E00E): grava só na caixa nova (o lugar original é
; vista) e guarda os tiles para a cópia das caixas regravar
ContadorInim:
        move.w  sr,-(sp)
        move.w  #$2700,sr
        addi.w  #-$1A72,d5
        addi.w  #-$1A72,d6
        move.w  d5,(CONT_D5).l
        move.w  d6,(CONT_D6).l
        if TEM_COOP
        tst.w   (COOP).l
        beq.s   .um
        move.l  #VCMD(PB(1,59)),($C00004).l     ; painel já no layout co-op?
        tst.w   ($C00000).l
        beq.s   .um                     ; ainda não: grava no largo e o PainelCoop leva
        move.l  #VCMD(PB(1,60))|$40000000,($C00004).l   ; co-op: caixa no alto de cada metade
        move.w  d5,($C00000).l
        move.w  d6,($C00000).l
        move.l  #VCMD(PB(1,21))|$40000000,($C00004).l
        move.w  d5,($C00000).l
        move.w  d6,($C00000).l
        bra.s   .fim                    ; (no co-op a linha 20 é mapa)
.um:
        endif
        move.l  #VCMD(PB(20,61))|$40000000,($C00004).l
        move.w  d5,($C00000).l
        move.w  d6,($C00000).l
.fim:   move.w  (sp)+,sr
        movem.w (sp)+,d5-d6
        rts

; vida na caixa 99 ($D98E): o jogo lê o tile da célula $C4CA do plano B (linha 9,
; coluna 37) e desenha os dois dígitos nele e no seguinte. Na vista larga essa célula
; é da vista; a caixa foi para outro lugar mas continua com os tiles $395/$396.
; No co-op o jogador 2 tem os seus (VIDA_T2).
VidaTile:
        lea     ($C00000).l,a4
        move.w  #$395,d0
        if TEM_COOP
        tst.w   (COOP).l
        beq.s   .j
        btst    #0,(ATIVO+1).l
        beq.s   .j
        move.w  #VIDA_T2,d0
        endif
.j:     jmp     ($D9AA).l

; --- raios -------------------------------------------------------------------
RaioAngulo:
        movea.l (VIS_TAB).l,a0
        adda.w  d0,a0
        adda.w  d0,a0
        rts

; flags = raio - VIS_N (como o cmpi.w #$80 original)
RaioLimite:
        movem.w d7,-(sp)
        move.w  (-$718C,a6),d7
        cmp.w   (VIS_N).l,d7
        movem.w (sp)+,d7                ; movem não mexe nos flags
        rts

; --- projeção --------------------------------------------------------------
CameraX1:
        muls.w  (VIS_S00).l,d6
        muls.w  (VIS_S02).l,d5
        sub.l   d5,d6
        move.l  d6,(-$71BC,a6)
        rts
CameraX2:
        muls.w  (VIS_S00).l,d6
        muls.w  (VIS_S02).l,d5
        sub.l   d5,d6
        move.l  d6,(-$71AC,a6)
        rts
ProjA2:
        muls.w  (VIS_C).l,d1
        asr.l   #6,d1
        add.w   (VIS_C).l,d1
        move.w  d1,($E,a2)
        rts
ProjA3:
        muls.w  (VIS_C).l,d1
        asr.l   #6,d1
        add.w   (VIS_C).l,d1
        move.w  d1,($E,a3)
        rts
RecorteDir:
        move.w  (VIS_ULT).l,($E,a3)
        rts

; --- trechos de parede ---------------------------------------------------------
; -$719C = coluna inicial, -$7198 = final (já com início < 0 zerado)
Limites1:
        bsr.w   Limites
        bne.s   .fora
        jmp     ($CD06).l
.fora:  rts                             ; volta de quem chamou o trecho (como o bge $CCBE)
Limites2:
        bsr.w   Limites
        bne.s   .fora
        jmp     ($D61E).l
.fora:  rts

; Z = 1 se o trecho entra na vista (limitado e já esperado o DMA)
Limites:
        move.w  d0,-(sp)
        move.w  (VIS_N).l,d0
        cmp.w   (-$719C,a6),d0
        ble.s   .fora                   ; começa depois da última coluna
        cmp.w   (-$7198,a6),d0
        bgt.s   .fimok
        subq.w  #1,d0
        move.w  d0,(-$7198,a6)
.fimok: tst.w   (-$7FFE,a6)
        beq.s   .ok
        move.w  (VIS_DMAC).l,d0
        cmp.w   (-$7198,a6),d0
        bhi.s   .ok                     ; termina antes da parte que ainda vai por DMA
.esp:   tst.w   (-$7FFE,a6)
        bne.s   .esp
.ok:    move.w  (sp)+,d0
        ori.b   #$04,ccr                ; Z = 1
        rts
.fora:  move.w  (sp)+,d0
        andi.b  #$FB,ccr                ; Z = 0
        rts

Coluna1:
        move.w  (-$719C,a6),d0
        movea.l (VIS_Z).l,a4
        adda.w  d0,a4
        adda.w  d0,a4
        lea     (FUNDO_COL).l,a5
        btst    #0,d0
        bne.s   .i
        adda.w  #$50,a5
.i:     bsr.w   EnderecoCol
        jmp     ($CD5E).l

Coluna2:
        move.w  (-$719C,a6),d0
        movea.l (VIS_Z).l,a4
        adda.w  d0,a4
        adda.w  d0,a4
        movea.l #$D074,a5
        tst.w   d6
        beq.s   .i
        move.w  #$50,d6
        lea     (FUNDO_COL).l,a5
        btst    #0,d0
        bne.s   .i
        adda.w  d6,a5
.i:     bsr.w   EnderecoCol
        jmp     ($D666).l

; d0 = coluna da vista -> a0 = byte da linha 0 dessa coluna no framebuffer,
; d0 = 3 - (coluna & 3) (colunas que faltam na coluna de tile). Usa d1.
EnderecoCol:
        move.w  d0,d1
        add.w   (VIS_COL0).l,d1
        cmpi.w  #128,d1
        bcs.s   .a
        subi.w  #128,d1
        lea     (FB_B).l,a0
        bra.s   .c
.a:     lea     (FB_A).l,a0
.c:     move.w  d1,d0
        andi.w  #3,d0
        adda.w  d0,a0
        neg.w   d0
        addq.w  #3,d0
        andi.w  #$FFFC,d1
        mulu.w  #80,d1                  ; (coluna/4) * 320
        adda.l  d1,a0
        rts

PassoCol:
        move.w  #3,d0
        adda.w  #$13C,a0
        cmpa.l  #FB_A_FIM,a0
        bne.s   .x
        movea.l #FB_B,a0
.x:     rts

; --- z-buffer e colunas vazias ----------------------------------------------
LimpaZ:
        movea.l (VIS_Z).l,a5
        moveq   #0,d0
        move.w  (VIS_N).l,d1
        lsr.w   #1,d1
        subq.w  #1,d1
.l:     move.l  d0,(a5)+
        dbra    d1,.l
        jmp     ($BA24).l

; colunas que nenhum trecho desenhou recebem o fundo (chão/teto); era $7F92
Preenche:
        movem.l d0-d2,-(sp)
        movea.l (VIS_Z).l,a4
        moveq   #0,d2
.l:     tst.w   (a4)+
        bne.s   .prox
        lea     (FUNDO_COL).l,a5
        btst    #0,d2
        bne.s   .i
        adda.w  #$50,a5
.i:     move.w  d2,d0
        bsr.w   EnderecoCol
        jsr     ($7FDA).l               ; 80 bytes de a5 na coluna (devolve a0 e a5)
.prox:  addq.w  #1,d2
        cmp.w   (VIS_N).l,d2
        bcs.s   .l
        movem.l (sp)+,d0-d2
        rts

; --- jogador em ritmo fixo ------------------------------------------------------
; Um passo = $DAB8 + $EC1C. Com quadros de até JOG_LENTO VBlanks, dá JOG_RITMO
; passos por segundo (0 a JOG_MAX por quadro); quadro mais lento dá 1 passo e não
; recupera (a 100% fica como o original: um passo por quadro). Passos extras não
; veem botões novos; os apertados em quadro sem passo valem no passo seguinte.
; Na demo da abertura, 1 passo por quadro (a gravação é por quadro).
PassoJogador:
        if TEM_COOP
        bsr.w   ForaAtivo               ; co-op: quem saiu do jogo não anda
        beq.s   .joga
        rts
.joga:
        endif
        movem.l d0-d2,-(sp)
        moveq   #1,d2
        tst.w   (DEMO_A6,a6)
        bne.w   .um
        tst.w   (JOG_UM).l
        bne.w   .um
        move.w  (VB_CONT).l,d0
        move.w  d0,d1
        sub.w   (JOG_VB).l,d0
        move.w  d1,(JOG_VB).l
        cmpi.w  #JOG_LENTO,d0
        bhi.s   .lento
        mulu.w  #JOG_RITMO,d0
        add.w   (JOG_ACC).l,d0
        moveq   #0,d2
.conta: cmpi.w  #60,d0
        bcs.s   .contou
        subi.w  #60,d0
        addq.w  #1,d2
        bra.s   .conta
.contou:
        cmpi.w  #JOG_MAX,d2
        bls.s   .guarda
        moveq   #JOG_MAX,d2
        moveq   #0,d0
.guarda:
        move.w  d0,(JOG_ACC).l
        tst.w   d2
        bne.s   .roda
        move.w  (PAD,a6),d0             ; sem passo: guarda os botões novos
        move.w  (PAD_ANT,a6),d1
        not.w   d1
        and.w   d1,d0
        or.w    d0,(JOG_PEND).l
        bra.s   .fim
.lento: clr.w   (JOG_ACC).l
.roda:  move.w  (PAD_ANT,a6),(JOG_SALVA).l
        move.w  (JOG_PEND).l,d0
        not.w   d0
        and.w   d0,(PAD_ANT,a6)
        clr.w   (JOG_PEND).l
        bsr.s   .passo
        subq.w  #1,d2
        beq.s   .volta
.mais:  move.w  (PAD,a6),(PAD_ANT,a6)
        bsr.s   .passo
        subq.w  #1,d2
        bne.s   .mais
.volta: move.w  (JOG_SALVA).l,(PAD_ANT,a6)
.fim:   movem.l (sp)+,d0-d2
        rts
.um:    bsr.s   .passo
        bra.s   .fim
.passo: move.w  d2,-(sp)
        jsr     ($DAB8).l
        jsr     ($EC1C).l
        move.w  (sp)+,d2
        addq.w  #1,(JOG_PASSOS).l
        rts

; --- objetos ------------------------------------------------------------------
; coluna = x/z + centro (os objetos não usam o x escalado)
ProjObj:
        add.w   (VIS_C).l,d6
        move.l  #$10000,d5
        rts
ProjMira:
        add.w   (VIS_C).l,d6
        sub.w   d2,d6
        move.w  d5,d4
        rts
ColunaMira:
        add.w   (VIS_C).l,d2
        jmp     ($167B0).l

; desenhista de sprite ($EDA0): D1 = coluna esquerda, D2 = linha, D4 = largura
; (o gancho cobre também o desvio: um jsr no lugar do cmpi+blt deixava o rts
; seguinte sempre no caminho e nenhum sprite era desenhado)
SprLimite:
        cmp.w   (VIS_N).l,d1
        blt.s   .ok
        rts
.ok:    addq.w  #1,(SPR_CONT).l
        jmp     ($EDB4).l
SprZ:
        add.l   (VIS_Z).l,d3            ; d3 = 2*coluna
        rts
; a0 = coluna D1, linha D2 (base -4, o desenhista soma 4 antes de gravar); d3 = 4-(D1&3)
SprEndereco:
        movem.l d0-d1,-(sp)
        move.w  d1,d0
        bsr.w   EnderecoCol
        move.w  d0,d3
        addq.w  #1,d3
        movem.l (sp)+,d0-d1
        lsl.w   #2,d2
        subq.l  #4,a0
        adda.w  d2,a0
        jmp     ($EE80).l
; sprite começando antes da coluna 0: a0 = coluna 0, linha D2 (já x4)
SprEsq:
        movem.l d0-d1,-(sp)
        moveq   #0,d0
        bsr.w   EnderecoCol
        movem.l (sp)+,d0-d1
        subq.l  #4,a0
        adda.w  d2,a0
        move.l  (VIS_Z).l,(-$6F66,a6)
        rts
SprEsq2:
        movem.l d0-d1,-(sp)
        moveq   #0,d0
        bsr.w   EnderecoCol
        movem.l (sp)+,d0-d1
        subq.l  #4,a0
        move.l  (VIS_Z).l,(-$6F66,a6)
        rts
; d6 = última coluna do sprite; passando de VIS_ULT, d7 = VIS_ULT - d1
SprDir1:
        bsr.s   SprDir
        jmp     ($EEC8).l
SprDir2:
        bsr.s   SprDir
        jmp     ($F016).l
SprDir:
        cmp.w   (VIS_ULT).l,d6
        bls.s   .x
        move.w  (VIS_ULT).l,d7
        sub.w   d1,d7
.x:     rts
; no desenhista de sprite a0 = coluna de tile seguinte - 4 + linha*4
PassoSpr:
        adda.w  #$13C,a0
        moveq   #4,d3
        cmpa.l  #FB_A_FIM-4,a0
        bcs.s   .x
        cmpa.l  #FB_A_FIM+$13C,a0
        bcc.s   .x
        adda.l  #FB_B-FB_A_FIM,a0
.x:     rts

; altura desenhada nas colunas do centro (eram $FF61A6 = coluna 64, $FF6196 = 56)
ZCentro1:
        bsr.s   ZCentroA0
        move.w  (a0,d0.w),d0
        rts
ZCentro2:
        move.l  a0,-(sp)
        bsr.s   ZCentroA0
        move.w  (a0),d0
        movea.l (sp)+,a0
        move.w  #$40,(-$6F98,a6)
        rts
ZCentroA0:
        movea.l (VIS_Z).l,a0
        adda.w  (VIS_C).l,a0
        adda.w  (VIS_C).l,a0
        rts
JanelaCentro1:
        move.l  a0,-(sp)
        bsr.s   ZCentroA0
        lea     (-16,a0),a0
        move.l  a0,(-$6F96,a6)
        movea.l (sp)+,a0
        rts
JanelaCentro2:
        move.l  a0,-(sp)
        bsr.s   ZCentroA0
        lea     (16,a0),a0
        move.l  a0,(-$6F96,a6)
        movea.l (sp)+,a0
        rts
JanelaCentro3:
        move.l  a0,-(sp)
        bsr.s   ZCentroA0
        lea     (-16,a0),a0
        move.l  a0,d1
        movea.l (sp)+,a0
        rts

; --- VBlank -------------------------------------------------------------------
; Original: metade 1 = $FF3926 -> $0020 e metade 2 = $FF4D26 -> $1420 (5 KB cada).
; Largo: parte 1 = FB_A[0:8000] -> $0020; parte 2 = FB_A[8000:] -> $1F60 e FB_B
; em dois pedaços de VRAM livre. WIDE_DMA liga no primeiro quadro de jogo e só
; desliga no boot; a parte 1 guarda o valor para a parte 2 do mesmo quadro.
DmaParte1:
        move.w  (WIDE_DMA).l,(DMA_LARGO).l
        bne.s   .largo
        dmac    $FF3926,$0020,$1400
        rts
.largo:
        ifndef  SEM_SAT
        jsr     (SatVBlank).l           ; sat.asm: lista de sprites antes do framebuffer
        endif
        dmac    FB_A,$0020,8000
        rts

DmaParte2:
        tst.w   (DMA_LARGO).l
        bne.s   .largo
        dmac    $FF4D26,$1420,$1400
        rts
.largo: dmac    FB_A+8000,$0020+8000,$2800-8000
        dmac    FB_B,VRAM_B1,12*320
        dmac    FB_B+12*320,VRAM_B2,6*320
        rts
        fimnovo
