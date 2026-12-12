"""Gera titulo2p.inc: tiles do texto "2 PLAYERS" do menu do título (passo 3).

As letras do título são sprites de 8x13 px (contorno 12, miolo 1, brilho 7) que encostam
umas nas outras; recortar as de START/OPTIONS dá defeito, então as oito foram desenhadas à mão
no mesmo estilo (copiando o desenho das que existem). Sprites: "2" (1x2 tiles), "PLAY" (4x2), "ERS" (3x2),
tiles em ordem de coluna (como o VDP lê um sprite).
Uso: python gerar_titulo2p.py
"""
from pathlib import Path

COR = {" ": 0, ".": 1, "#": 7, "C": 12}


def desenho(linhas):
    g = [[COR[ch] for ch in l.ljust(8)] for l in linhas]
    return g + [[0] * 8 for _ in range(16 - len(g))]


DOIS = desenho([" CCCCCC ", "C#....#C", "C.#CC#.C", " C  C..C", "    C..C", "   C#.#C", "  C#.#C ",
                " C#.#C  ", "C#.#C   ", "C..C    ", "C..CCCCC", "C#....#C", "CCCCCCCC"])
L = desenho([" CCCC   ", "C#..#C  ", " C..C   ", " C..C   ", " C..C   ", " C..C   ", " C..C   ",
             " C..C   ", " C..C   ", " C..C CC", " C..CC#C", "C#....#C", " CCCCCC "])
Y = desenho(["CCC  CCC", "C#.CC.#C", "C..CC..C", "C..CC..C", "C#.CC.#C", " C#..#C ", "  C..C  ",
             "  C..C  ", "  C..C  ", "  C..C  ", "  C..C  ", " C#..#C ", "  CCCC  "])
E = desenho([" CCCCCC ", "C#....#C", "C..CCCC ", "C..C    ", "C..C    ", "C..CCC  ", "C....#C ",
             "C..CCC  ", "C..C    ", "C..C    ", "C..CCCC ", "C#....#C", " CCCCCC "])
P = desenho(["CCCCCC  ", "C#....#C", "C..C#.#C", "C..CC..C", "C..CC..C", "C..C#.#C", "C....#C ",
             "C..CCC  ", "C..C    ", "C..C    ", "C..C    ", "C#..#C  ", " CCCC   "])
A = desenho(["   CC   ", "  C#.C  ", "  C..C  ", "  C..#C ", " C##.#C ", " C.C..C ", " C.C..C ",
             "C##C..#C", "C#....#C", "C.CCC..C", "C.C C..C", "C#C C#.C", "CCC  CCC"])
R = desenho(["CCCCCC  ", "C#....#C", "C..C#.#C", "C..CC..C", "C..CC..C", "C..C#.#C", "C....#C ",
             "C...#C  ", "C..#.C  ", "C..C#.C ", "C..CC#.C", "C#.CC#.C", "CCC CCC "])
S = desenho(["  CCCCC ", " C#..#.C", "C#.#C..C", "C..C C#C", "C..C  C ", "C#..CC  ", " C#..#C ",
             "  CC..#C", " C  C..C", "C#C C..C", "C..C#.#C", "C.#..#C ", " CCCCC  "])


def tiles_de(glifos):
    """glifos lado a lado -> tiles em ordem de coluna (cima, baixo)"""
    out = []
    for g in glifos:
        for cy in range(2):
            t = bytearray()
            for r in range(8):
                row = g[cy * 8 + r]
                for c in range(0, 8, 2):
                    t.append(row[c] << 4 | row[c + 1])
            out.append(bytes(t))
    return out


tiles = tiles_de([DOIS, P, L, A, Y, E, R, S])
with open(Path(__file__).with_name("titulo2p.inc"), "w") as f:
    f.write("; gerado por gerar_titulo2p.py: tiles de \"2 PLAYERS\" (16 tiles)\n")
    for t in tiles:
        f.write("        dc.l    " + ",".join("$%08X" % int.from_bytes(t[i:i + 4], "big") for i in range(0, 32, 4)) + "\n")
for r in range(16):
    print("".join(" .:-=+*#%@ABCDEF"[p] for g in [DOIS, [[0] * 8] * 16, P, L, A, Y, E, R, S] for p in g[r]))
