; Zero Tolerance Plus: patch em assembly (asl, sintaxe Motorola) aplicado sobre a Rev A.
; Montar:  python ferramentas\mdpatch.py projetos\zero-tolerance
; Macros (ferramentas/asm/md.inc): hook, hookjmp, remendo/fimremendo, novo/fimnovo.

        include "simbolos.inc"          ; nomes dados no Ghidra (mdghidra.py zero-tolerance simbolos)

; ---------------------------------------------------------------------------
; Passo 0 (versão de teste): inimigos a ritmo fixo, o resto do jogo livre.
;
; O jogo anda um passo por quadro de lógica, e o quadro dura o que a CPU deixar:
; com overclock tudo acelera. A lista de objetos (inimigos, tiros e efeitos
; deles; os tiros do jogador não estão nela) é percorrida em $131E8, uma vez por
; quadro. Aqui ela só anda quando já passaram PASSO/4 VBlanks desde o último
; passo dela: inimigos no ritmo de ~200% em qualquer CPU, e jogador, câmera e
; desenho continuam no ritmo do quadro. Sem recuperar atraso: abaixo do ritmo
; (100% a ~250%) a lista anda a cada quadro, como no original.
; Detalhes e medições: NOTAS.md e roteiro interno (não publicado) ("Passo 0").
; ---------------------------------------------------------------------------

VB_CONT         equ $FF0000             ; +1 por VBlank ($AA2)

; passo 3 (co-op) existe só com o passo 2 (widescreen)
TEM_COOP        set     1
        ifdef   SEM_WIDE
TEM_COOP        set     0
        endif
        ifdef   SEM_COOP
TEM_COOP        set     0
        endif
OBJ_QTD_A6      equ -$5B18              ; (A6) = $FF24E8: quantidade de objetos na lista

; RAM do mod: $FFF000-$FFFFFF fica acima da pilha (SSP $FFF000) e ficou zero do
; boot ao jogo; ver NOTAS.md.
INI_DEVIDO      equ $FFFF00             ; w: quando a lista anda de novo, em 1/4 de VBlank
INI_PASSOS      equ $FFFF02             ; w: passos dados pela lista (só para os testes)

INI_PASSO       equ 18                  ; 4,5 VBlanks = 13,3 passos/s (era 14 = 17,1; pedido em teste, 12/12/2026)

        hookjmp $13224, PassoObjetos, 6 ; move.w (-$5B18,A6),D7 / bne $1322C

        novo
; Entra no lugar do teste "há objetos?" do passo dos objetos ($131E8). O objeto do
; próprio jogador já foi atualizado antes daqui. Pular = rts (volta a quem chamou
; $131E8, como o original faz quando a lista está vazia).
PassoObjetos:
        move.w  d0,-(sp)
        move.w  (VB_CONT).l,d0
        lsl.w   #2,d0
        sub.w   (INI_DEVIDO).l,d0       ; d0 = agora - devido
        cmpi.w  #-INI_PASSO,d0
        blt.s   .ressinc                ; adiantado demais: RAM nova ou contador deu a volta
        tst.w   d0
        bmi.s   .pula                   ; ainda não é hora
        cmpi.w  #INI_PASSO*2,d0
        bcs.s   .anda                   ; atraso pequeno: mantém a cadência
.ressinc:
        move.w  (VB_CONT).l,d0          ; atraso grande (pausa, menus): recomeça daqui
        lsl.w   #2,d0
        move.w  d0,(INI_DEVIDO).l
.anda:
        addi.w  #INI_PASSO,(INI_DEVIDO).l
        addq.w  #1,(INI_PASSOS).l
        move.w  (sp)+,d0
        move.w  (OBJ_QTD_A6,a6),d7      ; o que o gancho cobriu
        bne.s   .roda
        rts
.roda:
        if      TEM_COOP
        tst.w   (COOP).l
        bne.w   ObjetosCoop             ; passo 3: cada objeto com o jogador mais perto
        endif
        jmp     ($1322C).l
