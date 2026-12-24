"""Teste do passo 3: co-op local em tela dividida (núcleo Genesis Plus GX Wide).

Rodar:  python projetos\\zero-tolerance\\testes\\teste_coop.py [ROM] [CENA]
Cada cena roda num processo. Com MD_OC=400 roda com overclock de 400%.

Cenas:
- titulo: menu START / 2 PLAYERS / OPTIONS (cursor 1-3, tiles do texto na VRAM); 2 PLAYERS liga
  o co-op e entra no jogo; START não liga; o modo por cabo ($FF0016) nunca liga;
- controle2: no co-op o controle 2 é lido (3 e 6 botões); no 1P não.
Sai 0 se passou, 1 se falhou.
"""
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "ferramentas"))
from mdtest import MD  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].endswith(".bin") else str(
    RAIZ / "projetos/zero-tolerance/build/mod.bin")
WIDE = str(RAIZ / "ferramentas/bin/libretro/wide/genesis_plus_gx_wide_libretro.dll")
OC = os.environ.get("MD_OC", "100")

TIT_CURSOR = 0xFF0872
CABO = 0xFF0016
VIDA = 0xFF0DE5
JOG_XCEL = 0xFF0E06
PAUSA = 0xFF86D6
COOP = 0xFFFF40
PAD2 = 0xFFFF42
PAD2_6 = 0xFFFF43
TILE_2P = 0x430


def novo(pad=6):
    return MD(ROM, pad=pad, nucleo=WIDE, opcoes={"genesis_plus_gx_wide_overclock": OC})


def ate_titulo(md):
    for _ in range(40):
        md.press("START", 3, 1)
        md.run(117)
        if md.r16(TIT_CURSOR) == 1:
            return
    raise AssertionError("menu do título não apareceu")


def escolhe(md, item):
    """No menu do título, leva o cursor ao item (1-3) e aperta START."""
    for _ in range(8):
        if md.r16(TIT_CURSOR) == item:
            break
        md.press("DOWN" if md.r16(TIT_CURSOR) < item else "UP", 3, 6)
    assert md.r16(TIT_CURSOR) == item, f"cursor não chegou ao item {item} ({md.r16(TIT_CURSOR)})"
    md.press("START", 3, 1)


def entra_no_jogo(md):
    for i in range(120):
        md.press(("A", "START", "2:START")[i % 3], 3, 1)
        md.run(57)
        if md.r8(VIDA) == 100 and md.r16(JOG_XCEL):
            break
    else:
        raise AssertionError("não entrou no jogo")
    if md.r16(PAUSA) & 1:
        md.press("START", 3, 1)
    md.run(120)


def cena_titulo():
    md = novo()
    ate_titulo(md)
    md.run(30)
    v = md.vram()
    assert any(v[TILE_2P * 32:(TILE_2P + 16) * 32]), "tiles de 2 PLAYERS não estão na VRAM"
    vistos = [md.r16(TIT_CURSOR)]
    for _ in range(3):
        md.press("DOWN", 3, 6)
        vistos.append(md.r16(TIT_CURSOR))
    for _ in range(3):
        md.press("UP", 3, 6)
        vistos.append(md.r16(TIT_CURSOR))
    assert vistos == [1, 2, 3, 3, 2, 1, 1], f"cursor: {vistos}"
    escolhe(md, 2)
    entra_no_jogo(md)
    assert md.r16(COOP) == 1, "2 PLAYERS não ligou o co-op"
    assert md.r16(CABO) == 0, "modo por cabo ligado"
    md2 = None
    md.close()
    md2 = novo()
    ate_titulo(md2)
    md2.run(30)
    escolhe(md2, 1)
    entra_no_jogo(md2)
    assert md2.r16(COOP) == 0, "START ligou o co-op"
    return f"título: cursor {vistos}, 2 PLAYERS liga o co-op, START não"


def cena_controle2():
    md = novo()
    ate_titulo(md)
    md.run(30)
    escolhe(md, 2)
    entra_no_jogo(md)
    md.run(24, "2:B", "2:Y")  # o controle é lido uma vez por quadro do jogo (até 12 VBlanks a 100%)
    p, p6 = md.r8(PAD2), md.r8(PAD2_6)
    assert p & 0x10, f"B do controle 2 não lido ({p:02x})"
    assert p6 & 0x12 == 0x12, f"Y/6 botões do controle 2 não lidos ({p6:02x})"
    md.run(24)
    assert md.r8(PAD2) == 0, "controle 2 solto ainda lido como apertado"
    md.close()
    md = novo()
    ate_titulo(md)
    md.run(30)
    escolhe(md, 1)
    entra_no_jogo(md)
    md.run(24, "2:B")
    assert md.r8(PAD2) == 0, "controle 2 lido no 1P"
    return f"controle 2: B={p:02x} Y/6={p6:02x} no co-op; ignorado no 1P"


P2_BUF = 0xFFF000
POS = 0xFF0DEC          # posição X/Y do jogador ativo
R1_INI = 0xFF0DDE      # início do estado do jogador em P2_BUF (TabTroca, coop.asm)
P2_POS = P2_BUF + (POS - R1_INI)
ANG = 0xFF0E04
P2_ANG = P2_BUF + (ANG - R1_INI)
ATIVO = 0xFFFF46
DONO_TAB = 0xFFF400     # dono de cada vaga do pool de objetos (coop.asm)
OBJ_POOL = 0xFF11E8
INI_PASSOS = 0xFFFF02   # passos da lista de objetos (main.asm)
AV1, AV2 = 0xFFFF48, 0xFFFF4C
JOG2_PASSOS = 0xFFFF50


def entra_coop():
    md = novo()
    ate_titulo(md)
    md.run(30)
    escolhe(md, 2)
    entra_no_jogo(md)
    return md


