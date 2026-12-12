"""Teste do passo 0 (versão de teste): inimigos a ritmo fixo, resto livre.

Rodar:  python projetos\\zero-tolerance\\testes\\teste_inimigos.py [ROM]
Para cada CPU (100, 400, 500%): boota, entra no 1º andar, joga 40 s com entrada fixa
(andar, girar, atirar) e confere:
- o laço não travou (quadros de lógica continuam subindo, sem exceção);
- a lista de objetos anda no máximo a ~13,3 passos/s (INI_PASSO = 18; era 17,1) (INI_PASSOS em $FFFF02);
- a 100% a lista anda a cada quadro de lógica (igual ao original).
Sai 0 se passou, 1 se falhou.
"""
import random
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "ferramentas"))
from mdtest import MD  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else str(RAIZ / "projetos/zero-tolerance/build/mod.bin")

QUADRO_LOG = 0xFF0EB6
ANIM = 0xFFBE5C
JOG_XCEL = 0xFF0E06
VIDA = 0xFF0DE5
INI_PASSOS = 0xFFFF02


def uma(oc: str) -> str:
    md = MD(ROM, pad=3, opcoes={"genesis_plus_gx_overclock": oc})
    i = 0
    while True:
        md.press("A" if i % 2 else "START", 3, 1)
        md.run(57)
        i += 1
        if md.r8(VIDA) == 100 and md.r16(JOG_XCEL):  # a taxa da animação muda com a vista larga
            break
        assert i < 200, f"{oc}%: não entrou no jogo"
    if md.r16(0xFF86D6) & 1:  # o último START pode ter pausado
        md.press("START", 3, 1)
    md.run(300)  # overclock do núcleo só pega depois de ~100 quadros
    rnd = random.Random(7)
    acoes = []
    while len(acoes) < 2400:
        acoes += [rnd.choice([("UP",), ("UP", "B"), ("LEFT",), ("RIGHT",), ("UP", "LEFT"), ("DOWN",), ("B",)])] * rnd.randint(10, 60)
    c0, p0, n = md.r16(QUADRO_LOG), md.r16(INI_PASSOS), 0
    parado = 0
    ult = c0
    for f in range(2400):
        md.run(1, *acoes[f])
        n += 1
        c = md.r16(QUADRO_LOG)
        parado = parado + 1 if c == ult else 0
        ult = c
        assert parado < 600, f"{oc}%: laço parado há 10 s no quadro {f}"
        if md.r8(VIDA) == 0:
            break
    logica = ((md.r16(QUADRO_LOG) - c0) & 0xFFFF) * 60 / n
    passos = ((md.r16(INI_PASSOS) - p0) & 0xFFFF) * 60 / n
    assert passos <= 13.8, f"{oc}%: inimigos a {passos:.1f} passos/s (> 13,3)"
    if oc == "100":
        assert abs(passos - logica) < 0.2, f"100%: lista {passos:.1f}/s x lógica {logica:.1f}/s"
    return f"{oc}%: {n} quadros, lógica {logica:.1f}/s, inimigos {passos:.1f} passos/s, vida {md.r8(VIDA)}"


def main():
    if len(sys.argv) > 2:  # processo filho: um MD por processo
        print(uma(sys.argv[2]))
        return
    falhou = False
    for oc in ("100", "400", "500"):
        r = subprocess.run([sys.executable, __file__, ROM, oc], capture_output=True, text=True)
        print((r.stdout or r.stderr).strip().splitlines()[-1])
        falhou |= r.returncode != 0
    print("FALHOU" if falhou else "OK")
    sys.exit(1 if falhou else 0)


if __name__ == "__main__":
    try:
        main()
    except AssertionError as e:
        print(f"FALHOU: {e}")
        sys.exit(1)