.pula:
        move.w  (sp)+,d0
        rts
        fimnovo

; ---------------------------------------------------------------------------
; Passo 1: controle moderno (6 botões), com opção no menu de opções.
;
; Original ($DAB8, ver NOTAS.md): esq/dir giram, cima/baixo andam; com A seguro,
; esq/dir fazem strafe, A+cima pula e A+baixo agacha; B atira, C troca arma.
; Moderno: cima/baixo andam, esq/dir strafe, X/Z giram (mesmo alvo de giro do
; original), A pula (agachado: levanta e pula; com troca.asm, MODE pula e A troca a
; arma ao contrário do C), Y liga/desliga agachar (agachado
; anda a 1/3 da velocidade em pé; no original, 1/2). Andar +
; strafe na diagonal sai na velocidade de andar reto. Com controle de 3 botões
; (sem X/Y/Z) e na demo da abertura vale o clássico. Tudo pelos alvos que o
; próprio jogo suaviza: giro $FF0E80, frente $FF0E84, strafe $FF0E88, pulo
; $FF0E20/$FF0E1A, agachar $FF0E1C/$FF0E24.
;
; A opção é o bit 8 da palavra $FF0014 (bits 0-3 = música/voz/efeitos do jogo):
; essa área sobrevive ao zerador de RAM de $976 (que zera $FF0018 em diante e
; $FFF000-$FFFFFF) e só o boot frio a grava ($6CC). Bit ligado = moderno, padrão.
; ---------------------------------------------------------------------------

PAD             equ -$7FD2              ; (A6) = $FF802E: U D L R B C A START
PAD6            equ -$7FD1              ; (A6) = $FF802F: Z Y X MODE (bits 0-3), bit 4 = é de 6 botões
PAD_ANT         equ -$7FCE              ; (A6) = $FF8032: PAD do quadro anterior
PAD6_ANT        equ -$7FCD
DEMO_A6         equ -$7924              ; (A6) = $FF06DC: <> 0 gravando/tocando a demo
J_ALTURA        equ -$71E6              ; $FF0E1A: > 0 no ar, < 0 agachado
J_AGACHA        equ -$71E4              ; $FF0E1C: alvo da altura (-$10 = agachado)
J_VPULO         equ -$71E0              ; $FF0E20: velocidade do pulo
J_TAGACHA       equ -$71DC              ; $FF0E24: quadros até levantar
J_GIRO          equ -$7180              ; $FF0E80: alvo de giro
J_FRENTE        equ -$717C              ; $FF0E84: alvo de andar
J_LADO          equ -$7178              ; $FF0E88: alvo de strafe
J_TIPO          equ -$6FD0              ; $FF1030: 3 = personagem mais rápido
OPCOES          equ $FF0014             ; byte alto da palavra de opções; bit 0 = moderno
MENU_CURSOR     equ $FF2704
AGACHADO_FATOR  equ 171                 ; 2/3 em 1/256: agachado anda 1/2 x 2/3 = 1/3
DESENHA_TEXTO   equ $C6AA4              ; D0 = posição, A0 = texto (usa D0/D1/A0/A1/A4)

        ; boot frio: opções do som como no original + controle moderno ligado
OPCOES_INI      set     $010F
        ifndef  SEM_STEVE
OPCOES_INI      set     $030F           ; Steve Mode ligado de fábrica (steve.asm)
        endif
        remendo $6CC, 8
        move.w  #OPCOES_INI,(OPCOES).l
        fimremendo

        ; jogo: no lugar de "btst #6 (A); beq $DB8E" em $DAFA
        hookjmp $DAFA, Controle, 10

        ; menu de opções (passo 3): a linha do modo por cabo ("Players: One/Two (via
        ; Cable)", item 1) vira "Controls: Modern/Classic"; o cabo some do mod e
        ; $FF0016 nunca mais sai de 0
        remendo $10B464, 6
        lea     (TxtControls).l,a0
        fimremendo
        hookjmp $10B4FE, MenuValor, 24   ; valor do item 1 (One / Two (via Cable))
        hookjmp $10B610, MenuAcao, 8     ; ação do item 1 (trocava $FF0016)

        novo
