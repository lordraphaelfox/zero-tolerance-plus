"""Teste do crédito no rodapé do título (patch/credito.asm), núcleo Genesis Plus GX Wide.

Do boot até a demo, quadro a quadro na tela do nome:
- "Mod by SteveMauCarater" (6 sprites de 4x2 na SAT, tiles do credito.inc na VRAM) só aparece
  depois que o Z chega à borda direita da tela larga e some no recomeço do ciclo;
- fica centralizado na última linha e aparece nas duas passagens (na 2ª, junto com o menu);
- a lista de sprites continua inteira (cadeia de links termina, no máximo 80).
Rodar:  python projetos\\zero-tolerance\\testes\\teste_credito.py [ROM]   (MD_OC=400 para 400%)
Sai 0 se passou, 1 se falhou.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import teste_coop as tc  # noqa: E402  (mesma ROM e mesmo núcleo)

INC = Path(__file__).resolve().parents[1] / "patch" / "credito.inc"
ROLA = 0xFF0916         # -$76EA: rolagem do nome (desce 2 por quadro, 0 no recomeço)
COLUNA = 0xFF0912
DEMO = 0xFF06DC
SAT = 0xB800
TILE0 = 0x470
X0 = 128 + 160 - 6 * 16
Y = 128 + 224 - 16 - 4
ENTRA = 28              # o Z (contorno em x 4 do mapa, coluna escrita 384 px à frente) entra aos 360 px


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def sprites(v):
    lista, i = [], 0
    for _ in range(81):
        e = v[SAT + i * 8:SAT + i * 8 + 8]
        lista.append(((e[0] << 8 | e[1]) & 0x3FF, e[2], (e[4] << 8 | e[5]), (e[6] << 8 | e[7]) & 0x1FF))
        i = e[3] & 0x7F
        if i == 0:
            return lista
    raise AssertionError("cadeia de sprites sem fim")


def main():
    txt = INC.read_text(encoding="utf-8")
    tiles = b"".join(int(v, 16).to_bytes(4, "big") for v in re.findall(r"\$([0-9A-F]{8})", txt))
    md = tc.novo()
    passagem, visto, cedo, tarde, errado = 0, [0, 0, 0], [], [], []
    ant_col, rola_ant, rola_ant2 = None, 0, 0
    for q in range(8000):
        md.run(1)
        col, rola = md.r16(COLUNA), s16(md.r16(ROLA))
        if md.r16(DEMO):
            break
        if col == 2 and ant_col == 0:
            passagem += 1
        ant_col = col
        if passagem == 0:
            rola_ant2, rola_ant = rola_ant, rola
            continue
        v = md.vram()
        lista = sprites(v)
        cred = [s for s in lista if TILE0 <= (s[2] & 0x7FF) < TILE0 + 48]
        # a SAT na VRAM saiu de uma lista montada até dois quadros antes
        ult = (rola, rola_ant, rola_ant2)
        if cred:
            if min(ult) > -ENTRA:
                cedo.append((q, ult))
            esperado = [(Y, 0x0D, 0x8000 | (TILE0 + 8 * k), X0 + 32 * k) for k in range(6)]
            if cred != esperado:
                errado.append((q, cred[:2]))
            if v[TILE0 * 32:TILE0 * 32 + len(tiles)] != tiles:
                errado.append((q, "tiles"))
            visto[min(passagem, 2)] += 1
        elif max(ult) <= -ENTRA:
            tarde.append((q, ult))
        rola_ant2, rola_ant = rola_ant, rola
    else:
        raise AssertionError("a demo não entrou em 8000 quadros")
    print(f"quadros com o crédito: 1ª passagem {visto[1]}, 2ª {visto[2]}; demo no quadro {q}")
    assert not cedo, f"crédito antes do Z entrar: {cedo[:3]}"
    assert not tarde, f"crédito faltando com o nome na tela: {tarde[:3]}"
    assert not errado, f"crédito errado: {errado[:3]}"
    assert visto[1] > 700 and visto[2] > 700, f"crédito pouco tempo na tela: {visto}"
    print("ok: crédito no rodapé do Z até o recomeço, nas duas passagens")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as e:
        print("FALHOU:", e)
        sys.exit(1)
