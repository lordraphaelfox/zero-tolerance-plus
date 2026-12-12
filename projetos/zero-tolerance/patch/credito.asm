; ---------------------------------------------------------------------------
; Crédito no rodapé do título (item novo, 12/12/2026).
;
; Na tela do nome rolando, "Mod by SteveMauCarater" aparece centralizado na última
; linha quando o Z começa a entrar (rolagem -$76EA <= -CRED_ENTRA: o Z chega à borda
; dos 400 px do núcleo Wide) e some no recomeço do ciclo ($1D472 zera a rolagem), quando
; o nome acabou de passar. Letra dos menus do jogo, em branco, sem o efeito de luz.
;
; São 6 sprites de 4x2 tiles acrescentados à lista que o laço do título monta em
; $FF0044 (ponteiro -$7FC2, próximo link -$7FBE) antes de ela ir para a SAT ($1D338).
; Tiles gerados por gerar_credito.py (credito.inc), subidos na VRAM livre do título
; no primeiro quadro de cada passagem. -D SEM_CREDITO=1 tira o item.
; ---------------------------------------------------------------------------

CRED_TILE0      equ $470                ; VRAM $8E00 (depois dos tiles do PLUS em $440)
CRED_ENTRA      equ 28                  ; rolagem em que o Z chega à borda direita do Wide
CRED_X          equ 128+160-CRED_SPR*16 ; centralizado nos 320 px do meio
CRED_Y          equ 128+224-16-4        ; última linha, 4 px acima da borda

        hook    $1D31C, CreditoSpr, 8   ; move.l A2,(-$7FC2,A6) / move.w D0,(-$7FBE,A6)

        novo
; Fim da montagem da lista de sprites do título: A2 = próxima entrada, D0 = próximo link.
CreditoSpr:
        move.w  (-$76EA,a6),d1
        cmpi.w  #-2,d1
        bne.s   .mostra
        movem.l d7/a0-a1,-(sp)          ; 1º quadro da passagem: sobe os tiles
        lea     ($C00000).l,a1
        move.l  #$40000000|(((CRED_TILE0*32)&$3FFF)<<16)|((CRED_TILE0*32)>>14),(4,a1)
        lea     (CreditoTiles).l,a0
        move.w  #CRED_NT*8-1,d7
.t:     move.l  (a0)+,(a1)
        dbra    d7,.t
        movem.l (sp)+,d7/a0-a1
.mostra:
        cmpi.w  #-CRED_ENTRA,d1
        bgt.s   .fim                    ; o Z ainda não chegou (ou o ciclo recomeçou)
        movem.l d2-d3,-(sp)
        move.w  #CRED_X,d2
        move.w  #$8000|CRED_TILE0,d3    ; prioridade, paleta 0
        moveq   #CRED_SPR-1,d1
.s:     move.w  #CRED_Y,(a2)+
        move.w  #$0D00,(a2)             ; 4x2 tiles
        or.w    d0,(a2)+                ; link = próximo, como o jogo faz
        addq.w  #1,d0
        move.w  d3,(a2)+
        move.w  d2,(a2)+
        addq.w  #8,d3
        addi.w  #32,d2
        dbra    d1,.s
        movem.l (sp)+,d2-d3
.fim:   move.l  a2,(-$7FC2,a6)          ; o que o gancho cobriu
        move.w  d0,(-$7FBE,a6)
        rts

        include "credito.inc"
        fimnovo