; --- jogo -----------------------------------------------------------------
Controle:
        btst    #0,(OPCOES).l
        beq.s   .classico
        btst    #4,(PAD6,a6)        ; controle de 6 botões? (o de 3 não tem X/Y/Z)
        beq.s   .classico
        tst.w   (DEMO_A6,a6)
        beq.s   Moderno
.classico:
        btst    #6,(PAD,a6)             ; o que o gancho cobriu
        beq.s   .semA
        jmp     ($DB04).l
.semA:
        jmp     ($DB8E).l

Moderno:
        movem.l d0-d2,-(sp)
        ; giro: X à esquerda, Z à direita (os alvos de esq/dir do original)
        btst    #2,(PAD6,a6)
        beq.s   .semX
        move.w  #-$10,(J_GIRO,a6)
.semX:
        btst    #0,(PAD6,a6)
        beq.s   .semZ
        move.w  #$10,(J_GIRO,a6)
.semZ:
        ; frente/trás (valores do original, com o personagem rápido)
        moveq   #0,d0
        btst    #0,(PAD,a6)
        beq.s   .semCima
        moveq   #$28,d0
        cmpi.w  #3,(J_TIPO,a6)
        bne.s   .semBaixo
        moveq   #$2D,d0
        bra.s   .semBaixo
.semCima:
        btst    #1,(PAD,a6)
        beq.s   .semBaixo
        moveq   #-$14,d0
        cmpi.w  #3,(J_TIPO,a6)
        bne.s   .semBaixo
        moveq   #-$23,d0
.semBaixo:
        ; strafe (valor do original com A)
        moveq   #0,d1
        btst    #2,(PAD,a6)
        beq.s   .semEsq
        moveq   #-$28,d1
.semEsq:
        btst    #3,(PAD,a6)
        beq.s   .semDir
        moveq   #$28,d1
.semDir:
        ; diagonal: as duas componentes escaladas para a velocidade do maior eixo
        tst.w   d0
        beq.s   .grava
        tst.w   d1
        beq.s   .grava
        move.w  d0,d2
        bpl.s   .fpos
        neg.w   d2
.fpos:  cmpi.w  #$28,d2                 ; tabela: |frente| -> |frente'|, |lado'|
        bne.s   .n28
        moveq   #$1C,d2
        moveq   #$1C,d1
        bra.s   .sinal
.n28:   cmpi.w  #$2D,d2
        bne.s   .n2d
        moveq   #$22,d2
        moveq   #$1E,d1
        bra.s   .sinal
.n2d:   cmpi.w  #$14,d2
        bne.s   .n14
        moveq   #$12,d2
        moveq   #$24,d1
        bra.s   .sinal
.n14:   moveq   #$1A,d2                 ; $23
        moveq   #$1E,d1
.sinal:
        tst.w   d0
        bpl.s   .fsin
        neg.w   d2
.fsin:  move.w  d2,d0
        btst    #2,(PAD,a6)             ; strafe para a esquerda?
        beq.s   .grava
        btst    #3,(PAD,a6)
        bne.s   .grava                  ; esq+dir juntos: original dá direita
        neg.w   d1
.grava:
        ; agachado o jogo divide os alvos por 2 ($DC16); aqui mais 2/3: 1/3 da
        ; velocidade em pé, como Half-Life e Counter-Strike (decisão de design)
        tst.w   (J_ALTURA,a6)
        bpl.s   .emPe
        muls.w  #AGACHADO_FATOR,d0
        asr.l   #8,d0
        muls.w  #AGACHADO_FATOR,d1
        asr.l   #8,d1
