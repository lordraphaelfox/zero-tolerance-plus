; ---------------------------------------------------------------------------
; Steve Mode (item novo, 11/12/2026): opção "Steve Mode: On/Off" nas opções,
; logo abaixo de Controls; o jogo liga em On. Com ele ligado (fora da demo):
; - toda perda de vida dobra ($D864). Com colete o jogo já desvia o dano para o
;   colete ($10EAC) e a vida não cai: fica como no original;
; - a vida regenera: 5 s sem ser acertado (contados só com o jogo rodando),
;   depois enche de 0 a 100 em 2 s; um acerto recomeça a contagem;
; - a pistola (registro do inventário com tipo 8) fica sempre com 99 tiros; as
;   personagens sem pistola no kit (3 e 4) ganham uma junto com o kit, se houver espaço.
; No co-op vale para os dois jogadores (contagem por jogador).
; Montar com -D SEM_STEVE=1 tira o item. Ver roteiro interno (não publicado) ("Steve Mode") e NOTAS.md.
; ---------------------------------------------------------------------------

STEVE_BIT       equ 1                   ; bit do byte OPCOES ($FF0014): 1 = Steve Mode
STV_ESPERA      equ 300                 ; VBlanks sem acerto antes de regenerar (5 s)
STV_ENCHE       equ 120                 ; VBlanks para encher 100 de vida (2 s)
STV_TETO        equ 20                  ; quadro mais longo que isso = jogo parado (pausa, seleção)
STV_PISTOLA     equ 8                   ; tipo da pistola no registro do inventário
STV_CHEIA       equ $6300               ; munição 99: o jogo mostra ((n-1) >> 8) + 1

; RAM do mod (zerada no boot e no reinício pelo $BD2)
STV_VB          equ $FFFF80             ; 2 w: VB_CONT no último quadro de cada jogador
STV_T           equ $FFFF84             ; 2 w: VBlanks sem acerto (satura em STV_ESPERA)
STV_ACC         equ $FFFF88             ; 2 w: resto da regeneração (VBlanks x 100)
STV_REGEN       equ $FFFF8C             ; w: pontos de vida regenerados (só para os testes)

VIDA_A6         equ -$721C              ; (A6) = $FF0DE4: vida (0-100)
VIDA_ANT_A6     equ -$721A              ; (A6) = $FF0DE6: vida antes do último dano (avisos)
MORRENDO_A6     equ -$721E              ; (A6) = $FF0DE2: contador da morte (0 = vivo)
INV_A6          equ -$6FCA              ; (A6) = $FF1036: 5 registros (tipo.w, munição.w)
SLOT_A6         equ -$6FB6              ; (A6) = $FF104A: espaço da arma na mão

        ; --- dano ---------------------------------------------------------------
        hookjmp $D834, SteveAcerto, 6   ; asr.w #6,D1 / lea ($D900,PC),A1 (acerto dentro do alcance)
        hookjmp $D85E, SteveDano, 10    ; move.w vida,vida_ant / sub.w D1,vida
        ; --- pistola ------------------------------------------------------------
        hookjmp $10B2A, StevePistola, 8 ; cmpi.w #$100,(2,A0,D0.w) / bls $10B8C (gasta um tiro)
        hookjmp $F66, SteveKit, 6       ; clr.w (-$6FCC,A6) / rts (fim do kit da personagem, $F2A)
        ; --- regeneração, sem o co-op (com ele, o BlocoFim chama SteveQuadro) ----
        if      TEM_COOP=0
        hook    $16D4, SteveBloco, 6    ; jsr $E816 (câmera do mapa), primeiro do fim do quadro
        endif

        ; --- menu de opções: 7 linhas -------------------------------------------
        ; Password 0, Controls 1, Steve Mode 2, Music 3, Voice 4, Sound Test 5, Exit 6.
        ; O original tinha 6 (Exit = 5, desenhado uma linha abaixo); Music, Voice e
        ; Sound Test descem uma linha e o Exit fica onde estava.
        remendo $10B158, 8              ; cima no Password: vai para o Exit
        move.w  #6,(MENU_CURSOR).l
        fimremendo
        remendo $10B1CA, 8              ; baixo: passa do Exit volta ao Password
        cmpi.w  #6,(MENU_CURSOR).l
        fimremendo
        remendo $10B26A, 8              ; A/B/C no Sound Test: sem o bip
        cmpi.w  #5,(MENU_CURSOR).l
        fimremendo
        remendo $10B276, 8              ; A/B/C no Exit: sai
        cmpi.w  #6,(MENU_CURSOR).l
        fimremendo
        remendo $10B296, 8              ; esq/dir só no Sound Test
        cmpi.w  #5,(MENU_CURSOR).l
        fimremendo
        remendo $10B3A6, 8              ; START só sai no Exit
        cmpi.w  #6,(MENU_CURSOR).l
        fimremendo
        remendo $10B440, 4              ; o menu abre no Exit
        move.w  #6,d3
        fimremendo
        remendo $10B4C8, 10             ; seta: linha = item (sem o addq que pulava a do Exit)
        nop
        nop
        nop
        nop
        nop
        fimremendo
        remendo $10B470, 4              ; "Music:" uma linha abaixo
        move.w  #$C614,d0
        fimremendo
        remendo $10B480, 4              ; "Voice:"
        move.w  #$C714,d0
        fimremendo
        remendo $10B490, 4              ; "Sound Test:"
        move.w  #$C814,d0
        fimremendo
        remendo $10B520, 4              ; valor da música
        move.w  #$C622,d0
        fimremendo
        remendo $10B544, 4              ; valor da voz
        move.w  #$C722,d0
        fimremendo
        remendo $10B5A6, 4              ; número do sound test
        move.w  #$C82C,d0
        fimremendo
        remendo $10B688, 4              ; troca da música
        move.w  #$C622,d0
        fimremendo
        remendo $10B6D8, 4              ; troca da voz
        move.w  #$C722,d0
        fimremendo
        hookjmp $10B5B2, MenuDespacho, 8 ; cmpi.w #0,(MENU_CURSOR).l (ação por item)

        novo
