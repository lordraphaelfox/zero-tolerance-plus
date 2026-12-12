"""Gera patch/plus.inc: o nome da abertura com PLUS depois de TOLERANCE.

O nome é um mapa de tiles pronto na ROM ($119B8E, 128 colunas x 12 linhas, a linha a cada
$100 bytes) sobre uma fonte de 143 tiles ($119A86, na VRAM a partir do tile 1; mapa v ->
tile v+1). Cada letra tem miolo de índice 1 e um contorno de 4 px cujo índice cresce com a
distância ao miolo (4, 7, 10, 13 nas retas). A fonte não tem P, U nem S: eles são montados
com pixels do próprio R e do L (cortados, espelhados e girados) e trechos retos com o mesmo
degradê. Juntar duas peças = menor índice em cada pixel (o índice cresce com a distância,
então o menor é o da peça mais perto), o que dá o contorno certo onde elas se encontram.

Saída: PlusMapa (12 linhas x PLUS_COLS colunas, mesma convenção v = tile-1), PlusTiles
(tiles novos, sobem para a VRAM em PLUS_TILE0) e uma prévia em testes/saida/plus_nome.png.
Rodar:  python projetos\\zero-tolerance\\patch\\gerar_plus.py
"""
import struct
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
ROM = AQUI.parents[2] / "roms" / "Zero Tolerance (USA, Europe) (Rev A).bin"
MAPA = 0x119B8E
FONTE = 0x119A86
PLUS_TILE0 = 0x440          # VRAM $8800, depois dos 16 tiles do "2 PLAYERS" ($430, coop.asm)
LONGE = 99                  # "sem contorno" na composição por mínimo

r = ROM.read_bytes()
NT, OFS = struct.unpack(">HH", r[FONTE:FONTE + 4])
FT = r[FONTE + OFS:FONTE + OFS + NT * 32]


