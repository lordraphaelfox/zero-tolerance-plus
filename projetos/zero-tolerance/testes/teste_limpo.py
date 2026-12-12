"""Teste do aviso FLOOR CLEAR / GO TO EXIT (patch/limpo.asm), núcleo Genesis Plus GX Wide.

Rodar:  python projetos\\zero-tolerance\\testes\\teste_limpo.py [ROM] [CENA]
Com MD_OC=400 roda com overclock de 400%.

O andar fica sem inimigos pela RAM: as células de inimigo ainda não ativadas viram chão e os
objetos-inimigo do andar vão para outro andar. Quem decide que acabou é a contagem do próprio
jogo ($57E0C: a cada 64 quadros de lógica pelo laço, $1452, e na morte de cada inimigo), que grava -$58D4 = $E1 como faz quando morre o último inimigo.
- 1p: antes não há aviso; depois o texto aparece no meio da vista larga, uma vez, e some em ~5 s.
- coop: o aviso aparece nas duas metades e some nas duas.
Sai 0 se passou, 1 se falhou.
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import teste_coop as tc  # noqa: E402

ROM = tc.ROM
LIMPO_ON, LIMPO_CONT = 0xFFFF94, 0xFFFF96
FB_A, FB_B = 0xFF3926, 0xFFC700
MAPAS, CLASSE = 0xFF7CD6, 0xFF7BC6     # mapas dos andares (32x32, $400 cada) e tabela byte -> classe
ANDAR_A6 = 0xFF272A                   # -$58D6: andar que a contagem usa
SEGURO = 0xFF272C                     # -$58D4: $E1 quando o andar fica sem inimigos


def inimigo(c):
    return 0x29 <= c <= 0x2B or 0x65 <= c <= 0x6B


def limpa_andar(md):
    tc.espera_p1(md)
    andar = md.r16(ANDAR_A6)
    base = MAPAS + andar * 0x400
    mapa = bytearray(md.read(base, 0x400))
    cls = md.read(CLASSE, 256)
    chao = mapa[md.r16(0xFF0E08) * 32 + md.r16(0xFF0E06)]
    n = 0
    for i, b in enumerate(mapa):
        if inimigo(cls[b]):
            mapa[i] = chao
            n += 1
    md.write(base, bytes(mapa))
    q, p = md.r16(0xFF24E8), md.r32(0xFF24EA)
    for _ in range(min(q, 64)):
        if md.r8(p + 0x32) == andar and md.r16(p + 4) & 0x14 == 0x14:
            md.w8(p + 0x32, 0x7F)
            n += 1
        p = md.r32(p)
    return n


def texto(md, col0):
    """Pixels claros ($CC) no retângulo do aviso de uma faixa de 100 colunas (máximo de 8 quadros:
    o framebuffer é redesenhado durante o quadro)."""
    melhor = 0
    for _ in range(8):
        md.run(1)
        if md.r16(tc.ATIVO) & 2:
            continue
        a, b = md.read(FB_A, 32 * 320), md.read(FB_B, 18 * 320)
        n = 0
        for c in range(col0 + 17, col0 + 83):
            buf, cc = (a, c) if c < 128 else (b, c - 128)
            base = (cc >> 2) * 320 + (cc & 3)
            n += sum(1 for r in range(24, 56) if buf[base + r * 4] == 0xCC)
        melhor = max(melhor, n)
    return melhor


def confere(md, faixas):
    antes = [texto(md, c) for c in faixas]
    assert md.r16(LIMPO_ON) == 0, "aviso ligado antes de limpar o andar"
    n = limpa_andar(md)
    assert n > 0, "o andar não tinha inimigos para tirar"
    for _ in range(80):              # a contagem do laço ($1452) roda a cada 64 quadros de lógica
        md.run(15)
        if md.r16(LIMPO_CONT):
            break
    assert md.r16(SEGURO) or md.r16(LIMPO_CONT), f"o jogo não viu o andar limpo (-$58D4 = {md.r16(SEGURO):#x})"
    assert md.r16(LIMPO_ON) and md.r16(LIMPO_CONT) == 1, f"aviso {md.r16(LIMPO_ON)}, contagem {md.r16(LIMPO_CONT)}"
    durante = [texto(md, c) for c in faixas]
    for c, x, y in zip(faixas, antes, durante):
        assert y >= x + 150, f"faixa {c}: {x} pixels claros antes, {y} com o aviso"
    for _ in range(40):              # 5 s de tempo real = 300 VBlanks
        md.run(10)
        if not md.r16(LIMPO_ON):
            break
    vb = md.r16(0xFF0000)
    depois = [texto(md, c) for c in faixas]
    assert not md.r16(LIMPO_ON), "o aviso não sumiu"
    for c, x, z in zip(faixas, antes, depois):
        assert z <= x + 40, f"faixa {c}: o texto ficou ({z} pixels, antes {x})"
    md.run(300)
    assert md.r16(LIMPO_CONT) == 1, "o aviso voltou sozinho"
    return n, antes, durante, depois


def cena_1p():
    md = tc.novo()
    tc.ate_titulo(md)
    md.run(30)
    tc.escolhe(md, 1)
    tc.entra_no_jogo(md)
    md.run(200)
    n, a, d, z = confere(md, [50])
    return f"{n} inimigos tirados; meio da vista: {a[0]} -> {d[0]} -> {z[0]} pixels claros"


def cena_coop():
    md = tc.entra_coop()
    md.run(200)
    n, a, d, z = confere(md, [0, 100])
    return f"{n} inimigos tirados; metades: {a} -> {d} -> {z} pixels claros"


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
