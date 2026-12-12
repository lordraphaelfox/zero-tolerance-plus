; ---------------------------------------------------------------------------
; Troca de arma nos dois sentidos (item novo, 12/12/2026), parte do controle
; moderno. O C troca como no original ($DADA -> $1125E: som $6B, o carrossel de 5
; espaços em $FF104A roda para a esquerda, $11C02 pega a arma do espaço da frente).
; No moderno o A faz o mesmo rodando para a direita, e o pulo passa para o MODE
; (main.asm, Moderno). Clássico, controle de 3 botões e demo não mudam. No co-op
; vale para o controle 2 (o BlocoFim põe o controle 2 em PAD/PAD_ANT na vez dele).
; Montar com -D SEM_TROCA=1 tira o item (o A volta a pular).
; ---------------------------------------------------------------------------

CARROSSEL_A6    equ -$6FB6              ; (A6) = $FF104A: ordem dos 5 espaços (o 1º está na mão)
TROCA_CONT      equ $FFFF8E             ; w: trocas pelo A (só para os testes)

        novo
; Chamado pelo Moderno a cada passo do jogador: A apertado agora troca.
TrocaModerno:
        btst    #6,(PAD,a6)
        beq.s   .x
        btst    #6,(PAD_ANT,a6)
        bne.s   .x
        movem.l d0-d2/a0-a1,-(sp)
        move.w  #$6B,d0                 ; o mesmo som da troca do C
        jsr     ($D760).l
        lea     (CARROSSEL_A6,a6),a0
        move.b  (4,a0),d0               ; roda para a direita: o último vem para a frente
        move.b  (3,a0),(4,a0)
        move.b  (2,a0),(3,a0)
        move.b  (1,a0),(2,a0)
        move.b  (a0),(1,a0)
        move.b  d0,(a0)
        jsr     ($11C02).l              ; arma do espaço da frente
        addq.w  #1,(TROCA_CONT).l
        movem.l (sp)+,d0-d2/a0-a1
.x:     rts
        fimnovo