.emPe:
        move.w  d0,(J_FRENTE,a6)
        move.w  d1,(J_LADO,a6)
        ; Y (apertado agora): liga/desliga agachar
        btst    #1,(PAD6,a6)
        beq.s   .semY
        btst    #1,(PAD6_ANT,a6)
        bne.s   .semY
        cmpi.w  #-$10,(J_AGACHA,a6)
        bne.s   .agacha
        clr.w   (J_AGACHA,a6)           ; levanta
        bra.s   .semY
.agacha:
        tst.w   (J_ALTURA,a6)
        bgt.s   .semY                   ; no ar: não agacha
        move.w  #-$10,(J_AGACHA,a6)
.semY:
        cmpi.w  #-$10,(J_AGACHA,a6)
        bne.s   .naoAgachado
        move.w  #$1E,(J_TAGACHA,a6)     ; segura agachado enquanto não desligar
.naoAgachado:
        ifndef  SEM_TROCA
        ; A troca a arma no sentido contrário ao do C (troca.asm); MODE pula
        jsr     (TrocaModerno).l
        btst    #3,(PAD6,a6)
        beq.s   .fim
        btst    #3,(PAD6_ANT,a6)
        bne.s   .fim
        else
        ; A (apertado agora): pula; agachado, levanta e pula
        btst    #6,(PAD,a6)
        beq.s   .fim
        btst    #6,(PAD_ANT,a6)
        bne.s   .fim
        endif
        tst.w   (J_ALTURA,a6)
        bgt.s   .fim                    ; já no ar
        clr.w   (J_AGACHA,a6)
        clr.w   (J_ALTURA,a6)
        move.w  #9,(J_VPULO,a6)         ; como o original em $DB58
.fim:
        movem.l (sp)+,d0-d2
        jmp     ($DBE2).l

; --- menu de opções --------------------------------------------------------
MenuValor:
        bsr.s   DesenhaControle
        ifndef  SEM_STEVE
        jsr     (SteveMenu).l           ; linha "Steve Mode" (steve.asm)
        endif
        jmp     ($10B520).l

DesenhaControle:
        lea     (TxtClassic).l,a0
        btst    #0,(OPCOES).l
        beq.s   .t
        lea     (TxtModern).l,a0
.t:     move.w  #$C428,d0
        jmp     (DESENHA_TEXTO).l

MenuAcao:
        bchg    #0,(OPCOES).l
        bra.s   DesenhaControle

TxtControls:    dc.b "Controls:",0
TxtModern:      dc.b "Modern         ",0
TxtClassic:     dc.b "Classic        ",0
        fimnovo

        ifndef  SEM_WIDE
        include "wide.asm"           ; passo 2: widescreen
        if      TEM_COOP
        include "coop.asm"           ; passo 3: co-op em tela dividida
        endif
        endif

        ifndef  SEM_TROCA
        include "troca.asm"          ; item novo: troca de arma nos dois sentidos
        endif

        ifndef  SEM_STEVE
        include "steve.asm"          ; item novo: Steve Mode
        endif

        ifndef  SEM_PLUS
        include "plus.asm"           ; item novo: PLUS no nome da abertura
        endif

        ifndef  SEM_CREDITO
        include "credito.asm"        ; item novo: crédito no rodapé do título
        endif

        ifndef  SEM_WIDE
        ifndef  SEM_SAT
        include "sat.asm"            ; item novo: lista de sprites no VBlank (pisca da munição)
        endif
        endif

        ifndef  SEM_STEVE
        ifndef  SEM_LENTO
        include "lento.asm"          ; item novo: Steve Mode anda a 1/3 e gira a 1/2
        endif
        endif

        ifndef  SEM_STEVE
        ifndef  SEM_PISTOLA
        include "pistola.asm"        ; item novo: handgun com 1/6 do dano no Steve Mode
        endif
        endif

        if      TEM_COOP
        ifndef  SEM_LIMPO
        include "limpo.asm"          ; item novo: aviso FLOOR CLEAR / GO TO EXIT
        endif
        endif
