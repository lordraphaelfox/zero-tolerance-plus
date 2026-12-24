"""Teste do Steve Mode (patch/steve.asm), núcleo Genesis Plus GX Wide.

Rodar:  python projetos\\zero-tolerance\\testes\\teste_steve.py [ROM] [CENA]
Cada cena roda num processo. Com MD_OC=400 roda com overclock de 400%.

Cenas:
- menu: liga em On; linha "Steve Mode" (item 2) entre Controls e Music; A troca; Music,
  Voice e Sound Test continuam com a ação certa; Exit no item 6; a opção vale no jogo.
- seta: em cada um dos 7 itens a seta aponta para a linha do texto do item, como no original.
- dano: um acerto de verdade, repetido do mesmo estado com a opção desligada e ligada: a
  vida cai o dobro com ela ligada; o acerto zera a contagem dos 5 s.
- regen: 5 s (300 VBlanks) sem acerto e a vida sobe de 20 a 100 em ~1,6 s; pausa não conta;
  desligado não regenera; a caixa 99 mostra a vida nova.
- pistola: a pistola começa com 99 (desenhado igual ao 99 do próprio jogo) e não gasta.
- kit: as personagens 3 e 4 (sem pistola no kit) ganham uma com 99; com Off, não.
- coop: os dois jogadores regeneram cada um no seu tempo e a caixa de cada metade acompanha;
  a pistola do 2 também fica em 99.
Sai 0 se passou, 1 se falhou.
"""
import os
import random
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import teste_coop as tc  # noqa: E402  (mesma ROM e mesmo núcleo)

ROM = tc.ROM
OPC = 0xFF0014          # byte: bit 0 moderno, bit 1 Steve Mode
MENU = 0xFF2704
VIDA = tc.VIDA_W
STV_T = 0xFFFF84
STV_ACC = 0xFFFF88
INV = 0xFF1036          # 5 registros (tipo.w, munição.w)
PISTOLA = 8


def steve(md, liga):
    b = md.r8(OPC)
    md.w8(OPC, (b | 2) if liga else (b & ~2))


def ate_vb(md, cond, limite):
    """Roda até cond(md); devolve os VBlanks (quadros do mdtest) que levou."""
    for f in range(limite):
        if cond(md):
            return f
        md.run(1)
    raise AssertionError("não aconteceu em %d quadros" % limite)


def cena_menu():
    md = tc.novo()
    tc.ate_titulo(md)
    md.run(30)
    tc.escolhe(md, 3)
    md.press_until(lambda m: m.r16(MENU) == 6, "START", 600)
    md.run(60)
    assert md.r16(MENU) == 6, f"menu não abriu no Exit (item {md.r16(MENU)})"
    assert md.r8(OPC) & 2, "o jogo não ligou com o Steve Mode em On"
    # textos: plano A (nome) nas linhas 6, 8, 10, 12, 14, 16 e 18, coluna 10
    v = md.vram()
    linha = [int.from_bytes(v[0xC000 + r * 128 + 20:0xC000 + r * 128 + 22], "big") for r in (6, 8, 10, 12, 14, 16, 18)]
    assert all(linha), f"linhas do menu vazias: {[hex(x) for x in linha]}"
    vistos = []
    for _ in range(4):
        md.press("UP", 3, 1)
        md.run(30)
        vistos.append(md.r16(MENU))
    assert vistos == [5, 4, 3, 2], f"cursor subindo: {vistos}"
    md.press("A", 10, 1)
    md.run(30)
    assert not md.r8(OPC) & 2, "A no Steve Mode não desligou"
    assert md.r8(OPC) & 1, "mexeu no Controls"
    som = md.r16(OPC) & 0xF
    md.press("UP", 3, 1)        # Music: o item 3 agora
    md.run(30)
    md.press("DOWN", 3, 1)
    md.run(30)
    md.press("DOWN", 3, 1)
    md.run(30)
    assert md.r16(MENU) == 3
    md.press("A", 10, 1)
    md.run(30)
    assert md.r16(OPC) & 0xF == som ^ 1, "A no item 3 não trocou a música"
    md.press("A", 10, 1)
    md.run(30)
    assert md.r16(OPC) & 0xF == som
    md.press("DOWN", 3, 1)
    md.run(30)
    md.press("A", 10, 1)
    md.run(30)
    assert md.r16(OPC) & 0xF == som ^ 2, "A no item 4 não trocou a voz"
    md.press("A", 10, 1)
    md.run(30)
    for _ in range(2):
        md.press("DOWN", 3, 1)
        md.run(30)
    assert md.r16(MENU) == 6
    md.press("DOWN", 3, 1)
    md.run(30)
    assert md.r16(MENU) == 0, "baixo no Exit não voltou ao Password"
    md.press("UP", 3, 1)
    md.run(30)
    assert md.r16(MENU) == 6, "cima no Password não foi ao Exit"
    md.press("START", 3, 1)     # START no Exit sai das opções
    md.run(120)
    md.press_until(lambda m: m.r16(tc.TIT_CURSOR) == 1, "UP", 900)
    md.press("START", 3, 1)
    tc.entra_no_jogo(md)
    assert not md.r8(OPC) & 2, "Off não chegou ao jogo"
    md.w16(VIDA, 20)
    md.run(700)
    assert md.r16(VIDA) == 20, "regenerou com o Steve Mode em Off"
    return f"menu: On ao ligar, itens {vistos}, A troca, Music/Voice certos, Off vale no jogo"


