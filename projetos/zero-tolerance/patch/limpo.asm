; ---------------------------------------------------------------------------
; Aviso FLOOR CLEAR / GO TO EXIT (item novo, 12/12/2026). Quando morre o último
; inimigo do andar, o aviso aparece por 5 s (tempo real) no meio da vista: no 1P na
; vista larga, no co-op nas duas metades (como o WAITING FOR PARTNER, que tem a vez
; quando os dois coincidem na mesma metade; a metade em GAME OVER não mostra).
;
; Quando: $57E0C conta os inimigos do andar (objetos do andar com flags $14 e
; células de inimigo ainda não ativadas no mapa) e, quando o número chega a 0,
; grava $E1 em -$58D4 ($57EAC): é daí que o jogo tira "ZERO ENEMIES REMAINING".
; O gancho fica nessa gravação. Desenho: texto na fonte 5x7 do GameOver do co-op,
; pixels dobrados no framebuffer, depois do desenho da vista e antes do DMA.
; Montar com -D SEM_LIMPO=1 tira o item. Precisa do widescreen (wide.asm).
; ---------------------------------------------------------------------------

LIMPO_ATE       equ $FFFF92             ; w: VB_CONT em que o aviso some
LIMPO_ON        equ $FFFF94             ; w: <> 0 = aviso ativo
LIMPO_CONT      equ $FFFF96             ; w: vezes que o andar ficou limpo (só para os testes)
LIMPO_VB        equ 300                 ; 5 s

        hook    $57EAC, LimpoMarca, 6   ; move.w #$E1,(-$58D4,A6) (zero inimigos no andar)

        novo
LimpoMarca:
        move.w  #$E1,(-$58D4,a6)        ; o que o gancho cobriu
        move.w  d0,-(sp)
        move.w  (VB_CONT).l,d0
        addi.w  #LIMPO_VB,d0
        move.w  d0,(LIMPO_ATE).l
        move.w  #1,(LIMPO_ON).l
        addq.w  #1,(LIMPO_CONT).l
        move.w  (sp)+,d0
        rts

; Z = 0 (bne) se o aviso está na tela agora (e o desliga quando o tempo acaba)
LimpoAtivo:
        tst.w   (LIMPO_ON).l
        beq.s   .x
        tst.w   ($FF06DC).l             ; demo (DEMO_A6 = -$7924)
        bne.s   .nao
        move.w  d0,-(sp)
        move.w  (LIMPO_ATE).l,d0
        sub.w   (VB_CONT).l,d0
        ble.s   .acabou
        cmpi.w  #LIMPO_VB,d0
        bhi.s   .acabou
        movem.w (sp)+,d0                ; movem não mexe nas flags
        rts                             ; Z = 0 (do cmpi)
.acabou:
        clr.w   (LIMPO_ON).l
        move.w  (sp)+,d0
.nao:   cmp.w   d0,d0                   ; Z = 1
.x:     rts

; 1P: vista larga de 200 colunas (chamada do BlocoFim, depois do desenho)
LimpoUm:
        bsr.s   LimpoAtivo
        beq.s   .x
        movem.l d0-d7/a0-a2,-(sp)
        moveq   #0,d0
        moveq   #100-50,d1              ; meio da vista = coluna 100; a frase em metades de 100
        bsr.s   LimpoFrases
        movem.l (sp)+,d0-d7/a0-a2
.x:     rts

        if      TEM_COOP
; co-op: d0 = 0 (metade 1) ou 1 (metade 2), chamada pelo AvisoEspera depois de cada vista
LimpoMetade:
        bsr.s   LimpoAtivo
        beq.s   .x
        movem.l d0-d7/a0-a2,-(sp)
        move.w  d0,d1
        add.w   d1,d1
        lea     (ESP_DIR).l,a0
        tst.w   (a0,d1.w)               ; esperando numa saída: o WAITING FOR PARTNER tem a vez
        bne.s   .fim
        mulu.w  #100,d0
        move.w  d0,d1
        bsr.s   LimpoFrases
.fim:   movem.l (sp)+,d0-d7/a0-a2
.x:     rts
        endif

; d1 = 1ª coluna de uma faixa de 100 colunas: as duas frases centradas nela
LimpoFrases:
        move.w  d1,-(sp)
        move.w  d1,d5
        addi.w  #17,d5                  ; 11 letras de 6 colunas centradas em 100
        moveq   #24,d4
        lea     (.frase1,pc),a1
        bsr.s   LimpoFrase
        move.w  (sp)+,d5
        addi.w  #20,d5                  ; 10 letras
        moveq   #42,d4
        lea     (.frase2,pc),a1
        bra.s   LimpoFrase
.frase1:
        dc.b    0,1,2,2,3,4,5,1,6,7,3,$FF       ; FLOOR CLEAR
.frase2:
        dc.b    8,2,4,9,2,4,6,10,11,9,$FF       ; GO TO EXIT
        align   2

; a1 = frase (índices na fonte, $FF no fim), d5 = 1ª coluna, d4 = linha de cima
LimpoFrase:
        move.w  d4,-(sp)
.letra: moveq   #0,d0
        move.b  (a1)+,d0
        bmi.s   .fimf
        lea     (LimpoFonte,pc),a2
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

LimpoFonte:
        dc.b    %11111,%10000,%10000,%11110,%10000,%10000,%10000   ; F (0)
        dc.b    %10000,%10000,%10000,%10000,%10000,%10000,%11111   ; L
        dc.b    %01110,%10001,%10001,%10001,%10001,%10001,%01110   ; O
        dc.b    %11110,%10001,%10001,%11110,%10100,%10010,%10001   ; R
        dc.b    0,0,0,0,0,0,0                                      ; espaço (4)
        dc.b    %01110,%10001,%10000,%10000,%10000,%10001,%01110   ; C
        dc.b    %11111,%10000,%10000,%11110,%10000,%10000,%11111   ; E
        dc.b    %01110,%10001,%10001,%11111,%10001,%10001,%10001   ; A
        dc.b    %01110,%10001,%10000,%10111,%10001,%10001,%01110   ; G (8)
        dc.b    %11111,%00100,%00100,%00100,%00100,%00100,%00100   ; T
        dc.b    %10001,%10001,%01010,%00100,%01010,%10001,%10001   ; X
        dc.b    %01110,%00100,%00100,%00100,%00100,%00100,%01110   ; I
        align   2
        fimnovo