; Z = 0 (bne) se o Steve Mode vale agora: opção ligada e fora da demo. Precisa A6.
SteveLigado:
        tst.w   (DEMO_A6,a6)
        bne.s   .nao
        btst    #STEVE_BIT,(OPCOES).l
        rts
.nao:   cmp.w   d0,d0                   ; Z = 1
        rts

; d2 = 2 x jogador ativo (0 sem co-op)
SteveJogador:
        moveq   #0,d2
        if      TEM_COOP
        tst.w   (COOP).l
        beq.s   .x
        move.w  (ATIVO).l,d2
        andi.w  #1,d2
        add.w   d2,d2
.x:
        endif
        rts

; --- dano ----------------------------------------------------------------------
; Acerto dentro do alcance (com ou sem colete): recomeça a contagem dos 5 s.
SteveAcerto:
        asr.w   #6,d1                   ; o que o gancho cobriu
        move.w  d2,-(sp)
        bsr.w   SteveJogador
        lea     (STV_T).l,a1
        clr.w   (a1,d2.w)
        lea     (STV_ACC).l,a1
        clr.w   (a1,d2.w)
        move.w  (sp)+,d2
        lea     ($D900).l,a1            ; o que o gancho cobriu (era relativo ao PC)
        jmp     ($D83A).l

; Sem colete: a vida perde D1; no Steve Mode, 2 x D1. D1 segue intacto (o jogo
; usa depois para o recuo).
SteveDano:
        move.w  (VIDA_A6,a6),(VIDA_ANT_A6,a6)
        sub.w   d1,(VIDA_A6,a6)
        bsr.w   SteveLigado
        beq.s   .x
        sub.w   d1,(VIDA_A6,a6)
.x:     jmp     ($D868).l

; --- pistola -------------------------------------------------------------------
; $10B00 gasta um tiro do espaço SLOT (A0 = inventário, D0 = 4 x espaço). Pistola
; no Steve Mode: volta para 100 antes do gasto, fica em 99 e nunca zera.
StevePistola:
        bsr.w   SteveLigado
        beq.s   .orig
        cmpi.w  #STV_PISTOLA,(a0,d0.w)
        bne.s   .orig
        move.w  #STV_CHEIA+$100,(2,a0,d0.w)
.orig:  cmpi.w  #$100,(2,a0,d0.w)       ; o que o gancho cobriu
        bls.s   .zera
        jmp     ($10B32).l
.zera:  jmp     ($10B8C).l

; Fim do kit da personagem ($F2A: começo de parte e personagem nova depois da morte).
; As personagens 3 e 4 não têm pistola no kit: no Steve Mode ganham uma, se houver
; espaço ($11084 não põe nada com os 5 cheios). A munição vira 99 no SteveQuadro.
SteveKit:
        bsr.w   SteveLigado
        beq.s   .x
        movem.l d0-d7/a0-a5,-(sp)
        lea     (INV_A6,a6),a0
        moveq   #4,d1
.l:     cmpi.w  #STV_PISTOLA,(a0)
        beq.s   .tem
        addq.w  #4,a0
        dbra    d1,.l
        move.w  #STV_CHEIA,(-$6FCC,a6)
        moveq   #STV_PISTOLA,d0
        jsr     ($11084).l
.tem:   movem.l (sp)+,d0-d7/a0-a5
.x:     clr.w   (-$6FCC,a6)             ; o que o gancho cobriu
        rts

; --- por quadro, com o estado do jogador na RAM do jogo ----------------------------
        if      TEM_COOP=0
SteveBloco:
        bsr.s   SteveQuadro
        jmp     ($E816).l
        endif