def seta_y(md):
    """y na tela do sprite da seta (tile $4AE), pela SAT da VRAM ($B800)."""
    v, i, ys = md.vram(), 0, []
    for _ in range(80):
        e = v[0xB800 + i * 8:][:8]
        if int.from_bytes(e[4:6], "big") & 0x7FF == 0x4AE:
            ys.append((int.from_bytes(e[:2], "big") & 0x3FF) - 128)
        i = e[3] & 0x7F
        if not i:
            break
    assert len(ys) == 1, f"setas na tela: {ys}"
    return ys[0]


def cena_seta():
    md = tc.novo()
    tc.ate_titulo(md)
    md.run(30)
    tc.escolhe(md, 3)
    md.press_until(lambda m: m.r16(MENU) == 6, "START", 600)
    md.run(60)
    # linhas (de 16 px) com texto na coluna 10 do plano A, na ordem dos itens
    v = md.vram()
    linhas = [r * 8 for r in range(0, 28, 2) if int.from_bytes(v[0xC000 + r * 128 + 20:][:2], "big") & 0x7FF]
    assert len(linhas) == 7, f"linhas de texto: {linhas}"
    vistos = {}
    for _ in range(7):
        vistos[md.r16(MENU)] = seta_y(md)
        md.press("UP", 3, 1)
        md.run(30)
    esperado = {i: y + 4 for i, y in enumerate(linhas)}     # +4: o do cartucho original
    assert vistos == esperado, f"seta em {vistos}, texto pede {esperado}"
    return f"seta na linha do texto nos 7 itens: {[vistos[i] for i in range(7)]}"


def cena_dano():
    md = tc.novo()
    tc.entra_no_jogo(md)
    steve(md, False)        # a busca do acerto anda na velocidade normal (lento.asm)
    md.run(60)
    rnd, f = random.Random(1), 0
    while True:
        st = md.save_state()
        a = rnd.choice([("UP",), ("UP", "B"), ("LEFT",), ("RIGHT",), ("B",)])
        n = rnd.randint(10, 60)
        v0 = md.r16(VIDA)
        md.run(n, *a)
        f += n
        if md.r16(VIDA) < v0:
            break
        assert f < 60000, "não levou dano"
    quedas = {}
    # desligado acha o quadro do acerto; ligado repete o caminho desligado até 2 quadros antes
    # e só então liga (com o Steve Mode o jogador anda mais devagar, lento.asm)
    md.load_state(st)
    steve(md, False)
    v0 = md.r16(VIDA)
    for k in range(n):
        md.run(1, *a)
        if md.r16(VIDA) < v0:
            break
    quedas[False] = v0 - md.r16(VIDA)
    md.load_state(st)
    steve(md, False)
    v0 = md.r16(VIDA)
    md.run(max(0, k - 2), *a)
    steve(md, True)
    for _ in range(8):
        md.run(1, *a)
        if md.r16(VIDA) < v0:
            break
    quedas[True] = v0 - md.r16(VIDA)
    t = md.r16(STV_T)
    assert quedas[False] > 0, f"desligado não levou o mesmo acerto: {quedas}"
    assert quedas[True] == 2 * quedas[False], f"queda desligado/ligado {quedas}"
    assert t < 30, f"acerto não zerou a contagem ({t})"
    return f"acerto no quadro {f}: vida -{quedas[False]} desligado, -{quedas[True]} ligado; contagem {t}"


