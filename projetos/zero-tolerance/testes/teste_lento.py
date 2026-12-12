"""Teste do Steve Mode mais lento (patch/lento.asm), núcleo Genesis Plus GX Wide.

Rodar:  python projetos\\zero-tolerance\\testes\\teste_lento.py [ROM] [CENA]
Com MD_OC=400 roda com overclock de 400%.

Mede as velocidades que o jogo persegue segurando o botão (alvos de andar $FF0E84, strafe
$FF0E88 e giro $FF0E80, já com a divisão do agachado em $DC16), do mesmo estado, com o Steve
Mode desligado e ligado:
- 1p: moderno e clássico, em pé: andar e strafe a 1/3, giro a 1/2; agachado: andar a 1/9 do
  em pé sem Steve, giro a 1/2.
- coop: o jogador 2 (controle 2) também fica a 1/3; com o Steve desligado, igual ao original.
Sai 0 se passou, 1 se falhou.
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import teste_coop as tc  # noqa: E402

ROM = tc.ROM
OPC = 0xFF0014          # byte: bit 0 moderno, bit 1 Steve Mode
GIRO, ANDAR, LADO = 0xFF0E80, 0xFF0E84, 0xFF0E88    # alvos que o jogo suaviza
AGACHA, TAGACHA = 0xFF0E1C, 0xFF0E24


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def opc(md, moderno, steve):
    b = md.r8(OPC) & ~3
    md.w8(OPC, b | (1 if moderno else 0) | (2 if steve else 0))


def mede(md, st, moderno, steve, agachado, quadros=30):
    """{andar, lado, giro} atuais depois de segurar cada botão (do mesmo estado)."""
    r = {}
    frente = ["UP"]
    lado = ["RIGHT"] if moderno else ["A", "RIGHT"]
    giro = ["Z"] if moderno else ["RIGHT"]
    for nome, end, bts in (("andar", ANDAR, frente), ("lado", LADO, lado), ("giro", GIRO, giro)):
        md.load_state(st)
        tc.espera_p1(md)
        opc(md, moderno, steve)
        for _ in range(quadros):
            if agachado:
                md.w16(AGACHA, 0xFFF0)
                md.w16(TAGACHA, 0x63)
            md.run(1, *bts)
        tc.espera_p1(md)
        r[nome] = abs(s16(md.r16(end)))
    return r


def perto(v, alvo, tol=1):
    return abs(v - alvo) <= tol


def cena_1p():
    md = tc.novo()
    tc.ate_titulo(md)
    md.run(30)
    tc.escolhe(md, 1)
    tc.entra_no_jogo(md)
    md.run(200)              # overclock só vale depois de ~150 quadros
    st = md.save_state()
    linhas = []
    for moderno in (True, False):
        nome = "moderno" if moderno else "clássico"
        off = mede(md, st, moderno, False, False)
        on = mede(md, st, moderno, True, False)
        assert off["andar"] >= 38 and off["lado"] >= 38 and off["giro"] >= 15, f"{nome} sem Steve: {off}"
        assert perto(on["andar"], off["andar"] // 3), f"{nome} andar {on['andar']} x {off['andar']}/3"
        assert perto(on["lado"], off["lado"] // 3), f"{nome} strafe {on['lado']} x {off['lado']}/3"
        assert perto(on["giro"], off["giro"] // 2), f"{nome} giro {on['giro']} x {off['giro']}/2"
        ag = mede(md, st, moderno, True, True)
        ag_off = mede(md, st, moderno, False, True)
        assert perto(ag["andar"], off["andar"] // 9), f"{nome} agachado anda {ag['andar']} x {off['andar']}/9"
        assert perto(ag["giro"], off["giro"] // 2), f"{nome} agachado gira {ag['giro']}"
        esperado = off["andar"] // 3 if moderno else off["andar"] // 2
        assert perto(ag_off["andar"], esperado), f"{nome} agachado sem Steve mudou: {ag_off['andar']}"
        linhas.append(f"{nome}: sem {off['andar']}/{off['lado']}/{off['giro']}, com {on['andar']}/{on['lado']}/"
                      f"{on['giro']}, agachado {ag['andar']}/{ag['giro']}")
    return "; ".join(linhas)


def cena_coop():
    md = tc.entra_coop()
    md.run(200)
    tc.espera_p1(md)
    st = md.save_state()
    r = {}
    for steve in (False, True):
        md.load_state(st)
        tc.espera_p1(md)
        opc(md, True, steve)
        md.run(90, "2:UP")
        tc.espera_p1(md)
        r[steve] = abs(s16(md.r16(tc.P2_BUF + (ANDAR - tc.R1_INI))))
        assert abs(s16(md.r16(ANDAR))) <= 1, "o jogador 1 andou com o controle 2"
    assert r[False] >= 38 and perto(r[True], r[False] // 3), f"jogador 2: sem {r[False]}, com {r[True]}"
    return f"jogador 2 anda a {r[True]} com o Steve Mode, {r[False]} sem"


CENAS = {"1p": cena_1p, "coop": cena_coop}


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
