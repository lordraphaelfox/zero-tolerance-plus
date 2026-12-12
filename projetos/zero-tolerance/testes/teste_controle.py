"""Teste do passo 1: controle moderno (6 botões) e opção Controls no menu de opções.

Rodar:  python projetos\\zero-tolerance\\testes\\teste_controle.py [ROM]
Com MD_OC=400 (ou outro) roda tudo com overclock.

- moderno: LEFT/RIGHT fazem strafe sem mudar o ângulo; X/Z giram à mesma taxa que
  LEFT/RIGHT no clássico; UP anda; diagonal na velocidade de andar reto; A pula (com troca.asm: A troca a arma
  ao contrário do C e o MODE pula);
  Y liga/desliga agachar e dá para andar agachado.
- clássico: as sequências por quadro de lógica (ângulo, posição, altura) com LEFT, RIGHT,
  UP, DOWN, A+LEFT, A+UP, A+DOWN, C são iguais às da ROM original.
- menu: o jogo liga em Modern; trocar para Classic no menu de opções muda o controle.
Sai 0 se passou, 1 se falhou.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "ferramentas"))
from mdtest import MD  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else str(RAIZ / "projetos/zero-tolerance/build/mod.bin")
ORIG = str(RAIZ / "roms/Zero Tolerance (USA, Europe) (Rev A).bin")
OC = os.environ.get("MD_OC")
OPC = {"genesis_plus_gx_overclock": OC} if OC else {}

QUADRO_LOG = 0xFF0EB6
ANIM = 0xFFBE5C
JOG_XCEL = 0xFF0E06
VIDA = 0xFF0DE5
PAUSA = 0xFF86D6
JOG_UM = 0xFFFF38       # passo 2: <> 0 = jogador a 1 passo por quadro (na ROM original é RAM livre)
ANG = 0xFF0E04          # ângulo do jogador, 0-$1FF
POS_X, POS_Y = 0xFF0DEC, 0xFF0DEE
ALTURA = 0xFF0E1A       # > 0 no ar, < 0 agachado
OPCOES = 0xFF0014       # byte alto: bit 0 = controle moderno
MENU_CURSOR = 0xFF2704
CARROSSEL = 0xFF104A    # ordem dos 5 espaços do inventário (o 1º está na mão)
TITULO_CURSOR = 0xFF0873  # 1 = START, 2 = 2 PLAYERS, 3 = OPTIONS (passo 3)


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def dang(a, b):
    d = (b - a) & 0x1FF
    return d - 0x200 if d >= 0x100 else d


def novo(rom):
    return MD(rom, opcoes=OPC)


def entra_no_jogo(md):
    # vida cheia e jogador criado (a taxa da animação não serve: a vista larga do
    # passo 2 deixa o jogo mais lento)
    i = 0
    while True:
        md.press("A" if i % 2 else "START", 3, 1)
        md.run(57)
        i += 1
        if md.r8(VIDA) == 100 and md.r16(JOG_XCEL):
            break
        assert i < 200, "não entrou no jogo"
    if md.r16(PAUSA) & 1:
        md.press("START", 3, 1)
    # passo 2: o jogador anda em ritmo fixo (até 3 passos por quadro); aqui as
    # sequências são por passo, então 1 passo por quadro como no original
    md.write(JOG_UM, b"\x00\x01")
    # Steve Mode (ligado de fábrica) muda as velocidades (lento.asm): aqui compara com o original
    md.write(OPCOES, bytes([md.r8(OPCOES) & 0xFD]))
    md.run(300)  # overclock só pega depois de ~100 quadros; deixa o jogador parar


def modo(md, moderno):
    b = md.r8(OPCOES)
    md.write(OPCOES, bytes([(b | 1) if moderno else (b & 0xFE)]))


def estado(md):
    return md.r16(ANG), s16(md.r16(POS_X)), s16(md.r16(POS_Y)), s16(md.r16(ALTURA))


def altura_max(md, quadros):
    alt = -999
    for _ in range(quadros):
        md.run(1)
        alt = max(alt, s16(md.r16(ALTURA)))
    return alt


def segura(md, quadros, *botoes):
    """Segura os botões por N quadros de vídeo; devolve (Δângulo, distância, quadros de lógica)."""
    a0, x0, y0, _ = estado(md)
    c0 = md.r16(QUADRO_LOG)
    md.run(quadros, *botoes)
    a1, x1, y1, _ = estado(md)
    n = (md.r16(QUADRO_LOG) - c0) & 0xFFFF
    return dang(a0, a1), ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5, n


def por_logica(md, nlog, *botoes):
    """Segura os botões e devolve o estado a cada quadro de lógica (nlog quadros)."""
    seq, ult = [], md.r16(QUADRO_LOG)
    for _ in range(nlog * 12):
        md.run(1, *botoes)
        c = md.r16(QUADRO_LOG)
        if c != ult:
            ult = c
            seq.append(estado(md))
            if len(seq) >= nlog:
                break
    md.run(240)  # solta e deixa o jogador parar
    return seq


# ---------------------------------------------------------------------------
def cena_moderno():
    md = novo(ROM)
    entra_no_jogo(md)
    assert md.r8(OPCOES) & 1, "o jogo não ligou em Modern"
    base = md.save_state()
    r = []

    # strafe e andar: a sequência por quadro de lógica é a do clássico com A+esq/dir
    # (strafe original) e com UP; o ângulo não muda nos 20 primeiros quadros
    for mb, cb in ((("LEFT",), ("A", "LEFT")), (("RIGHT",), ("A", "RIGHT")), (("UP",), ("UP",)),
                   (("DOWN",), ("DOWN",))):
        md.load_state(base)
        modo(md, False)
        sc = por_logica(md, 20, *cb)
        md.load_state(base)
        sm = por_logica(md, 20, *mb)
        dist = ((sm[-1][1] - sm[0][1]) ** 2 + (sm[-1][2] - sm[0][2]) ** 2) ** 0.5
        assert sm == sc, f"{mb} moderno x {cb} clássico: {sm[:4]} / {sc[:4]}"
        assert all(abs(dang(sm[0][0], e[0])) <= 3 for e in sm) and dist > 100, f"{mb}: girou ou não andou ({dist:.0f})"
        r.append(f"{mb[0]} = {'+'.join(cb)} clássico ({dist:.0f})")

    # giro: mesma sequência por quadro de lógica que o LEFT/RIGHT do clássico
    for mb, cb in (("X", "LEFT"), ("Z", "RIGHT")):
        md.load_state(base)
        modo(md, False)
        sc = por_logica(md, 20, cb)
        md.load_state(base)
        sm = por_logica(md, 20, mb)
        gc = [dang(sc[0][0], e[0]) for e in sc]
        gm = [dang(sm[0][0], e[0]) for e in sm]
        assert gc == gm and abs(gc[-1]) > 20, f"{mb} x {cb} clássico: {gm} / {gc}"
        # girar desloca a posição também no original (pivô fora do centro): compara tudo
        assert sm == sc, f"{mb} x {cb} clássico: estados diferentes"
        r.append(f"{mb} gira {gm[-1]} em 20 quadros (= {cb} clássico)")

    # diagonal: velocidade de cruzeiro igual à de andar reto (±12%)
    def cruzeiro(*b):
        md.load_state(base)
        seq = por_logica(md, 20, *b)
        (_, x0, y0, _), (_, x1, y1, _) = seq[12], seq[19]
        # o jogo balança o ângulo em ±2 andando rápido (também no UP clássico)
        assert all(abs(dang(seq[0][0], e[0])) <= 3 for e in seq), f"{b} girou"
        return ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5 / 7
    vr, vl = cruzeiro("UP"), cruzeiro("LEFT")
    for b in (("UP", "LEFT"), ("UP", "RIGHT"), ("DOWN", "LEFT")):
        vd = cruzeiro(*b)
        ref = vr if b[0] == "UP" else vl
        assert vd > 0 and abs(vd / ref - 1) < 0.12, f"diagonal {b}: {vd:.1f}/quadro x {ref:.1f}"
        r.append(f"{'+'.join(b)} {vd:.1f}/q (ref {ref:.1f})")

    # troca.asm: A troca a arma ao contrário do C e o MODE pula; sem ela, A pula
    md.load_state(base)
    ordem = list(md.read(CARROSSEL, 5))
    md.press("A", 10, 1)
    md.run(30)
    depois = list(md.read(CARROSSEL, 5))
    troca = depois != ordem
    pulo = "MODE" if troca else "A"
    if troca:
        assert depois == ordem[-1:] + ordem[:-1], f"A não rodou o carrossel para a direita: {ordem} -> {depois}"
        assert altura_max(md, 30) == 0, "A trocou e também pulou"
        md.press("C", 10, 1)
        md.run(30)
        assert list(md.read(CARROSSEL, 5)) == ordem, "C não desfez a troca do A"
        r.append(f"A troca {ordem} -> {depois}, C volta")
    md.load_state(base)
    md.press(pulo, 10, 1)
    alt = altura_max(md, 60)
    assert alt > 0, f"{pulo} não pulou"
    r.append(f"{pulo} pula (altura {alt})")

    # velocidade de cruzeiro agachado: 1/3 do alvo em pé ($28 = 40 por quadro de lógica)
    md.load_state(base)
    md.press("Y", 10, 1)
    md.run(200)
    sq = por_logica(md, 40, "UP")
    cru = [((sq[i + 1][1] - sq[i][1]) ** 2 + (sq[i + 1][2] - sq[i][2]) ** 2) ** 0.5 for i in range(30, 39)]
    assert all(11 <= c <= 15 for c in cru), f"agachado não anda a 1/3: {[round(c) for c in cru]}"

    # Y liga agachar, fica agachado, anda agachado, Y levanta, A agachado pula
    md.load_state(base)
    md.press("Y", 10, 1)
    md.run(200)
    assert s16(md.r16(ALTURA)) < 0, f"Y não agachou (altura {s16(md.r16(ALTURA))})"
    da, dist, n = segura(md, 120, "UP")
    assert s16(md.r16(ALTURA)) < 0 and dist > 20, f"andar agachado: altura {s16(md.r16(ALTURA))}, andou {dist:.0f}"
    da, d2, n = segura(md, 60, "LEFT")
    assert da == 0 and d2 > 5 and s16(md.r16(ALTURA)) < 0, "strafe agachado"
    md.run(200)
    md.press("Y", 10, 1)
    md.run(200)
    assert s16(md.r16(ALTURA)) == 0, f"Y não levantou (altura {s16(md.r16(ALTURA))})"
    md.press("Y", 10, 1)
    md.run(200)
    md.press(pulo, 10, 1)
    alt = altura_max(md, 60)
    assert alt > 0, f"{pulo} agachado não pulou"
    r.append(f"Y agacha/levanta, anda agachado a {sum(cru) / len(cru):.1f}/q (em pé 40), {pulo} agachado pula")
    return "; ".join(r)


SEQS = [("LEFT",), ("RIGHT",), ("UP",), ("DOWN",), ("A", "LEFT"), ("A", "RIGHT"), ("A", "UP"),
        ("A", "DOWN"), ("UP", "LEFT"), ("C",)]


def cena_sequencias(rom, classico):
    md = novo(rom)
    entra_no_jogo(md)
    if classico:
        modo(md, False)
    base = md.save_state()
    out = {}
    for b in SEQS:
        md.load_state(base)
        out["+".join(b)] = por_logica(md, 25, *b)
    return json.dumps(out)


def cena_3botoes():
    md = MD(ROM, pad=3, opcoes=OPC)
    entra_no_jogo(md)
    assert md.r8(OPCOES) & 1
    da, dist, n = segura(md, 40, "LEFT")
    assert da != 0, "controle de 3 botões no Modern: LEFT não girou (ficaria sem giro)"
    return f"3 botões: Modern cai no clássico (LEFT gira {da})"


def cena_menu():
    md = novo(ROM)
    # aberturas: START até o menu do título ($FF0873 = 1 START, 2 OPTIONS)
    for _ in range(40):
        md.press("START", 3, 1)
        md.run(117)
        if md.r8(TITULO_CURSOR) == 1:
            break
    md.run(60)
    md.press_until(lambda m: m.r8(TITULO_CURSOR) == 3, "DOWN", 600)
    md.press_until(lambda m: m.r16(MENU_CURSOR) in (5, 6), "START", 600)
    md.run(60)
    saida = md.r16(MENU_CURSOR)  # Exit: 5, ou 6 com a linha do Steve Mode (steve.asm)
    assert saida in (5, 6), f"menu de opções não abriu em Exit ({saida})"
    assert md.r8(OPCOES) & 1, "não ligou em Modern"
    for _ in range(saida - 1):  # passo 3: Controls ficou na linha do modo por cabo (item 1)
        md.press("UP", 3, 1)
        md.run(30)
    assert md.r16(MENU_CURSOR) == 1
    md.press("A", 10, 1)
    md.run(30)
    assert not md.r8(OPCOES) & 1, "A em Controls não trocou para Classic"
    assert md.r16(OPCOES + 0) & 0xF == 0xF, "mexeu nas opções de som"
    assert md.r16(0xFF0016) == 0, "ligou o modo por cabo"
    for _ in range(saida - 1):
        md.press("DOWN", 3, 1)
        md.run(30)
    assert md.r16(MENU_CURSOR) == saida
    md.press_until(lambda m: m.r16(MENU_CURSOR) != saida or m.r8(TITULO_CURSOR) == 3, "START", 600)
    md.run(120)
    entra_no_jogo(md)
    assert not md.r8(OPCOES) & 1, "Classic não sobreviveu até o jogo"
    da, dist, n = segura(md, 40, "LEFT")
    assert da != 0, "Classic escolhido no menu, mas LEFT não girou"
    return f"menu: Modern ao ligar, A troca para Classic, LEFT gira {da} no jogo"


def main():
    if len(sys.argv) > 2:  # processo filho: um MD por processo
        cena = sys.argv[2]
        if cena == "moderno":
            print(cena_moderno())
        elif cena == "menu":
            print(cena_menu())
        elif cena == "3botoes":
            print(cena_3botoes())
        else:
            print(cena_sequencias(ORIG if cena == "orig" else ROM, cena == "classico"))
        return

    def filho(cena):
        r = subprocess.run([sys.executable, __file__, ROM, cena], capture_output=True, text=True)
        txt = (r.stdout or r.stderr).strip().splitlines()
        return r.returncode, txt[-1] if txt else "(sem saída)"

    falhou = False
    for cena in ("moderno", "menu", "3botoes"):
        rc, txt = filho(cena)
        print(f"[{cena}] {txt}")
        falhou |= rc != 0
    rc1, s_orig = filho("orig")
    rc2, s_mod = filho("classico")
    if rc1 or rc2:
        print(f"[clássico] erro: {s_orig if rc1 else s_mod}")
        falhou = True
    else:
        a, b = json.loads(s_orig), json.loads(s_mod)
        dif = [k for k in a if a[k] != b[k]]
        rel = lambda s: [(dang(s[0][0], e[0]), e[1] - s[0][1], e[2] - s[0][2], e[3]) for e in s]  # noqa: E731
        dif_rel = [k for k in dif if rel(a[k]) != rel(b[k])]
        print(f"[clássico] {len(a)} sequências; idênticas: {len(a) - len(dif)}; "
              f"iguais relativas ao início: {len(a) - len(dif_rel)}")
        for k in dif_rel:
            print(f"  difere {k}: orig {rel(a[k])[:6]} / mod {rel(b[k])[:6]}")
        falhou |= bool(dif_rel)
    print("FALHOU" if falhou else "OK")
    sys.exit(1 if falhou else 0)


if __name__ == "__main__":
    try:
        main()
    except AssertionError as e:
        print(f"FALHOU: {e}")
        sys.exit(1)