def mede_regen(md, vida_ini=20):
    """Simula um acerto agora (vida e contagem); devolve (VBlanks até subir, VBlanks até 100)."""
    md.w16(VIDA, vida_ini)
    md.w16(STV_T, 0)
    md.w16(STV_ACC, 0)
    t1 = ate_vb(md, lambda m: m.r16(VIDA) > vida_ini, 900)
    t2 = ate_vb(md, lambda m: m.r16(VIDA) >= 100, 900)
    return t1, t2


def cena_regen():
    md = tc.novo()
    tc.entra_no_jogo(md)
    md.run(60)
    t1, t2 = mede_regen(md)
    # o jogo só olha a cada quadro dele (até ~10 VBlanks a 100% na vista larga)
    assert 295 <= t1 <= 330, f"começou a regenerar em {t1} VBlanks (esperado ~300)"
    assert 80 <= t2 <= 115, f"80 de vida em {t2} VBlanks (esperado ~96)"
    md.run(30)
    assert md.r16(VIDA) == 100, "passou de 100"
    assert tc.caixa_vida(md, tc.VIDA_T1) == tc.vida_esperada(100), "caixa 99 não acompanhou"
    # pausa não conta
    md.w16(VIDA, 20)
    md.w16(STV_T, 0)
    md.run(100)
    md.run(24, "START")
    md.run(60)
    assert md.r8(tc.PAUSA) & 1, "não pausou"
    md.run(600)
    md.run(24, "START")
    md.run(60)
    assert not md.r8(tc.PAUSA) & 1, "não despausou"
    assert md.r16(VIDA) == 20, f"regenerou durante a pausa ({md.r16(VIDA)})"
    t3 = ate_vb(md, lambda m: m.r16(VIDA) > 20, 600)
    assert t3 >= 100, f"depois da pausa regenerou em {t3} VBlanks (a pausa contou)"
    md.run(300)
    h = md.r16(VIDA)
    assert tc.caixa_vida(md, tc.VIDA_T1) == tc.vida_esperada(h), f"caixa 99 sem a vida {h}"
    return f"regen: começa em {t1} VBlanks, 20->100 em {t2}; pausa de 10 s não contou ({t3} depois)"


def pistolas(md, base=INV):
    return [(i, md.r16(base + 4 * i + 2)) for i in range(5) if md.r16(base + 4 * i) == PISTOLA]


def janela(md, i):
    b = 0x9600 + i * 0x200
    return md.vram()[b:b + 0x200]


def cena_pistola():
    # referência: o 99 desenhado pelo próprio jogo (Steve Mode desligado, munição 100, um tiro)
    md = tc.novo()
    tc.entra_no_jogo(md)
    steve(md, False)
    p = pistolas(md)
    assert p, "sem pistola no inventário inicial"
    i = p[0][0]
    assert md.r8(0xFF104A) == i, "a pistola não é a arma na mão"
    md.w16(INV + 4 * i + 2, 0x6400)
    for _ in range(10):
        md.run(10, "B")
        md.run(60)
        if md.r16(INV + 4 * i + 2) < 0x6400:
            break
    assert md.r16(INV + 4 * i + 2) == 0x6300, "tiro não gastou"
    ref = janela(md, i)
    md.close()
    md = tc.novo()
    tc.entra_no_jogo(md)
    md.run(30)
    assert pistolas(md) == [(i, 0x6300)], f"pistola ao entrar: {pistolas(md)}"
    assert janela(md, i) == ref, "o espaço da pistola não mostra 99"
    for _ in range(12):
        md.run(10, "B")
        md.run(40)
    assert pistolas(md) == [(i, 0x6300)], f"pistola depois de 12 tiros: {pistolas(md)}"
    assert janela(md, i) == ref, "o número da pistola mudou com os tiros"
    return f"pistola no espaço {i}: 99 ao entrar e depois de 12 tiros"


