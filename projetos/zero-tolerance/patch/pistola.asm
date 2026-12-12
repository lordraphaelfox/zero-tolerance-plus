; ---------------------------------------------------------------------------
; Handgun mais fraca no Steve Mode (item novo, 12/12/2026). Com o Steve Mode ligado
; (fora da demo), o tiro da handgun tira 1/11 do dano do original e empurra 1/6: o
; inimigo do 1º andar (400 de vida) morre com 5 tiros colado nele e com mais de
; longe (v0.7: 1/6 e 3 tiros; o empurrão ficou o da v0.7, decisão de design). Vale contra todos os inimigos e nos dois jogadores do co-op. A morte
; especial (tiro que mata com dano >= $338) segue o dano original.
;
; Como: o tratador da handgun ($12EAC) chama o tratador de acerto do inimigo (+$0A)
; em $12F46 com D0 = medida da distância; o tratador tira $400 - D0 da vida (+$36)
; e empurra na proporção (+$2A/+$2C = direção x (dano >> 3)). Aqui D0 vira
; $400 - ($400 - D0) / 11, e o empurrão é refeito na escala de dano / 6. Se o tiro matou e o
; dano original passava de $338, refaz a morte especial do jogo (bsr $157CA +
; move.b (-$5910,A6),($30,A0)) nos tratadores que a têm (cmpi.w #$338,D0 no código).
; Montar com -D SEM_PISTOLA=1 tira o item. Precisa do Steve Mode (steve.asm).
; ---------------------------------------------------------------------------

PST_DIV         equ 11                  ; divisor do dano
PST_EMP         equ 6                   ; divisor do empurrão
PST_CONT        equ $FFFF98             ; w: acertos enfraquecidos (só para os testes)
PST_ESPECIAL    equ $FFFF9A             ; w: mortes especiais refeitas (só para os testes)
PST_ESCALA      equ $FFFF9C             ; w: escala do último empurrão refeito, (dano / 6) >> 3 (testes)

        hook    $12F46, PistolaAcerto, 6        ; movea.l ($A,A0),A1 / jsr (A1)

        novo
PistolaAcerto:
        bsr.w   SteveLigado
        bne.s   .fraca
        movea.l (10,a0),a1
        jmp     (a1)                    ; o rts do tratador volta depois do gancho
.fraca:
        movem.l d3-d6/a2-a3,-(sp)       ; d3/d4 = jogador - inimigo, para a morte especial
        move.w  #$400,d5
        sub.w   d0,d5                   ; dano original (D0 < $400: o tratador da arma já conferiu)
        move.w  ($36,a0),d6             ; vida antes
        moveq   #0,d0
        move.w  d5,d0
        divu.w  #PST_DIV,d0
        neg.w   d0
        addi.w  #$400,d0                ; distância equivalente ao dano / PST_DIV
        movea.l a0,a2
        movea.l (10,a0),a3
        move.l  ($2A,a0),-(sp)          ; empurrão antes (+$2A e +$2C)
        jsr     (a3)
        movea.l a2,a0
        move.l  (sp)+,d0
        cmp.l   ($2A,a0),d0
        beq.s   .empurrado              ; o tratador não empurrou
        moveq   #0,d1
        move.w  d5,d1
        divu.w  #PST_DIV,d1
        lsr.w   #3,d1                   ; escala que o tratador usou
        beq.s   .empurrado
        moveq   #0,d2
        move.w  d5,d2
        divu.w  #PST_EMP,d2
        lsr.w   #3,d2                   ; escala pedida
        move.w  ($2A,a0),d0
        muls.w  d2,d0
        divs.w  d1,d0
        move.w  d0,($2A,a0)
        move.w  ($2C,a0),d0
        muls.w  d2,d0
        divs.w  d1,d0
        move.w  d0,($2C,a0)
        move.w  d2,(PST_ESCALA).l
.empurrado:
        addq.w  #1,(PST_CONT).l
        tst.w   d6
        bmi.s   .fim                    ; já estava morrendo
        tst.w   ($36,a0)
        bpl.s   .fim                    ; não morreu
        cmpi.w  #$338,d5
        bcs.s   .fim                    ; o tiro original também não faria a morte especial
        moveq   #63,d6                  ; o tratador tem a morte especial? procura até o rts
.busca: cmpi.w  #$4E75,(a3)
        beq.s   .fim
        cmpi.l  #$0C400338,(a3)         ; cmpi.w #$338,D0
        beq.s   .especial
        addq.l  #2,a3                   ; de palavra em palavra
        dbra    d6,.busca
        bra.s   .fim
.especial:                              ; refaz o que o tratador faria: D0 = dano,
        move.l  (sp),d3                 ; D3/D4 = direção do empurrão (inimigo - jogador)
        move.l  (4,sp),d4               ; x 256 / (distância + 1)
        neg.w   d3
        neg.w   d4
        move.w  d3,d0
        move.w  d4,d1
        move.w  d5,-(sp)
        jsr     ($D7C0).l
        ext.l   d3
        ext.l   d4
        lsl.l   #8,d3
        lsl.l   #8,d4
        addq.w  #1,d0
        beq.s   .dir
        divs.w  d0,d3
        divs.w  d0,d4
.dir:   move.w  (sp)+,d0
        movea.l a2,a0
        jsr     ($157CA).l
        move.b  (-$5910,a6),($30,a0)
        addq.w  #1,(PST_ESPECIAL).l
.fim:   addq.l  #8,sp                   ; d3/d4 ficam como o tratador deixou
        movem.l (sp)+,d5-d6/a2-a3
        rts
        fimnovo
