; ---------------------------------------------------------------------------
; Steve Mode mais lento (item novo, 12/12/2026). Com o Steve Mode ligado (fora da
; demo): em pé o jogador anda e faz strafe a 1/3 da velocidade normal, agachado a
; 1/9, e gira a 1/2 (em pé e agachado). Vale no moderno e no clássico e nos dois
; jogadores do co-op. Fora do Steve Mode nada muda.
;
; Como: $DAB8 zera os alvos ($FF0E80 giro, $FF0E84 andar, $FF0E88 strafe) a cada
; passo e o controle (clássico ou Moderno) os grava; os dois caminhos seguem em
; $DBE2, que suaviza. O gancho em $DBE2 escala os alvos antes disso. Agachado o
; jogo ainda divide andar e strafe por 2 ($DC16); o Moderno já pré-escala por 2/3
; (1/3 no total); aqui mais 1/3 = 1/9. No clássico agachado: x 2/9, x 1/2 do jogo = 1/9.
; Montar com -D SEM_LENTO=1 tira o item. Precisa do Steve Mode (steve.asm).
; ---------------------------------------------------------------------------

        hook    $DBE2, LentoAlvos, 6    ; cmpi.w #-$10,(-$71E4,A6) (o bne seguinte usa as flags)

        novo
LentoAlvos:
        bsr.w   SteveLigado
        beq.s   .x
        movem.l d0-d1,-(sp)
        asr.w   (J_GIRO,a6)             ; giro a 1/2 (±$10 -> ±8)
        moveq   #3,d1                   ; divisor em pé, e no moderno agachado
        tst.w   (J_ALTURA,a6)
        bpl.s   .div
        btst    #0,(OPCOES).l           ; moderno de verdade? (mesmo teste do Controle;
        beq.s   .classico               ; a demo já ficou fora pelo SteveLigado)
        btst    #4,(PAD6,a6)
        bne.s   .div
.classico:
        moveq   #2,d0                   ; clássico agachado: x 2/9
        bsr.s   .escala2
        bra.s   .fim
.div:   moveq   #1,d0
        bsr.s   .escala2
.fim:   movem.l (sp)+,d0-d1
.x:     cmpi.w  #-$10,(J_AGACHA,a6)     ; o que o gancho cobriu (flags para o bne de $DBE8)
        rts

; alvos de andar e strafe x d0 / d1 (d1 = 3 ou, no clássico agachado, 9)
.escala2:
        cmpi.w  #2,d0
        bne.s   .e
        moveq   #9,d1
.e:     movem.l d2,-(sp)
        move.w  (J_FRENTE,a6),d2
        muls.w  d0,d2
        divs.w  d1,d2
        move.w  d2,(J_FRENTE,a6)
        move.w  (J_LADO,a6),d2
        muls.w  d0,d2
        divs.w  d1,d2
        move.w  d2,(J_LADO,a6)
        movem.l (sp)+,d2
        rts
        fimnovo