def vida_de(m, jogador):
    """Vida do jogador 0/1 esteja ele na RAM do jogo ou no P2_BUF (co-op)."""
    ativo = m.r16(tc.ATIVO)
    assert not ativo & 2, "leitura no meio do TrocaJogador: as vidas podem estar trocadas"
    fora = (ativo & 1) != jogador
    return m.r16(tc.P2_BUF + (VIDA - tc.R1_INI) if fora else VIDA)


def vida_acima(m, jogador, v):
    """Vida do jogador acima de v; no meio da troca (ATIVO bit 1, visto a 500%) não responde: olha no próximo VBlank."""
    return not m.r16(tc.ATIVO) & 2 and vida_de(m, jogador) > v


def entra_com(md, pers):
    """Jogo 1P escolhendo a personagem pers na seleção ($C6362: cursor = personagem em $FF1030)."""
    for i in range(200):
        if md.r16(0xFF2704) == 0xE082:   # a seleção grava isso ao abrir
            break
        md.press(("A", "START")[i % 2], 3, 1)
        md.run(57)
    else:
        raise AssertionError("seleção não abriu")
    md.run(60)
    md.w16(0xFF1030, pers)
    tc.entra_no_jogo(md)


def cena_kit():
    """Personagens 3 e 4 (sem pistola no kit) ganham a pistola 99 com o Steve Mode; sem ele, não."""
    r = []
    for pers in (3, 4):
        for liga in (True, False):
            md = tc.novo()
            tc.ate_titulo(md)
            steve(md, liga)
            md.run(30)
            tc.escolhe(md, 1)
            entra_com(md, pers)
            assert md.r16(0xFF1030) == pers, f"entrou com a personagem {md.r16(0xFF1030)}"
            md.run(30)
            p = pistolas(md)
            if liga:
                assert len(p) == 1 and p[0][1] == 0x6300, f"personagem {pers}, Steve On: pistolas {p}"
            else:
                assert not p, f"personagem {pers}, Steve Off: pistola {p}"
            r.append(f"{pers}/{'On' if liga else 'Off'}: {len(p)}")
            md.close()
    return "pistola no kit: " + ", ".join(r)


def cena_coop():
    md = tc.entra_coop()
    md.run(60)
    v2 = tc.P2_BUF + (VIDA - tc.R1_INI)
    r2 = tc.P2_BUF + (0xFF0EB6 - tc.R1_INI) - 0xFF1030
    tc.espera_p1(md)
    p2 = pistolas(md, INV + r2)
    assert p2 and all(c == 0x6300 for _, c in p2), f"pistola do 2: {p2}"
    tc.espera_p1(md)
    md.w16(VIDA, 20)
    md.w16(v2, 50)
    md.w16(STV_T, 0)
    md.w16(STV_T + 2, 0)
    md.w16(STV_ACC, 0)
    md.w16(STV_ACC + 2, 0)
    md.run(200)
    tc.espera_p1(md)
    assert (md.r16(VIDA), md.r16(v2)) == (20, 50), "regenerou antes dos 5 s"
    md.w16(STV_T + 2, 0)        # acerto no 2 aos 200: o 1 regenera antes
    t1 = ate_vb(md, lambda m: vida_acima(m, 0, 20), 400)
    assert vida_de(md, 1) == 50, "o 2 regenerou junto com o 1"
    t2 = ate_vb(md, lambda m: vida_acima(m, 1, 50), 400)
    ate_vb(md, lambda m: vida_acima(m, 0, 99) and vida_acima(m, 1, 99), 600)
    md.run(30)
    tc.espera_p1(md)
    assert tc.caixa_vida(md, tc.VIDA_T1) == tc.vida_esperada(100), "caixa do 1"
    assert tc.caixa_vida(md, tc.VIDA_T2) == tc.vida_esperada(100), "caixa do 2"
    assert 280 <= 200 + t1 <= 330 and 280 <= t1 + t2 <= 330, f"1 em {200 + t1}, 2 em {t1 + t2} VBlanks"
    return f"co-op: o 1 regenera em {200 + t1} VBlanks, o 2 em {t1 + t2} depois do acerto dele; caixas em 99"


CENAS = {"menu": cena_menu, "seta": cena_seta, "dano": cena_dano, "regen": cena_regen,
         "pistola": cena_pistola, "kit": cena_kit, "coop": cena_coop}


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
