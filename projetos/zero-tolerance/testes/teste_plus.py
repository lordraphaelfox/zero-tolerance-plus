"""Teste do PLUS no nome da abertura (patch/plus.asm), núcleo Genesis Plus GX Wide.

Do boot até a demo, quadro a quadro na tela de título:
- no fim de cada passagem o anel de 128 colunas do plano A tem as últimas 128 colunas do
  PlusMapa (o " PLUS" incluído) e os tiles novos estão na VRAM em PLUS_TILE0;
- cada coluna nova é escrita fora dos 400 px do núcleo Wide (não surge na margem direita);
- os flashes do chão continuam até o PLUS passar (no original acabam ~613 quadros depois do
  início do ciclo; aqui ~184 depois);
- o ciclo dura o original (688 quadros) mais o PLUS; a demo só entra depois de duas
  passagens inteiras, como no original.
Rodar:  python projetos\\zero-tolerance\\testes\\teste_plus.py [ROM]   (MD_OC=400 para 400%)
Sai 0 se passou, 1 se falhou.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import teste_coop as tc  # noqa: E402  (mesma ROM e mesmo núcleo)

INC = Path(__file__).resolve().parents[1] / "patch" / "plus.inc"
COLUNA = 0xFF0912       # -$76EE: coluna do mapa a escrever, em bytes (2 por coluna)
ROLA = 0xFF0916         # -$76EA: rolagem do plano A (desce 2 por quadro)
FLASH1 = 0xFF0878       # -$7788: contagem do trecho atual do canal 1 dos flashes do chão
DEMO = 0xFF06DC         # -$7924: 1 = vai para a demo
PLANO_A = 0xE000


def le_inc():
    txt = INC.read_text(encoding="utf-8")
    cols = int(re.search(r"PLUS_COLS\s+equ\s+(\d+)", txt).group(1))
    t0 = int(re.search(r"PLUS_TILE0\s+equ\s+\$([0-9A-F]+)", txt).group(1), 16)
    mapa_txt, tiles_txt = txt.split("PlusMapa:")[1].split("PlusTiles:")
    mapa = [int(v, 16) for v in re.findall(r"\$([0-9A-F]{4})", mapa_txt)]
    tiles = b"".join(int(v, 16).to_bytes(4, "big") for v in re.findall(r"\$([0-9A-F]{8})", tiles_txt))
    assert len(mapa) == 12 * cols
    return cols, t0, mapa, tiles


def s16(v):
    return v - 0x10000 if v & 0x8000 else v


def confere_plano(md, cols, t0, mapa, tiles, rot):
    v = md.vram()
    assert v[t0 * 32:t0 * 32 + len(tiles)] == tiles, f"{rot}: tiles do PLUS fora da VRAM"
    erros = 0
    for m in range(cols - 128, cols):
        c = (m + 48) & 127
        for y in range(12):
            a = PLANO_A + (y * 128 + c) * 2
            if (v[a] << 8 | v[a + 1]) != ((mapa[y * cols + m] + 1) & 0xFFFF):
                erros += 1
    assert erros == 0, f"{rot}: {erros} células do plano A diferentes do PlusMapa"


def main():
    cols, t0, mapa, tiles = le_inc()
    md = tc.novo()
    ciclo = (688 * 2 + (cols - 128 + 6) * 8) // 2
    ant_col = None
    fins, recomecos, fora, inicios = [], [], [], []
    rola_ant = 0
    escuro = None
    for q in range(8000):
        md.run(1)
        col, rola = md.r16(COLUNA), s16(md.r16(ROLA))
        if md.r16(DEMO):
            break
        if inicios and rola == 0 and rola_ant < -100:
            recomecos.append(q)
        rola_ant = rola
        if col == 2 and ant_col == 0:
            inicios.append(q)
        if len(inicios) == 1 and escuro is None and md.r16(FLASH1) >= 0x7000:
            escuro = q - inicios[0]               # fim dos flashes da 1ª passagem
        if inicios and col == ant_col + 2 and col <= cols * 2:
            c = (col // 2 - 1 + 48) & 127             # coluna do anel escrita agora
            x = (c * 8 + rola) % 1024                 # posição na tela de 320 (0 = borda esquerda)
            if not 360 <= x <= 1024 - 48:
                fora.append((q, x))
            if col == cols * 2:
                fins.append(q)
                confere_plano(md, cols, t0, mapa, tiles, f"passagem {len(fins)}")
        ant_col = col
    else:
        raise AssertionError("a demo não entrou em 8000 quadros")
    print(f"flashes até {escuro}, inícios {inicios}, fins das passagens: {fins}, recomeços: {recomecos}, demo no quadro {q}")
    assert not fora, f"colunas escritas dentro da tela larga: {fora[:5]}"
    assert len(fins) == 2, f"esperava 2 passagens inteiras antes da demo, houve {len(fins)}"
    assert len(recomecos) >= 1, "o ciclo não recomeçou"
    assert len(inicios) >= 2, f"passagens começadas: {inicios}"
    dur = inicios[1] - inicios[0]
    assert abs(dur - ciclo) <= 8, f"ciclo de {dur} quadros, esperado ~{ciclo}"
    extra = (cols - 128 + 6) * 4
    assert escuro is not None and escuro >= 600 + extra, \
        f"flashes do chão acabaram {escuro} quadros depois do início (esperado >= {600 + extra})"
    assert q - fins[1] < ciclo, "a demo demorou mais de um ciclo depois da 2ª passagem"
    v = md.vram()                             # o recomeço já limpou o plano; os tiles ficam
    assert v[t0 * 32:t0 * 32 + len(tiles)] == tiles, "tiles do PLUS sumiram da VRAM antes da demo"
    print(f"ok: {cols} colunas, ciclo ~{dur} quadros, PLUS na VRAM e no plano")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as e:
        print("FALHOU:", e)
        sys.exit(1)