OBJ_JOG = 0xFF119C      # objeto do jogador: recebe a posição antes do desenho
P2_OBJ = P2_BUF + (0xFF0EB6 - R1_INI) + (0xFF10A2 - 0xFF1030) + 6   # ordem de TabTroca


def estado(md):
    """(posição, ângulo) dos jogadores 1 e 2 com o jogador 1 ativo. A posição vem do objeto
    do jogador: durante o desenho ($B9A6) o jogo recua a posição da câmera e depois devolve,
    e a 100% o desenho ocupa quase o quadro todo (também no 1P)"""
    for _ in range(20):
        if md.r16(ATIVO) == 0:
            break
        md.run(1)
    p1 = (md.r16(OBJ_JOG + 0x20), md.r16(OBJ_JOG + 0x22), md.r16(ANG))
    p2 = (md.r16(P2_OBJ + 0x20), md.r16(P2_OBJ + 0x22), md.r16(P2_ANG))
    return p1, p2


def cena_jogador2():
    md = entra_coop()
    a1, a2 = estado(md)
    assert a1[:2] != a2[:2], f"os dois jogadores no mesmo lugar {a1} {a2}"
    assert md.r32(AV1) and md.r32(AV2), "avatares não criados"
    md.run(90, "2:UP")
    md.run(120)  # o jogo desacelera aos poucos: espera parar
    b1, b2 = estado(md)
    assert b1 == a1, f"jogador 1 mexeu com o controle 2: {a1} -> {b1}"
    assert b2[:2] != a2[:2], f"jogador 2 não andou: {a2} -> {b2}"
    md.run(60, "X")  # moderno: X gira
    md.run(120)
    c1, c2 = estado(md)
    assert c2 == b2, f"jogador 2 mexeu com o controle 1: {b2} -> {c2}"
    assert c1[2] != b1[2], f"jogador 1 não girou: {b1} -> {c1}"
    # avatares acompanham os jogadores
    av1, av2 = md.r32(AV1), md.r32(AV2)
    avp1 = (md.r16(av1 + 0x20), md.r16(av1 + 0x22))
    avp2 = (md.r16(av2 + 0x20), md.r16(av2 + 0x22))
    assert avp1 == c1[:2] and avp2 == c2[:2], f"avatares {avp1} {avp2} x jogadores {c1} {c2}"
    j2 = md.r16(JOG2_PASSOS)
    assert j2 > 0, "passos do jogador 2 não contados"
    return f"jogador 2: anda só com o controle 2 ({a2[:2]} -> {b2[:2]}), 1 só com o 1; avatares seguem; {j2} passos"


def espera_p1(md):
    """Até o jogador 1 estar na RAM do jogo (fora da troca)."""
    for _ in range(60):
        if md.r16(ATIVO) == 0:
            return
        md.run(1)


def objetos(md):
    """[(tratador, x, y, dono)] da lista de objetos ($FF24E8/$FF24EA; dono de DONO_TAB)."""
    n, p, l = md.r16(0xFF24E8), md.r32(0xFF24EA), []
    for _ in range(min(n, 40)):
        vaga = (p - OBJ_POOL) // 0x4C
        dono = -1
        if 0 <= vaga < 64 and md.r8(DONO_TAB + 2 * vaga) == md.r8(INI_PASSOS + 1):
            dono = md.r8(DONO_TAB + 2 * vaga + 1)   # decidido neste passo
        l.append((md.r32(p + 0x12), md.r16(p + 0x20), md.r16(p + 0x22), dono))
        p = md.r32(p)
    return l


def poe_jogador2(md, x, y, ang):
    espera_p1(md)
    md.w16(P2_POS, x); md.w16(P2_POS + 2, y); md.w16(P2_ANG, ang)
    md.w16(P2_OBJ + 0x20, x); md.w16(P2_OBJ + 0x22, y)


INIMIGO = 0x182FC   # inimigo do 1º andar; morto vira $186B8
CADAVER = 0x186B8


def cena_inimigos():
    """O inimigo que nasce perto do jogador 2 fica com ele: o dano vai para o 2 e o tiro
    do 2 o mata. O jogador 1, longe, nada sofre."""
    md = entra_coop()
    espera_p1(md)
    # TODO etapa 6: a seleção do jogador 2 dá as armas; por ora, as do jogador 1
    md.write(P2_BUF + (0xFF0EB6 - R1_INI), md.read(0xFF1030, 0xFF10A2 - 0xFF1030))
    poe_jogador2(md, 4680, 6832, 120)   # onde o inimigo nasce no jogo original
    donos, morto, v1min, giro = set(), False, 100, ["2:X"]
    sg = lambda v: v - 65536 if v > 32767 else v
    for f in range(1500):
        if md.r16(ATIVO) == 0:
            v1min = min(v1min, md.r8(0xFF0DE5))
            alvo = [o for o in objetos(md) if o[0] == INIMIGO]
            giro = ["2:X"]
            if alvo:   # mira o 2 no inimigo: vira para o lado do produto vetorial
                s_, c_ = sg(md.r16(P2_BUF + 0xFF0E00 - R1_INI)), sg(md.r16(P2_BUF + 0xFF0E02 - R1_INI))
                dx, dy = alvo[0][1] - md.r16(P2_OBJ + 0x20), alvo[0][2] - md.r16(P2_OBJ + 0x22)
                cruz, frente = s_ * dy - c_ * dx, s_ * dx + c_ * dy
                giro = [] if frente > 0 and abs(cruz) < frente // 8 else (["2:Z"] if cruz > 0 else ["2:X"])
        md.run(1, *giro, *(["2:B"] if f % 4 < 2 else []))
        for h, x, y, d in objetos(md):
            if h == INIMIGO and d >= 0:
                donos.add(d)
            morto |= h == CADAVER
        if morto:
            break
    assert donos, "nenhum inimigo nasceu perto do jogador 2"
    assert donos == {1}, f"inimigo perto do jogador 2 com dono {donos}"
    assert morto, "o jogador 2 não matou o inimigo"
    assert v1min == 100, f"jogador 1, longe, perdeu vida ({v1min})"
    return "inimigo perto do 2 é do 2; o 2 o mata; o 1 não sofre"


