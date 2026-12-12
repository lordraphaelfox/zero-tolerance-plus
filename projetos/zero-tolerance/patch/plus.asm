; ---------------------------------------------------------------------------
; PLUS no nome da abertura (item novo, 12/12/2026).
;
; Na tela de título o "ZERO TOLERANCE" grande passa da direita para a esquerda atrás
; da silhueta. O nome é um mapa de tiles pronto ($119B8E, 128 colunas x 12 linhas,
; linha a cada $100 bytes) que $1D1CA copia para o plano A uma coluna a cada 4
; quadros, num anel de 128 colunas; o plano rola 2 px por quadro (-$76EA). O ciclo
; recomeça quando a rolagem chega a -$560 ($1D3A0 -> $1D472) e a demo entra depois
; de $564 quadros ($1D13A), o que dá duas passagens.
;
; Aqui o mapa passa a ser o PlusMapa (o original + " PLUS", PLUS_COLS colunas, mesma
; fonte e mais PLUS_NT tiles novos na VRAM do título a partir de PLUS_TILE0), o ciclo
; e o tempo até a demo crescem na mesma medida (o laço que copia a coluna é refeito), e a coluna nova é escrita 6 colunas
; mais adiante (fora dos 400 px do núcleo Wide: antes ela surgia na margem direita).
; Tudo gerado por gerar_plus.py (plus.inc). -D SEM_PLUS=1 tira o item.
; ---------------------------------------------------------------------------

PLUS_ADIANTE    equ 48                  ; colunas à frente da borda esquerda (era 42)
PLUS_EXTRA      equ (PLUS_COLS-128+PLUS_ADIANTE-42)*8   ; px a mais por passagem
PLUS_CICLO      equ -$560-PLUS_EXTRA    ; rolagem em que o ciclo recomeça
PLUS_DEMO       equ $564+PLUS_EXTRA     ; quadros até a demo: duas passagens (+2 x EXTRA/2)

        hook    $1D0F4, PlusSobe, 8     ; clr.w (-$76EE,A6) / clr.w (-$76EC,A6) (início do título)

        remendo $1D13A, 6               ; move.w #$564,(-$7928,A6): quadros até a demo
        move.w  #PLUS_DEMO,(-$7928,a6)
        fimremendo
        remendo $1D1D0, 4               ; addi.w #$54,D3: coluna do anel = coluna do mapa + 42
        addi.w  #PLUS_ADIANTE*2,d3
        fimremendo
        remendo $1D1E6, 4               ; cmpi.w #$100,D2: fim do mapa
        cmpi.w  #PLUS_COLS*2,d2
        fimremendo
        hookjmp $1D1EC, PlusColuna, 6   ; movea.l #$119B8E,A0 (laço da coluna, até $1D224)
        remendo $1D108, 8               ; move.l #$1D584,(-$7784,A6): flashes do chão, canal 1
        move.l  #PlusFlash1,(-$7784,a6)
        fimremendo
        remendo $1D110, 8               ; move.l #$1D594,(-$7780,A6): canal 2
        move.l  #PlusFlash2,(-$7780,a6)
        fimremendo
        remendo $1D492, 8               ; os mesmos, no recomeço do ciclo ($1D472)
        move.l  #PlusFlash1,(-$7784,a6)
        fimremendo
        remendo $1D49A, 8
        move.l  #PlusFlash2,(-$7780,a6)
        fimremendo
        remendo $1D3A0, 6               ; cmpi.w #-$560,(-$76EA,A6): fim do ciclo
        cmpi.w  #PLUS_CICLO,(-$76EA,a6)
        fimremendo

        novo
; Início da tela de título (a VRAM acabou de ser carregada): sobe os tiles novos.
PlusSobe:
        movem.l d7/a0-a1,-(sp)
        lea     ($C00000).l,a1
        move.l  #$40000000|(((PLUS_TILE0*32)&$3FFF)<<16)|((PLUS_TILE0*32)>>14),(4,a1)
        lea     (PlusTiles).l,a0
        move.w  #PLUS_NT*8-1,d7
.t:     move.l  (a0)+,(a1)
        dbra    d7,.t
        movem.l (sp)+,d7/a0-a1
        clr.w   (-$76EE,a6)             ; o que o gancho cobriu
        clr.w   (-$76EC,a6)
        rts

; Laço da coluna ($1D1EC-$1D224) refeito: o original usa D5 = $100 como passo da linha
; tanto no mapa quanto no plano, e a linha do PlusMapa é maior. Entra com D2 = coluna do
; mapa em bytes, D3 = endereço da célula na linha 0 do plano A, A4 = $C00000.
PlusColuna:
        lea     (PlusMapa).l,a0
        adda.w  d2,a0
        moveq   #11,d7
.l:     move.w  d3,d0
        addi.w  #$100,d3                ; próxima linha do plano (128 células)
        move.w  d0,d1
        andi.w  #$3FFF,d1
        ori.w   #$4000,d1
        swap    d1
        lsr.w   #8,d0
        lsr.w   #6,d0
        move.w  d0,d1
        move.l  d1,($C00004).l
        move.w  (a0),d0
        adda.w  #PLUS_COLS*2,a0         ; próxima linha do mapa
        addq.w  #1,d0
        move.w  d0,(a4)
        dbra    d7,.l
        jmp     ($1D250).l

; Flashes do chão ($1D4F6): cada canal é uma lista de durações; o brilho acende nos
; últimos 64 quadros de cada trecho, e o último trecho ($7C16) segura escuro até o
; recomeço. No original os flashes acabam ~613 e ~573 quadros depois do início e o ciclo
; tem 688; aqui ganham dois trechos a mais (PLUS_EXTRA/2 quadros) para o PLUS não passar
; no escuro.
PlusFlash1:     dc.w 141,72,104,76,68,72,80,104,PLUS_EXTRA/2-104,$7C16
PlusFlash2:     dc.w 177,76,104,68,72,76,104,PLUS_EXTRA/2-104,$7C16

        include "plus.inc"
        fimnovo
