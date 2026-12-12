; ---------------------------------------------------------------------------
; Lista de sprites no VBlank (item novo, 12/12/2026): tira o pisca das linhas
; 32-34 (pé dos números de munição) a 400%.
; O jogo manda a lista de sprites (SAT, $FF0044 -> VRAM $B800) pela fila de DMA
; ($744 enfileira, $171E termina com -1, $79A manda e zera o ponteiro). O $79A
; roda no começo da volta, com a tela sendo desenhada; a 400% isso cai sempre
; nas linhas 32-34 e o VDP desenha essas linhas no meio da troca da lista.
; Aqui a fila vai no VBlank da parte 1 do framebuffer (chamado pela DmaParte1 do
; wide.asm, só no jogo), quando a lista já está pronta (o -1 é escrito antes do
; pedido de DMA em $146A). O $79A acha a fila vazia.
; Montar com -D SEM_SAT=1 tira o item.
; ---------------------------------------------------------------------------

FILA_INI        equ $FF0544             ; (-$7ABC,A6): fila de DMA (14 bytes por pedido, fim = -1)
FILA_PTR        equ $FF0036             ; (-$7FCA,A6): fim da fila (onde o próximo pedido entra)
SAT_CONT        equ $FFFF90             ; w: pedidos da fila mandados no VBlank (só para os testes)

        novo
; Entrada: A0 = $C00004 (VBlank do jogo, Z80 já parado por $C5BB6).
; Só manda se a fila tem pedidos e está terminada (-1 no fim): fora disso deixa
; para o $79A, como no original.
SatVBlank:
        movem.l d0/a1,-(sp)
        movea.l (FILA_PTR).l,a1
        cmpa.l  #FILA_INI,a1
        beq.s   .x                      ; vazia
        cmpi.l  #-1,(a1)
        bne.s   .x                      ; ainda sem o fim: o jogo não terminou a fila
        lea     (FILA_INI).l,a1
.laco:  cmpi.l  #-1,(a1)
        beq.s   .fim
        move.l  (a1)+,(a0)              ; igual ao $7BC-$7EA
        move.l  (a1)+,(a0)
        move.l  (a1)+,(a0)
        move.w  (a1)+,(a0)
.esp:   move.w  (a0),d0
        andi.w  #2,d0
        bne.s   .esp
        move.l  #$20,(a0)
        addq.w  #1,(SAT_CONT).l
        bra.s   .laco
.fim:   move.l  #FILA_INI,(FILA_PTR).l
        move.l  #-1,(FILA_INI).l
.x:     movem.l (sp)+,d0/a1
        rts
        fimnovo