def tile_px(v):
    """Pixels 8x8 do tile de índice de mapa v (fonte[v])."""
    d = FT[v * 32:(v + 1) * 32]
    a = np.zeros((8, 8), int)
    for y in range(8):
        for x in range(8):
            b = d[y * 4 + x // 2]
            a[y, x] = (b >> 4) if x % 2 == 0 else b & 15
    return a


def mapa_orig(x, y):
    return struct.unpack(">H", r[MAPA + y * 256 + x * 2:][:2])[0]


def render_orig():
    img = np.zeros((96, 1024), int)
    for y in range(12):
        for x in range(128):
            e = mapa_orig(x, y) + 1
            t = tile_px((e & 0x7FF) - 1)
            if e & 0x800:
                t = t[:, ::-1]
            if e & 0x1000:
                t = t[::-1, :]
            img[y * 8:y * 8 + 8, x * 8:x * 8 + 8] = t
    return img


ORIG = render_orig()


def peca(x0, x1, y0=0, y1=96):
    """Recorte do nome original (colunas de pixel x0..x1), 0 = longe."""
    p = ORIG[y0:y1, x0:x1].copy()
    p[p == 0] = LONGE
    return p


def junta(*partes):
    """Composição por mínimo; cada parte é (array, y, x) num quadro de 96 x 80."""
    q = np.full((96, 80), LONGE, int)
    for a, y, x in partes:
        h, w = a.shape
        sub = q[y:y + h, x:x + w]
        np.minimum(sub, a[:sub.shape[0], :sub.shape[1]], out=sub)
    return q


def barra(y0, x0, x1):
    """Barra horizontal de 16 px (miolo nas linhas y0..y0+15, colunas x0..x1-1) com o
    degradê das retas em cima e embaixo. Sem pontas: as pontas vêm de outras peças."""
    a = np.full((24, x1 - x0), LONGE, int)
    for i, v in enumerate((13, 10, 7, 4)):
        a[i, :] = v
        a[23 - i, :] = v
    a[4:20, :] = 1
    return a, y0 - 4, x0


def haste(x0, y0, y1):
    """Haste vertical de 16 px (colunas x0..x0+15, linhas y0..y1-1), sem pontas."""
    a = np.full((y1 - y0, 24), LONGE, int)
    for i, v in enumerate((13, 10, 7, 4)):
        a[:, i] = v
        a[:, 23 - i] = v
    a[:, 4:20] = 1
    return a, y0, x0 - 4


# --- peças do original -----------------------------------------------------------
# R: miolo nas colunas 648..711 (haste 648..663), linhas 8..87. Bloco com contorno: 644..716.
R = peca(644, 716)                      # 96 x 72; miolo do R começa na coluna 4 do bloco
R_TOPO = R[:36]                         # metade de cima (barriga de cima, haste)
BARRIGA = np.vstack([R_TOPO, R_TOPO[::-1]])          # "D" fechado de 72 linhas (miolo 8..63)
# L: miolo 520..575 (haste 520..535), barra de baixo nas linhas 72..87.
L = peca(516, 580)                      # 96 x 64
L_HASTE_TOPO = L[:60, :24]              # topo da haste com os dois cantos
L_PONTA = L[64:92, 36:64]               # ponta direita da barra de baixo (miolo 72..87)

# Quadro de cada letra: 96 linhas; coluna c = x do miolo + 4 (o contorno esquerdo cabe).
# Os blocos do original já seguem essa convenção (R: x 644 = miolo - 4; L: x 516).

# --- P: barriga do R fechada pelo espelho + o pé da haste do R ---------------------
P = junta((BARRIGA, 0, 0), (R[40:, :24], 40, 0))

# --- U: barriga do R sem a haste (corte em x 24 do miolo), girada no sentido horário
# (lado redondo para baixo), e o topo das duas hastes do L. Miolo de 56 px, como o L.
B = BARRIGA[:, 28:]                     # coluna j = x 24+j; miolo mais à direita em j 38
G = np.rot90(B, -1)                     # G[i, j] = B[71-j, i]: linha i = x 24+i, miolo nas colunas 8..63
U = junta((G[:, 4:], 87 - 38, 0),        # fundo do miolo (i 38) na linha 87
          (L_HASTE_TOPO, 0, 0), (L_HASTE_TOPO, 0, 40))

# --- S: duas barrigas de 48 linhas (8 a menos no trecho reto, que é a linha do espelho),
# a de cima espelhada; barras retas onde faltam e a ponta da barra do L nos terminais.
B48 = np.vstack([BARRIGA[:32], BARRIGA[40:]])[:, 28:]  # miolo 8..55; coluna j = x 24+j
cima = B48[:, ::-1][:, 1:]              # arco à esquerda: coluna c = x+4, corte em x 38
PONTA180 = np.rot90(L_PONTA, 2)
S = junta((cima, 0, 0),                 # metade de cima, arco à esquerda
          barra(8, 38, 50),             # liga o arco à ponta de cima
          (L_PONTA, 0, 44),             # terminal de cima, termina em x 63
          (B48, 32, 29),                # metade de baixo, arco à direita (x 25..63)
          barra(72, 22, 34),            # liga a ponta de baixo ao arco
          (PONTA180, 68, 0))            # terminal de baixo, começa em x 0
PL = L[:, :]                            # o L inteiro do original

# --- faixa nova: original + P L U S ------------------------------------------------
COLS = 168                              # 1344 px; o S termina (contorno) em x 1339
faixa = np.full((96, COLS * 8), LONGE, int)
o = ORIG.copy()
o[o == 0] = LONGE
faixa[:, :1024] = o
for letra, miolo in ((P, 1072), (PL, 1144), (U, 1208), (S, 1272)):
    h, w = letra.shape
    sub = faixa[:h, miolo - 4:miolo - 4 + w]
    np.minimum(sub, letra[:, :sub.shape[1]], out=sub)
faixa[faixa == LONGE] = 0


def chave(t):
    return t.tobytes()


fonte = {}
for v in range(NT):
    t = tile_px(v)
    for fl, tt in ((0, t), (0x800, t[:, ::-1]), (0x1000, t[::-1, :]), (0x1800, t[::-1, ::-1])):
        fonte.setdefault(chave(tt), v | fl)
novos = []
mapa = [[mapa_orig(x, y) if x < 128 else 0 for x in range(COLS)] for y in range(12)]
for y in range(12):
    for x in range(128, COLS):
        t = faixa[y * 8:y * 8 + 8, x * 8:x * 8 + 8]
        k = chave(t)
        if k not in fonte:
            n = PLUS_TILE0 - 1 + len(novos)
            novos.append(t.copy())
            for fl, tt in ((0, t), (0x800, t[:, ::-1]), (0x1000, t[::-1, :]), (0x1800, t[::-1, ::-1])):
                fonte.setdefault(chave(tt), n | fl)
        mapa[y][x] = fonte[k]

# conferência: o mapa novo desenha a faixa
def desenha(v):
    e = v + 1
    t = e & 0x7FF
    a = tile_px(t - 1) if t <= NT else novos[t - PLUS_TILE0]
    if e & 0x800:
        a = a[:, ::-1]
    if e & 0x1000:
        a = a[::-1, :]
    return a


for y in range(12):
    for x in range(COLS):
        assert (desenha(mapa[y][x]) == faixa[y * 8:y * 8 + 8, x * 8:x * 8 + 8]).all(), (x, y)

L_ = ["; gerado por gerar_plus.py: não editar à mão", f"PLUS_COLS       equ {COLS}",
      f"PLUS_TILE0      equ ${PLUS_TILE0:X}", f"PLUS_NT         equ {len(novos)}", "", "PlusMapa:"]
for y in range(12):
    for x0 in range(0, COLS, 12):
        L_.append("        dc.w    " + ",".join(f"${v:04X}" for v in mapa[y][x0:x0 + 12]))
L_ += ["", "PlusTiles:"]
for t in novos:
    for y in range(8):
        v = 0
        for x in range(8):
            v = v << 4 | int(t[y, x])
        L_.append(f"        dc.l    ${v:08X}")
(AQUI / "plus.inc").write_text("\n".join(L_) + "\n", encoding="utf-8")

# prévia com a paleta do título (amarelo e verde do quadro 1300)
try:
    from PIL import Image
    cores = [0x000, 0x770, 0x770, 0x670, 0x570, 0x470, 0x070, 0x470, 0x070, 0x460, 0x060,
             0x460, 0x060, 0x020, 0x060, 0x000]
    pal = [((c >> 8) * 36, ((c >> 4) & 15) * 36, (c & 15) * 36) for c in cores]
    im = Image.new("RGB", (COLS * 8, 96))
    im.putdata([pal[v] for v in faixa.flatten()])
    saida = AQUI.parent / "testes" / "saida"
    saida.mkdir(exist_ok=True)
    im.save(saida / "plus_nome.png")
except ImportError:
    pass
print(f"plus.inc: {COLS} colunas, {len(novos)} tiles novos")
