"""Mede fps de lógica e de desenho do Zero Tolerance jogando (passo 0, estudo de viabilidade).

Uso:  python projetos\\zero-tolerance\\testes\\medir_fps.py [ROM] [OVERCLOCK%] [SEGUNDOS]
Boota, passa título e intro (START/A alternados), entra no 1º andar com a Capt. Ishii, espera
o overclock do núcleo pegar e joga com entrada pseudoaleatória fixa (andar, girar, atirar).
Telas sem 3D (seleção depois de morrer) são descontadas.
Com MD_COOP=1 (e MD_WIDE=1) entra pelo 2 PLAYERS (passo 3); o controle 2 repete o 1.
Com MD_WIDE=1 roda no núcleo Genesis Plus GX Wide (passo 2) e mede também os passos
do jogador por segundo ($FFFF34, só no mod com a vista larga).
"""
import os
import random
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "ferramentas"))
from mdtest import MD  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else str(RAIZ / "roms/Zero Tolerance (USA, Europe) (Rev A).bin")
OC = sys.argv[2] if len(sys.argv) > 2 else "100"
N = int(float(sys.argv[3]) * 60) if len(sys.argv) > 3 else 3600

VB_CONT = 0xFF0000      # +1 por VBlank
DMA_PEDIDO = 0xFF0002   # laço grava 2 ao terminar um quadro; o VBlank desce até 0
QUADRO_LOG = 0xFF0EB6   # +1 por quadro de lógica ($23C2)
ANIM = 0xFFBE5C         # +2 por quadro de lógica no 1º andar (script de animação)
JOG_XCEL = 0xFF0E06
VIDA = 0xFF0DE5
JOG_PASSOS = 0xFFFF34   # passo 2: passos do jogador
WIDE = os.environ.get("MD_WIDE") == "1"
COOP = os.environ.get("MD_COOP") == "1"   # passo 3: entra pelo 2 PLAYERS (exige MD_WIDE=1)
JOG2_PASSOS = 0xFFFF50  # passo 3: passos do jogador 2


def main():
    if WIDE:
        md = MD(ROM, pad=3, nucleo=str(RAIZ / "ferramentas/bin/libretro/wide/genesis_plus_gx_wide_libretro.dll"),
                opcoes={"genesis_plus_gx_wide_overclock": OC})
    else:
        md = MD(ROM, pad=3, opcoes={"genesis_plus_gx_overclock": OC})
    if COOP:  # título: START até o menu, cursor no 2 PLAYERS
        for _ in range(40):
            md.press("START", 3, 1)
            md.run(117)
            if md.r16(0xFF0872) == 1:
                break
        md.run(30)
        md.press("DOWN", 3, 6)
    i = 0
    while True:  # entra no jogo: vida cheia e jogador criado
        md.press(("A", "START", "2:START")[i % 3] if COOP else ("A" if i % 2 else "START"), 3, 1)
        md.run(57)
        i += 1
        if md.r8(VIDA) == 100 and md.r16(JOG_XCEL):
            break
        if i > 200:
            raise SystemExit("não entrou no jogo")
    if md.r16(0xFF86D6) & 1:  # o último START pode ter pausado
        md.press("START", 3, 1)
    md.run(300)  # o núcleo só liga o overclock ~80-150 quadros depois do boot/load_state

    rnd = random.Random(7)
    acoes = []
    while len(acoes) < N:
        b = rnd.choice([("UP",), ("UP",), ("UP", "B"), ("LEFT",), ("RIGHT",), ("UP", "LEFT"), ("DOWN",), ("B",)])
        acoes += [b] * rnd.randint(10, 60)
    ev, prev, c0, j0 = [], md.r16(DMA_PEDIDO), md.r16(QUADRO_LOG), md.r16(JOG_PASSOS)
    k0 = md.r16(JOG2_PASSOS)
    for f in range(N):
        md.run(1, *acoes[f], *(("2:" + b for b in acoes[f]) if COOP else ()))
        v = md.r16(DMA_PEDIDO)
        if v > prev:
            ev.append(f)
        prev = v
    jog = ((md.r16(JOG_PASSOS) - j0) & 0xFFFF) * 60 / N
    jog2 = ((md.r16(JOG2_PASSOS) - k0) & 0xFFFF) * 60 / N
    marcos = [-1] + ev + [N]  # inclui o começo e o fim da medição (morte no fim não fecha intervalo)
    pausas = [(a, b) for a, b in zip(marcos, marcos[1:]) if b - a > 12]

    def jogando(s):
        return not any(a < s + 60 and b > s for a, b in pausas)

    def fps(s):
        return sum(1 for e in ev if s <= e < s + 60)

    janelas = [s for s in range(0, N - 60, 10) if jogando(s)]

    def maior_abaixo(t):
        best = cur = 0
        for s in janelas:
            cur = cur + 10 if fps(s) < t else 0
            best = max(best, cur)
        return best / 60

    t_pausa = sum(b - a for a, b in pausas)
    print(f"{OC}%: pausas={len(pausas)} "
          f"desenhos/s jogando={(len(ev) - sum(1 for a, b in pausas if a >= 0 and b < N)) * 60 / (N - t_pausa):.1f} "
          f"pior 1 s={min(fps(s) for s in janelas)} "
          f"maior trecho <30: {maior_abaixo(29):.1f} s, <20: {maior_abaixo(19):.1f} s, <15: {maior_abaixo(15):.1f} s "
          f"| passos do jogador/s={jog:.1f}" + (f" / jogador 2 {jog2:.1f} " if COOP else " ") +
          f"| VBlanks por quadro {dict(sorted(Counter(b - a for a, b in zip(ev, ev[1:]) if b - a <= 12).items()))}")


if __name__ == "__main__":
    main()
