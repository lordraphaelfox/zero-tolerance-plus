"""Teste da troca de arma nos dois sentidos (patch/troca.asm) no co-op, núcleo Wide.

(O 1P está no teste_controle.py, cena moderno.) No co-op, o controle 2: A roda o carrossel
do jogador 2 para a direita, C volta, MODE pula; o jogador 1 não muda.
Rodar:  python projetos\\zero-tolerance\\testes\\teste_troca.py [ROM]   (MD_OC=400 para 400%)
Sai 0 se passou, 1 se falhou.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import teste_coop as tc  # noqa: E402

CARROSSEL = 0xFF104A
ALTURA = 0xFF0E1A
C2 = tc.P2_BUF + (0xFF0EB6 - tc.R1_INI) + (CARROSSEL - 0xFF1030)
ALT2 = tc.P2_BUF + (ALTURA - tc.R1_INI)


def ler(md):
    tc.espera_p1(md)
    return list(md.read(CARROSSEL, 5)), list(md.read(C2, 5))


def main():
    md = tc.entra_coop()
    md.run(60)
    o1, o2 = ler(md)
    md.press("2:A", 10, 1)
    md.run(40)
    d1, d2 = ler(md)
    assert d1 == o1, f"o A do controle 2 mexeu no jogador 1: {o1} -> {d1}"
    assert d2 == o2[-1:] + o2[:-1], f"A do controle 2 não rodou para a direita: {o2} -> {d2}"
    md.press("2:C", 10, 1)
    md.run(40)
    assert ler(md) == (o1, o2), "C do controle 2 não desfez a troca"
    md.press("2:MODE", 10, 1)
    alt = 0
    for _ in range(60):
        md.run(1)
        tc.espera_p1(md)
        v = md.r16(ALT2)
        alt = max(alt, v if v < 0x8000 else 0)
    assert alt > 0, "MODE do controle 2 não pulou"
    print(f"controle 2: A {o2} -> {d2}, C volta, MODE pula (altura {alt}); jogador 1 parado")
    return 0


if __name__ == "__main__":
    sys.exit(main())
