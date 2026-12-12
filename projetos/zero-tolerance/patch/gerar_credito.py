"""Gera patch/credito.inc: os tiles do "Mod by SteveMauCarater" do rodapé do título.

A fonte é a dos menus do jogo (8x16: dois tiles por letra, tabela $C7196 por ASCII-32, tiles
crus na ROM em $11BB16 + tile*32, paleta 3: 9 = traço claro, 8 = borda preta, D e E = sombra escura). No título a
paleta 3 pisca; a 0 é fixa durante o laço do nome, com a cor 1 = branco (miolo das letras
grandes) e a 15 = preto. O traço vai para a 1; borda e sombra para a 15.

Os tiles saem na ordem dos sprites de 4x2 (coluna a coluna: letra i em cima = 2i, embaixo =
2i+1), com o texto completado com espaços até 24 letras (6 sprites).
Rodar:  python projetos\\zero-tolerance\\patch\\gerar_credito.py
"""
import struct
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ROM = AQUI.parents[2] / "roms" / "Zero Tolerance (USA, Europe) (Rev A).bin"
TEXTO = "Mod by SteveMauCarater"
LETRAS = 24
TAB = 0xC7196
CRU = 0x11BB16
COR = {0: 0, 8: 15, 9: 1, 0xD: 15, 0xE: 15}

r = ROM.read_bytes()
txt = TEXTO.center(LETRAS)
tiles = []
for c in txt:
    cima, baixo = struct.unpack(">HH", r[TAB + (ord(c) - 32) * 4:][:4])
    for e in (cima, baixo):
        t = e & 0x7FF
        d = r[CRU + t * 32:CRU + t * 32 + 32] if c != " " else bytes(32)
        out = bytearray()
        for b in d:
            hi, lo = b >> 4, b & 15
            assert hi in COR and lo in COR, (c, hex(b))
            out.append(COR[hi] << 4 | COR[lo])
        tiles.append(bytes(out))

linhas = ["; gerado por gerar_credito.py: não editar à mão", f"CRED_NT         equ {len(tiles)}",
          f"CRED_SPR        equ {LETRAS // 4}", "", "CreditoTiles:"]
for t in tiles:
    for i in range(0, 32, 4):
        linhas.append(f"        dc.l    ${t[i:i + 4].hex().upper()}")
(AQUI / "credito.inc").write_text("\n".join(linhas) + "\n", encoding="utf-8")
print(f"credito.inc: '{txt}', {len(tiles)} tiles")