; Uma vez por quadro de jogo para cada jogador. O tempo vem de VB_CONT: quadro mais
; longo que STV_TETO VBlanks é o jogo parado (pausa, seleção, troca de andar) e não
; conta. Sem co-op, redesenha a caixa da vida quando ela muda; no co-op quem
; redesenha é o VidaCheca, logo depois.
SteveQuadro:
        movem.l d0-d7/a0-a5,-(sp)
        bsr.w   SteveJogador
        lea     (STV_VB).l,a0
        move.w  (VB_CONT).l,d0
        move.w  d0,d1
        sub.w   (a0,d2.w),d1            ; d1 = VBlanks desde o último quadro deste jogador
        move.w  d0,(a0,d2.w)
        cmpi.w  #STV_TETO,d1
        bls.s   .dv
        moveq   #0,d1
.dv:    bsr.w   SteveLigado
        beq.w   .fim
        if      TEM_COOP
        tst.w   (COOP).l
        beq.s   .vivo
        move.w  d2,d0
        lsr.w   #1,d0
        btst    d0,(FORA+1).l           ; sem personagens: nada a fazer
        bne.w   .fim
.vivo:
        endif
        bsr.w   StevePistolas
        tst.w   (MORRENDO_A6,a6)
        bne.w   .fim
        move.w  (VIDA_A6,a6),d0
        cmpi.w  #1,d0
        ble.s   .fim                    ; morrendo: a morte do jogo decide
        cmpi.w  #100,d0
        bcc.s   .cheia
        lea     (STV_T).l,a0
        add.w   d1,(a0,d2.w)
        cmpi.w  #STV_ESPERA,(a0,d2.w)
        bcs.w   .fim
        move.w  #STV_ESPERA,(a0,d2.w)
        lea     (STV_ACC).l,a0
        mulu.w  #100,d1
        add.w   (a0,d2.w),d1
        divu.w  #STV_ENCHE,d1           ; quociente = pontos de vida, resto fica
        move.w  d1,d3
        swap    d1
        move.w  d1,(a0,d2.w)
        tst.w   d3
        beq.w   .fim
        add.w   d3,d0
        cmpi.w  #100,d0
        bls.s   .grava
        moveq   #100,d0
.grava: sub.w   (VIDA_A6,a6),d0
        add.w   d0,(STV_REGEN).l
        add.w   d0,(VIDA_A6,a6)
        if      TEM_COOP
        tst.w   (COOP).l
        bne.s   .fim                    ; VidaCheca redesenha
        endif
        jsr     ($D98E).l
        bra.w   .fim
.cheia: lea     (STV_ACC).l,a0
        clr.w   (a0,d2.w)
.fim:   movem.l (sp)+,d0-d7/a0-a5
        rts

; Pistola fora de 99 (começo do andar, munição pega): grava 100 e deixa o $10B00 do
; jogo gastar um, o que desenha o 99 no espaço dela (no co-op, nos tiles do jogador
; ativo).
StevePistolas:
        lea     (INV_A6,a6),a1
        moveq   #0,d4
.laco:  cmpi.w  #STV_PISTOLA,(a1)
        bne.s   .prox
        cmpi.w  #STV_CHEIA,(2,a1)
        beq.s   .prox
        move.w  #STV_CHEIA+$100,(2,a1)
        move.b  (SLOT_A6,a6),d5
        move.b  d4,(SLOT_A6,a6)
        movem.l d4-d5/a1,-(sp)
        jsr     ($10B00).l
        movem.l (sp)+,d4-d5/a1
        move.b  d5,(SLOT_A6,a6)
.prox:  addq.w  #4,a1
        addq.w  #1,d4
        cmpi.w  #5,d4
        bcs.s   .laco
        rts

; --- menu de opções ------------------------------------------------------------
MenuDespacho:
        move.w  (MENU_CURSOR).l,d0
        beq.s   .password
        subq.w  #1,d0
        beq.s   .controls
        subq.w  #1,d0
        beq.s   SteveAcao
        subq.w  #1,d0
        beq.s   .musica
        subq.w  #1,d0
        beq.s   .voz
        subq.w  #1,d0
        beq.s   .som
        rts
.password:
        jmp     ($10B5F0).l
.controls:
        jmp     ($10B610).l
.musica:
        jmp     ($10B652).l
.voz:   jmp     ($10B6AC).l
.som:   jmp     ($10B6E4).l

SteveAcao:
        bchg    #STEVE_BIT,(OPCOES).l
SteveValor:
        lea     (TxtOff).l,a0
        btst    #STEVE_BIT,(OPCOES).l
        beq.s   .t
        lea     (TxtOn).l,a0
.t:     move.w  #$C52C,d0
        jmp     (DESENHA_TEXTO).l

; Chamado pelo MenuValor (main.asm) a cada vez que o menu desenha os valores.
SteveMenu:
        move.w  #$C514,d0
        lea     (TxtSteve).l,a0
        jsr     (DESENHA_TEXTO).l
        bra.s   SteveValor

TxtSteve:       dc.b "Steve Mode:",0
TxtOn:          dc.b "On ",0
TxtOff:         dc.b "Off",0
        align   2
        fimnovo