def cena_fogo_amigo():
    """Tiro do jogador 1 no jogador 2 não acerta (antes acertava o avatar: mensagem 6 do
    modo cabo na fila de saída $FF3126)."""
    md = entra_coop()
    espera_p1(md)
    s, c = md.r16(0xFF0E00), md.r16(0xFF0E02)
    s, c = (s - 65536 if s > 32767 else s), (c - 65536 if c > 32767 else c)
    x, y = md.r16(OBJ_JOG + 0x20), md.r16(OBJ_JOG + 0x22)
    poe_jogador2(md, x + s * 200 // 256, y + c * 200 // 256, 0)
    md.run(60)
    fila0 = md.read(0xFF3126, 0x800)
    for _ in range(6):
        md.run(12, "B")
        md.run(28)
    fila = md.read(0xFF3126, 0x800)
    acertos = [i for i in range(len(fila) - 1) if fila[i] == 6 and fila[i + 1] in (1, 2)
               and fila0[i:i + 2] != fila[i:i + 2]]
    assert not acertos, f"o tiro do 1 acertou o avatar do 2 ({len(acertos)} vezes)"
    assert md.r8(P2_BUF + (0xFF0DE5 - R1_INI)) == 100, "jogador 2 perdeu vida com o tiro do 1"
    return "6 tiros do 1 no 2: nenhum acerto"


PAUSA = 0xFF06D6   # bit 0 do byte: jogo pausado (tela do mapa)


def fichas(md):
    """Fichas das duas metades como aparecem: tiles do plano B (linhas 16-27) e o desenho deles."""
    v = md.vram()
    out = []
    for lin in range(16, 28):
        for col in list(range(8, 20)) + list(range(33, 45)):
            w = int.from_bytes(v[0xC000 + lin * 128 + col * 2:][:2], "big")
            t = w & 0x7FF
            out.append((w, v[t * 32:t * 32 + 32]))
    return out


def cena_pausa():
    """START de qualquer controle pausa; quem pausou vê o próprio mapa e despausa."""
    md = entra_coop()
    md.run(120)
    espera_p1(md)
    f0 = fichas(md)
    for quem, pref in (("1", ""), ("2", "2:")):
        espera_p1(md)
        e0, p0 = estado(md), md.r16(INI_PASSOS)
        md.run(24, pref + "START"); md.run(60)
        assert md.r8(PAUSA) & 1, f"START do controle {quem} não pausou"
        x = md.r16(0xFF0DEC)
        esperado = e0[0][0] if quem == "1" else e0[1][0]
        assert x == esperado, f"pausa do {quem}: jogador na RAM com x={x}, esperado {esperado}"
        md.run(60, "UP", "2:UP")
        assert md.r16(INI_PASSOS) == p0, "o jogo andou pausado"
        md.run(24, pref + "START"); md.run(120)
        assert not md.r8(PAUSA) & 1, f"START do controle {quem} não despausou"
        espera_p1(md)
        assert estado(md) == e0, f"estado mudou na pausa do {quem}"
        md.run(120)
        espera_p1(md)
        assert fichas(md) == f0, f"fichas do painel mudaram depois da pausa do {quem}"
    return "START do 1 e do 2 pausam; o mapa é de quem pausou; nada anda pausado"


LISTA = 0xFF28EC      # 5 b: personagens disponíveis (0 = morta ou em uso)
PERS = 0xFF1030       # personagem do jogador ativo (cursor da seleção)
R2_P2 = P2_BUF + (0xFF0EB6 - R1_INI)
SEL_MARCA = 0xFF2704  # a seleção ($C6362) grava $E082 aqui ao abrir
MORTE2 = 0xFFFF68
FORA = 0xFFFF6A
VIDA2 = P2_BUF + (0xFF0DE5 - R1_INI)
POS2 = P2_BUF + (0xFF0DEC - R1_INI)


def inicio_andar(md):
    """Célula de início do andar como o jogo acha ($1916): classe $77 no mapa."""
    mapa = md.read(md.r32(0xFF1024), 1024)
    classe = md.read(0xFF8000 - 0x43A, 256)
    for i, c in enumerate(mapa):
        if classe[c] == 0x77:
            break
    else:
        i = 0x288
    return ((i & 31) << 8) + 0x80, ((i << 3) & 0xFF00) + 0x80


def personagens(md):
    espera_p1(md)
    return md.r16(PERS), md.r16(R2_P2), list(md.read(LISTA, 5))


def mata(md, quem):
    """Zera a vida e espera a seleção abrir (a contagem da morte é de 30 passos)."""
    espera_p1(md)
    md.w16(SEL_MARCA, 0)
    if quem == 1:
        md.w16(0xFF0DE4, 0)
    else:
        md.w16(VIDA2 - 1, 0)
    for _ in range(300):
        md.run(10)
        if md.r16(SEL_MARCA) == 0xE082:
            md.run(60)
            return
    raise AssertionError(f"a seleção não abriu na morte do {quem}")


def confirma(md, quem):
    """Na seleção: confirma até voltar ao jogo (o cursor já vem numa disponível)."""
    bt = "START" if quem == 1 else "2:START"
    for _ in range(20):
        md.press(bt, 3, 1)
        md.run(90)
        if md.r16(ATIVO) == 0 and md.r16(MORTE2) == 0 and md.r8(VIDA if quem == 1 else VIDA2) == 100:
            break
    else:
        raise AssertionError(f"não voltou ao jogo depois da seleção do {quem}")
    md.run(120)
    if md.r8(PAUSA) & 1:
        md.press(bt, 3, 1)
        md.run(60)


def cena_selecao():
    """Início do co-op: o 1 escolhe, depois o 2; personagens diferentes, fora da lista; cada um
    com o kit da sua personagem (tabela $F98; com o Steve Mode a pistola vem com 99)."""
    md = entra_coop()
    p1, p2, lista = personagens(md)
    assert p1 != p2, f"as duas personagens são a {p1}"
    assert lista[p1] == 0 and lista[p2] == 0 and sum(lista) == 3, f"lista {lista} (1 = {p1}, 2 = {p2})"
    rom = open(ROM, "rb").read()

    def kit(c):
        w = [int.from_bytes(rom[0xF98 + 8 * c + 2 * i:0xF9A + 8 * c + 2 * i], "big") for i in range(4)]
        return {t for t in (w[0], w[2]) if t}

    def tipos(base):
        return {md.r16(base + 4 * i) for i in range(5)} - {0}
    t1, t2 = tipos(0xFF1036), tipos(R2_P2 + 6)
    assert t1 == kit(p1) and t2 == kit(p2), f"inventários {t1} x {t2}, kits {kit(p1)} x {kit(p2)}"
    return f"1 = personagem {p1}, 2 = {p2}, lista {lista}, itens {sorted(t1)} e {sorted(t2)} (kit de cada um)"


def marcas(md, pad):
    """Passa pelas 5 fichas da seleção: o que cada uma mostra ("", "IN USE", "DECEASED")."""
    rom = open(ROM, "rb").read()
    fonte = [rom[0xC7196 + (ord(c) - 32) * 4:][:4] for c in "IN USE"]     # tile de cima e de baixo
    out = {}
    for _ in range(5):
        v, m = md.vram(), []
        for base in (0xC000, 0xD000):       # o jogo alterna as fichas entre os dois
            if all(v[base + lin * 128 + (16 + k) * 2:][:2] == f[2 * j:2 * j + 2]
                   for k, f in enumerate(fonte) for j, lin in enumerate((25, 26))):
                m.append("IN USE")
            carimbo = sum(0x3A3 <= int.from_bytes(v[base + lin * 128 + c * 2:][:2], "big") & 0x7FF <= 0x4AF
                          for lin in range(28) for c in range(40))
            if carimbo:
                assert carimbo == 270, f"carimbo pela metade ({carimbo} tiles)"
                m.append("DECEASED")
        out[md.r16(PERS)] = "+".join(m)
        md.press(pad + "UP", 3, 1)
        md.run(150)
    return [out[i] for i in range(5)]


def cena_em_uso():
    """Nas 5 fichas: a do parceiro mostra IN USE e não pode ser escolhida; as mortas, DECEASED."""
    md = novo()
    ate_titulo(md)
    md.run(30)
    md.w16(SEL_MARCA, 0)
    escolhe(md, 2)
    md.press_until(lambda m: m.r16(SEL_MARCA) == 0xE082, "START", 3600)
    md.run(120)
    assert marcas(md, "") == [""] * 5, "marca na seleção do 1, com todas livres"
    md.w16(SEL_MARCA, 0)
    md.press("START", 3, 1)                 # o 1 fica com a 0
    md.run_until(lambda m: m.r16(SEL_MARCA) == 0xE082, 3000)
    md.run(120)
    m = marcas(md, "2:")
    assert m == ["IN USE", "", "", "", ""], f"seleção do 2: {m}"
    while md.r16(PERS) != 0:
        md.press("2:UP", 3, 1)
        md.run(150)
    md.press("2:START", 3, 1)
    md.run(200)
    assert list(md.read(LISTA, 5)) == [0, 1, 1, 1, 1] and md.r16(COOP) == 1 and not md.r8(JOG_XCEL), \
        "o 2 confirmou a personagem do 1"
    md.press("2:UP", 3, 1)
    md.run(150)
    entra_no_jogo(md)
    for quem, pad in ((1, ""), (2, "2:")):
        p1, p2, lista = personagens(md)
        parceiro = p2 if quem == 1 else p1
        mata(md, quem)
        md.run(60)
        m = marcas(md, pad)
        lista = list(md.read(LISTA, 5))
        quer = ["" if lista[i] else "IN USE" if i == parceiro else "DECEASED" for i in range(5)]
        assert m == quer and quer.count("DECEASED") == quem, f"morte do {quem}: {m}, esperado {quer}"
        confirma(md, quem)
    md.close()
    md = novo()                             # 1P: a morta segue com o carimbo
    ate_titulo(md)
    md.run(30)
    escolhe(md, 1)
    entra_no_jogo(md)
    p = md.r16(PERS)
    md.w16(SEL_MARCA, 0)
    md.w16(0xFF0DE4, 0)
    md.run_until(lambda m: m.r16(SEL_MARCA) == 0xE082, 3000)
    md.run(120)
    m = marcas(md, "")
    assert m == ["DECEASED" if i == p else "" for i in range(5)], f"morte no 1P: {m}"
    return "a do parceiro com IN USE e recusada, as mortas com DECEASED, no início e nas mortes; 1P igual"


def cena_morte():
    """Morte de cada um: seleção em tela cheia, volta ao início do andar com outra personagem; o parceiro fica onde estava."""
    md = entra_coop()
    espera_p1(md)
    ini1 = inicio_andar(md)
    res = []
    for quem in (1, 2):
        p1, p2, lista = personagens(md)
        antes = (p1, p2)[quem - 1]
        md.run(40, "UP", "2:UP")
        md.run(120)                      # o andar tem inércia
        espera_p1(md)
        parceiro = md.read(POS2, 4) if quem == 1 else md.read(0xFF0DEC, 4)
        mata(md, quem)
        confirma(md, quem)
        espera_p1(md)
        q1, q2, lista2 = personagens(md)
        depois = (q1, q2)[quem - 1]
        assert depois != antes and lista2[depois] == 0 and lista2[antes] == 0, \
            f"morte do {quem}: personagem {antes} -> {depois}, lista {lista2}"
        assert sum(lista2) == sum(lista) - 1, f"morte do {quem}: lista {lista} -> {lista2}"
        pos = md.read(0xFF0DEC, 4) if quem == 1 else md.read(POS2, 4)
        px, py = int.from_bytes(pos[:2], "big"), int.from_bytes(pos[2:], "big")
        assert abs(px - ini1[0]) <= 64 and abs(py - ini1[1]) <= 64, \
            f"morte do {quem}: em {pos.hex()}, não no início do andar {ini1}"
        agora = md.read(POS2, 4) if quem == 1 else md.read(0xFF0DEC, 4)
        perto = all(abs(int.from_bytes(agora[k:k + 2], "big") - int.from_bytes(parceiro[k:k + 2], "big")) <= 32
                    for k in (0, 2))   # a câmera desloca o jogador da RAM em até 32 no meio do quadro
        assert perto, f"morte do {quem}: o parceiro mudou de lugar ({parceiro.hex()} -> {agora.hex()})"
        j1, j2 = md.r16(0xFF0DEE), md.r16(JOG2_PASSOS)
        md.run(60, "UP", "2:UP")
        espera_p1(md)
        if md.r16(0xFF0DEE) == j1:      # a 400% o 1 pode ter chegado a uma parede: para trás
            md.run(60, "DOWN")
            espera_p1(md)
        assert md.r16(0xFF0DEE) != j1 and md.r16(JOG2_PASSOS) > j2, \
            f"depois da morte do {quem} alguém não anda (y1 {j1}->{md.r16(0xFF0DEE)}, passos2 {j2}->{md.r16(JOG2_PASSOS)}, pausa {md.r8(PAUSA)}, ativo {md.r16(ATIVO)})"
        res.append(f"{quem}: {antes}->{depois}")
    return "mortes " + ", ".join(res) + "; voltam ao início, parceiro parado no lugar, os dois andam"


def cena_fora():
    """Sem personagens: só quem morreu sai (não anda, GAME OVER na metade); com os dois fora, fim de jogo e título."""
    md = entra_coop()
    espera_p1(md)
    md.write(LISTA, bytes(5))
    md.w16(0xFF0DE4, 0)
    md.run(300)
    espera_p1(md)
    assert md.r16(FORA) == 1, f"FORA = {md.r16(FORA)} depois da morte do 1 sem personagens"
    y1, j2 = md.r16(0xFF0DEE), md.r16(JOG2_PASSOS)
    md.run(120, "UP", "2:UP")
    espera_p1(md)
    assert md.r16(0xFF0DEE) == y1, "o 1 saiu do jogo e ainda anda"
    assert md.r16(JOG2_PASSOS) > j2, "o 2 parou quando o 1 saiu"
    fb = md.read(0xFF3926, 25 * 320)        # metade 1 do framebuffer: preto (cor 15) e o texto (cor 12)
    cores = set(fb)
    assert cores == {0xFF, 0xCC}, f"metade do 1: cores {sorted(cores)[:8]}"
    md.w16(VIDA2 - 1, 0)
    for _ in range(60):
        md.run(30)
        if md.r16(FORA) == 3:
            break
    else:
        raise AssertionError("o 2 morreu sem personagens e não saiu")
    ate_titulo(md)
    return "1 sem personagens: GAME OVER na metade, não anda, o 2 segue; os dois fora: fim de jogo e título"


ANDAR = 0xFF1028      # andar atual (o mapa é um só para os dois)
ESP_DIR = 0xFFFF70    # 2 w: saída em que cada jogador espera
ELEV = (15 * 256 + 128, 4 * 256 + 128 + 300)   # perto do elevador do andar 1 da parte 1


def poe(md, quem, x, y):
    b = x.to_bytes(2, "big") + y.to_bytes(2, "big")
    if quem == 1:
        md.write(0xFF0DEC, b)
        md.write(OBJ_JOG + 0x20, b)
    else:
        md.write(POS2, b)
        md.write(P2_BUF + 0x150 + 0x20, b)


def cena_elevador():
    """Quem chega primeiro ao elevador para e espera (WAITING FOR PARTNER); com o outro lá, os dois descem."""
    md = entra_coop()
    espera_p1(md)
    poe(md, 1, *ELEV)
    md.run(360, "UP")
    espera_p1(md)
    assert md.r16(ANDAR) == 0, "o 1 desceu sozinho"
    assert md.r16(ESP_DIR) == 2, f"o 1 não está esperando no elevador (ESP_DIR {md.read(ESP_DIR, 4).hex()})"
    fb = md.read(0xFF3926, 25 * 320)
    assert fb.count(0xCC) > 100, "sem o aviso WAITING FOR PARTNER na metade do 1"
    poe(md, 2, *ELEV)
    for _ in range(30):
        md.run(30, "2:UP")
        espera_p1(md)
        if md.r16(ANDAR) == 1:
            break
    else:
        raise AssertionError("os dois no elevador e o andar não mudou")
    md.run(60)
    espera_p1(md)
    d = abs(md.r16(0xFF0DEC) - md.r16(POS2)) + abs(md.r16(0xFF0DEE) - md.r16(POS2 + 2))
    assert d <= 160, f"o 1 não veio junto (distância {d})"
    assert md.r16(ESP_DIR) == 0 and md.r16(ESP_DIR + 2) == 0, "espera ficou marcada"
    # no andar novo cada um continua vendo o outro (o desenho pula objeto de outro andar, +$32)
    for av in (AV1, AV2):
        assert md.r8(md.r32(av) + 0x32) == 1, f"avatar ficou no andar {md.r8(md.r32(av) + 0x32)}"
    md.run(60)                   # a chegada ao andar ainda está na tela
    espera_p1(md)
    st = md.save_state()
    x, y = md.r16(0xFF0DEC), md.r16(0xFF0DEE)
    vistos = 0
    for dx, dy in ((400, 0), (0, 400), (-400, 0), (0, -400)):
        md.load_state(st)
        espera_p1(md)
        poe(md, 2, x + dx, y + dy)
        s0 = md.r16(0xFFFF3A)    # SPR_CONT: sprites desenhados (no andar novo só os avatares)
        md.run(60)
        vistos += (md.r16(0xFFFF3A) - s0) & 0xFFFF
    assert vistos > 0, "no andar 2 nenhum avatar é desenhado"
    return f"1 espera no elevador com o aviso; o 2 chega e os dois vão ao andar 2 juntos e se veem ({vistos} sprites)"


MAPAS, CLASSE = 0xFF7CD6, 0xFF7BC6     # mapas dos andares na RAM (32x32, $400 cada) e byte -> classe


def viagem(md, alvo):
    """Os dois entram no elevador do andar 1 da parte 1 (sobe do 0, desce do 1) até o andar alvo."""
    for _ in range(3):
        espera_p1(md)
        poe(md, 1, *ELEV)
        md.run(360, "UP")
        poe(md, 2, *ELEV)
        for _ in range(30):
            md.run(30, "2:UP")
            espera_p1(md)
            if md.r16(ANDAR) == alvo:
                md.run(200)
                return
    raise AssertionError(f"o elevador não levou ao andar {alvo}")


def se_veem(md):
    """Sprites desenhados com o 2 a 1,5 célula do 1 em cada direção (o andar sem inimigos: só os avatares)."""
    espera_p1(md)
    andar = md.r16(ANDAR)
    q, p = md.r16(0xFF24E8), md.r32(0xFF24EA)
    avs = (md.r32(AV1), md.r32(AV2))
    for _ in range(min(q, 64)):              # outros objetos do andar vão para um andar que não existe
        if p not in avs and md.r8(p + 0x32) == andar:
            md.w8(p + 0x32, 0x7F)
        p = md.r32(p)
    st = md.save_state()
    x, y = md.r16(0xFF0DEC), md.r16(0xFF0DEE)
    vistos = 0
    for dx, dy in ((400, 0), (0, 400), (-400, 0), (0, -400)):
        md.load_state(st)
        espera_p1(md)
        poe(md, 2, x + dx, y + dy)
        s0 = md.r16(0xFFFF3A)                # SPR_CONT
        md.run(60)
        vistos += (md.r16(0xFFFF3A) - s0) & 0xFFFF
    md.load_state(st)
    return vistos


def cena_andares():
    """Os jogadores se veem em todos os andares da parte 1: 0 -> 1 -> 0 pelo elevador e, nos andares
    2-7, trocando o andar pela RAM como o jogo faz ($B910: andar e ponteiro do mapa), cada um
    levado ao início daquele andar (célula de classe $77), sem os inimigos."""
    md = entra_coop()
    md.run(60)
    r = {}
    for alvo in (1, 0):
        viagem(md, alvo)
        for av in (AV1, AV2):
            assert md.r8(md.r32(av) + 0x32) == alvo, f"andar {alvo}: avatar no andar {md.r8(md.r32(av) + 0x32)}"
        r[alvo] = se_veem(md)
        assert r[alvo] > 0, f"andar {alvo} (elevador): não se veem"
    cls = md.read(CLASSE, 256)
    for f in range(2, 8):
        espera_p1(md)
        mapa = bytearray(md.read(MAPAS + f * 0x400, 0x400))
        ini = [i for i, b in enumerate(mapa) if cls[b] == 0x77]
        assert ini, f"andar {f} sem início"
        chao = mapa[ini[0]]
        for i, b in enumerate(mapa):         # inimigos ainda não ativados viram chão
            if 0x29 <= cls[b] <= 0x2B or 0x65 <= cls[b] <= 0x6B:
                mapa[i] = chao
        md.write(MAPAS + f * 0x400, bytes(mapa))
        md.w16(ANDAR, f)
        md.write(0xFF1024, (MAPAS + f * 0x400).to_bytes(4, "big"))
        md.w16(0xFF272A, f)                  # andar da contagem de inimigos (-$58D6)
        cx, cy = ini[0] % 32, ini[0] // 32
        poe(md, 1, cx * 256 + 128, cy * 256 + 128)
        poe(md, 2, cx * 256 + 128, cy * 256 + 128)
        md.run(120)
        espera_p1(md)
        for av in (AV1, AV2):
            assert md.r8(md.r32(av) + 0x32) == f, f"andar {f}: avatar no andar {md.r8(md.r32(av) + 0x32)}"
        r[f] = se_veem(md)
        assert r[f] > 0, f"andar {f}: não se veem"
    return "sprites dos avatares por andar: " + ", ".join(f"{k}: {v}" for k, v in sorted(r.items()))


def cena_parte():
    """Fim de parte em co-op: a parte seguinte começa sem seleção e o 2 guarda personagem, vida e inventário
    (mais o kit da personagem dele, como o 1)."""
    md = entra_coop()
    espera_p1(md)
    md.w16(VIDA2 - 1, 57)
    md.w8(R2_P2 + 7, 0x0B)
    antes = personagens(md)
    inv2 = md.read(R2_P2 + 6, 20)
    md.w16(0xFF2722, 1)          # fim da parte (-$58DE)
    for i in range(80):
        md.run(30)
        if i % 2:                    # telas entre as partes pedem botão
            md.press("START", 3, 1)
        if md.r8(VIDA) == 100 and md.r16(0xFF8000 - 0x58E4) == 1 and md.r16(ATIVO) == 0 and md.r16(JOG_XCEL):
            break
    else:
        raise AssertionError("a parte 2 não começou")
    md.run(120)
    if md.r8(PAUSA) & 1:
        md.press("START", 3, 1)
        md.run(60)
    depois = personagens(md)
    assert depois == antes, f"personagens {antes} -> {depois}"
    assert md.r8(VIDA2) == 57, f"vida do 2 {md.r8(VIDA2)}, era 57"
    # o 2 guarda o inventário e ganha o kit da personagem dele, como o 1 (tabela $F98)
    rom = open(ROM, "rb").read()
    c = antes[1]
    kit = {int.from_bytes(rom[0xF98 + 8 * c + o:0xF9A + 8 * c + o], "big") for o in (0, 4)} - {0}
    novo = md.read(R2_P2 + 6, 20)
    for i in range(5):
        t0, n0 = int.from_bytes(inv2[4 * i:4 * i + 2], "big"), int.from_bytes(inv2[4 * i + 2:4 * i + 4], "big")
        t1, n1 = int.from_bytes(novo[4 * i:4 * i + 2], "big"), int.from_bytes(novo[4 * i + 2:4 * i + 4], "big")
        if t0 == 0 and t1 in kit:    # item do kit que ele não tinha entra num espaço livre
            continue
        assert t1 == t0, f"espaço {i} do 2: tipo {t0} -> {t1}"
        assert n1 >= n0 if t0 in kit else n1 == n0, f"espaço {i} do 2 (tipo {t0}, kit {kit}): {n0:#x} -> {n1:#x}"
    return "parte 2 sem seleção; o 2 manteve personagem, vida 57 e inventário, e ganhou o kit"


def cena_ponto():
    """Mapa: o parceiro é um ponto azul (tile do ponto do jogador, paleta 2) na metade do outro."""
    md = entra_coop()
    espera_p1(md)
    x, y = md.r16(0xFF0DEC), md.r16(0xFF0DEE)
    poe(md, 2, x + 512, y - 768)
    md.run(200)
    sat = md.vram()[0xB800:0xB800 + 80 * 8]
    azuis = [sat[i * 8:i * 8 + 8] for i in range(80) if sat[i * 8 + 4:i * 8 + 6] == b"\xc3\x4f"]
    assert len(azuis) == 2, f"pontos azuis no SAT: {len(azuis)} (esperava 2, um por metade)"
    return "ponto azul do parceiro nas duas metades do mapa"


def cena_aviso():
    """Avisos do painel (HEALTH CONDITION LOW...) não saem por cima do mapa do 1; faixa preta entre as metades."""
    md = entra_coop()
    md.run(120)
    espera_p1(md)

    def caixa():
        v = md.vram()
        return [v[0xC000 + lin * 128 + 4:0xC000 + lin * 128 + 22] for lin in range(20, 24)]

    c0 = caixa()
    md.write(0xFF08CE, (0x1E6F8).to_bytes(4, "big"))   # fila de avisos (-$7732): HEALTH CONDITION LOW
    md.w16(0xFF090E, 1)
    md.run(20)
    assert md.r16(0xFF090E) == 0, "o aviso não saiu da fila"
    assert caixa() == c0, "o aviso escreveu por cima do mapa do jogador 1"
    md.run(300)
    assert caixa() == c0, "a limpeza do aviso escreveu por cima do mapa do jogador 1"
    sat = md.vram()[0xB800:0xB800 + 80 * 8]
    faixa, i = [], 0
    for _ in range(80):                                  # só a cadeia de sprites (o resto da SAT é velho)
        if sat[i * 8 + 4:i * 8 + 6] == b"\xe7\xff":
            faixa.append(int.from_bytes(sat[i * 8:i * 8 + 2], "big") - 128)
        i = sat[i * 8 + 3] & 0x7F
        if i == 0:
            break
    faixa.sort()
    assert faixa == list(range(40, 120, 8)), f"faixa entre as metades: linhas {faixa}"
    return "aviso tocado sem texto sobre o mapa do 1; faixa nas linhas 40-119"


def cena_ritmo():
    """O inimigo não anda mais vezes que a lista de objetos dá passos (limitador do passo 1):
    no co-op a lista roda uma vez por passo, com as duas passadas."""
    md = entra_coop()
    md.run(120)
    espera_p1(md)
    poe_jogador2(md, 4680, 6832, 120)
    p0, ult, movs, quadros = md.r16(INI_PASSOS), None, 0, 0
    for f in range(900):
        md.run(1, "2:X")
        if md.r16(ATIVO) != 0:
            continue
        e = [(x, y) for h, x, y, d in objetos(md) if h == INIMIGO]
        if not e:
            continue
        quadros += 1
        if ult is not None and e[0] != ult:
            movs += 1
        ult = e[0]
    passos = (md.r16(INI_PASSOS) - p0) & 0xFFFF
    assert quadros > 300, "o inimigo não apareceu"
    assert movs <= passos, f"inimigo se moveu {movs} vezes em {passos} passos da lista"
    return f"inimigo: {movs} movimentos em {passos} passos da lista"


VIDA_W = 0xFF0DE4       # vida (w) do jogador ativo
VIDA_T1, VIDA_T2 = 0x395, 0x5D8   # tiles da caixa 99: jogador 1 (e 1P) e jogador 2 (coop.asm)
_ROM_ORIG = None


def vida_esperada(h):
    """Os 2 tiles que $D98E desenha para a vida h: (h*100-1)/100, cor pela faixa, fonte em $16E618."""
    global _ROM_ORIG
    if _ROM_ORIG is None:
        _ROM_ORIG = (RAIZ / "roms/Zero Tolerance (USA, Europe) (Rev A).bin").read_bytes()
    h = max(0, min(100, h))
    d = max(0, h * 100 - 1) // 100
    c = (0x77777777 if d > 80 else 0x76767676 if d > 60 else 0x66666666 if d > 40
         else 0x65656565 if d > 20 else 0x55555555)
    c3 = ((c >> 4) | (c << 28)) & 0xFFFFFFFF
    out = b""
    for dig in (d // 10, d % 10):
        g = _ROM_ORIG[0x16E618 + dig * 32:0x16E618 + dig * 32 + 32]
        for k in range(8):
            out += (int.from_bytes(g[k * 4:k * 4 + 4], "big") | (c if k % 2 == 0 else c3)).to_bytes(4, "big")
    return out


def caixa_vida(md, tile):
    return md.vram()[tile * 32:tile * 32 + 64]


def cena_vida_1p():
    """1P: dano de verdade muda o número da caixa 99 (o jogo desenhava num tile da vista larga)."""
    import random
    md = novo()
    entra_no_jogo(md)
    md.w8(0xFF0014, md.r8(0xFF0014) & 0xFD)  # sem Steve Mode: o passeio ao acaso é o de sempre
    md.run(60)
    assert caixa_vida(md, VIDA_T1) == vida_esperada(md.r16(VIDA_W)), "caixa 99 errada no começo"
    rnd, f = random.Random(1), 0
    while md.r16(VIDA_W) >= 100:
        assert f < 60000, "não levou dano"
        a = rnd.choice([("UP",), ("UP", "B"), ("LEFT",), ("RIGHT",), ("B",)])
        n = rnd.randint(10, 60)
        md.run(n, *a)
        f += n
    md.run(30)
    h = md.r16(VIDA_W)
    assert caixa_vida(md, VIDA_T1) == vida_esperada(h), f"vida {h} e a caixa não mudou"
    return f"dano no quadro {f}: vida {h}, caixa 99 com {max(0, h * 100 - 1) // 100}"


def cena_vida():
    """Co-op: cada metade mostra a vida do seu jogador, também depois da pausa de cada um."""
    md = entra_coop()
    md.run(60)
    v2 = P2_BUF + (VIDA_W - R1_INI)

    def confere(quando):
        espera_p1(md)
        h1, h2 = md.r16(VIDA_W), md.r16(v2)
        assert caixa_vida(md, VIDA_T1) == vida_esperada(h1), f"{quando}: caixa do 1 sem a vida {h1}"
        assert caixa_vida(md, VIDA_T2) == vida_esperada(h2), f"{quando}: caixa do 2 sem a vida {h2}"
        v = md.vram()
        cel = [int.from_bytes(v[0xC000 + 3 * 128 + c * 2:0xC000 + 3 * 128 + c * 2 + 2], "big") for c in (21, 22, 60, 61)]
        assert cel == [0xE000 + VIDA_T2, 0xE001 + VIDA_T2, 0xE000 + VIDA_T1, 0xE001 + VIDA_T1], \
            f"{quando}: células da caixa 99 {[hex(x) for x in cel]}"
    confere("começo")
    espera_p1(md)
    md.w16(VIDA_W, 70)
    md.w16(v2, 40)
    md.run(30)
    confere("vidas 70 e 40")
    for pref in ("2:", ""):
        md.run(24, pref + "START"); md.run(60)
        assert md.r8(PAUSA) & 1, "não pausou"
        md.run(24, pref + "START"); md.run(180)
        confere(f"pausa do {pref or '1:'}")
    return "caixas 99 com 69 e 39, também depois das duas pausas"


def cena_municao():
    """O número de munição de cada um vai para o espaço dele: o tiro do 2 não mexe no do 1.
    Com o Steve Mode desligado (com ele a pistola não gasta)."""
    md = novo()
    ate_titulo(md)
    md.w8(0xFF0014, md.r8(0xFF0014) & ~2)   # Steve Mode: Off (steve.asm)
    md.run(30)
    escolhe(md, 2)
    entra_no_jogo(md)
    md.run(60)
    r2 = P2_BUF + (0xFF0EB6 - R1_INI) - 0xFF1030

    def jan(base):
        espera_p1(md)
        return md.vram()[base:base + 0x200]

    def tiro(bt):
        for _ in range(10):
            antes = md.r8(0xFF1038 + (r2 if bt == "2:B" else 0))
            md.run(10, bt)
            md.run(60)
            espera_p1(md)
            if md.r8(0xFF1038 + (r2 if bt == "2:B" else 0)) < antes:
                return
        raise AssertionError(f"{bt} não gastou munição")
    for _ in range(3):
        tiro("B")
    j1 = jan(0x9600)
    for _ in range(3):
        tiro("2:B")
        assert jan(0x9600) == j1, "o tiro do 2 mudou o espaço do 1"
    m1, m2 = md.r8(0xFF1038), md.r8(0xFF1038 + r2)
    assert m1 == m2 == 3, f"munição {m1} e {m2}"
    assert jan(0x7BC * 32) == j1, "espaço do 2 não mostra a munição dele"
    return "3 tiros de cada: espaços com 3 e 3; o do 1 não muda com o tiro do 2"


CENAS = {"titulo": cena_titulo, "controle2": cena_controle2, "jogador2": cena_jogador2,
         "inimigos": cena_inimigos, "fogo_amigo": cena_fogo_amigo,
         "pausa": cena_pausa, "selecao": cena_selecao, "em_uso": cena_em_uso, "morte": cena_morte,
         "fora": cena_fora, "elevador": cena_elevador, "andares": cena_andares, "parte": cena_parte, "ponto": cena_ponto, "aviso": cena_aviso, "ritmo": cena_ritmo,
         "vida_1p": cena_vida_1p, "vida": cena_vida, "municao": cena_municao}


def main():
    if len(sys.argv) > 2 and sys.argv[2] in CENAS:
        print(CENAS[sys.argv[2]]())
        return 0
    falhou = False
    for nome in CENAS:
        r = subprocess.run([sys.executable, __file__, ROM, nome], capture_output=True, text=True)
        saida = (r.stdout.strip() or r.stderr.strip().splitlines()[-1] if (r.stdout or r.stderr) else "")
        print(f"[{'ok' if r.returncode == 0 else 'FALHOU'}] {nome}: {saida}")
        falhou |= r.returncode != 0
    return 1 if falhou else 0


if __name__ == "__main__":
    sys.exit(main())
