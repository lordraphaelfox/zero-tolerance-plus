"""Teste do passo 2: vista larga (400 px) no núcleo Genesis Plus GX Wide.

Rodar:  python projetos\\zero-tolerance\\testes\\teste_widescreen.py [ROM]
Roda cada velocidade (CPU 100%, 400%, 500%) num processo, no núcleo Wide.
Com MD_OC=400 só a velocidade de 400% roda (para a bateria com overclock).

- até o jogo começar vale a vista original (128 colunas, sem o DMA largo);
- no jogo: 200 colunas de raio, framebuffer da parte nova (colunas 128-199)
  preenchido, z-buffer largo com paredes, mapa de tiles da vista no plano B;
- na tela: a vista ocupa as margens de 40 px (linhas da vista) e as caixas
  laterais do HUD aparecem nas margens de baixo;
- ritmo do jogador: 25-31 passos/s a 400% e 500%; a 100%, um passo por quadro;
- botão apertado vale uma vez só com vários passos por quadro (Y agacha e levanta);
- inimigos desenhados: o desenhista de sprites roda jogando 40 s;
- sem travar: o quadro de lógica continua andando o tempo todo.
Sai 0 se passou, 1 se falhou.
"""
import json
import random
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "ferramentas"))
from mdtest import MD  # noqa: E402

ROM = sys.argv[1] if len(sys.argv) > 1 else str(RAIZ / "projetos/zero-tolerance/build/mod.bin")
WIDE = str(RAIZ / "ferramentas/bin/libretro/wide/genesis_plus_gx_wide_libretro.dll")

QUADRO_LOG = 0xFF0EB6
VIDA = 0xFF0DE5
JOG_XCEL = 0xFF0E06
PAUSA = 0xFF86D6
VIS_N = 0xFFFF12
WIDE_DMA = 0xFFFF26
JOG_PASSOS = 0xFFFF34
SPR_CONT = 0xFFFF3A     # sprites desenhados (contador do mod)
ALTURA = 0xFF0E1A       # < 0 agachado
FB_B, FB_B_TAM = 0xFFC700, 18 * 320
ZBUF = 0xFFDD80


def uma(oc: str) -> dict:
    md = MD(ROM, nucleo=WIDE, opcoes={"genesis_plus_gx_wide_overclock": oc})
    r = {"oc": oc}
    md.run(600)
    r["vis_n_titulo"] = md.r16(VIS_N)
    r["dma_titulo"] = md.r16(WIDE_DMA)
    for i in range(120):
        md.press("A" if i % 2 else "START", 3, 1)
        md.run(57)
        if md.r8(VIDA) == 100 and md.r16(JOG_XCEL):
            break
    else:
        r["erro"] = "não entrou no jogo"
        return r
    if md.r16(PAUSA) & 1:
        md.press("START", 3, 1)
    md.run(240)
    r["vis_n"] = md.r16(VIS_N)
    r["dma"] = md.r16(WIDE_DMA)
    ram = md.ram()
    fb = ram[FB_B & 0xFFFF:(FB_B & 0xFFFF) + FB_B_TAM]
    r["fb_b_cores"] = len(set(fb))
    z = [int.from_bytes(ram[(ZBUF & 0xFFFF) + 2 * c:(ZBUF & 0xFFFF) + 2 * c + 2], "big") for c in range(200)]
    r["z_paredes"] = sum(1 for v in z if v)
    r["z_lados"] = sum(1 for c in list(range(0, 36)) + list(range(164, 200)) if z[c])
    im = md.image()
    px = im.load()
    W, H = im.size
    r["largura"] = W

    def acesos(x0, x1, y0, y1):
        return sum(1 for x in range(x0, x1) for y in range(y0, y1, 2) if px[x, y] != (0, 0, 0))

    r["margem_vista"] = [acesos(0, 40, 48, 112), acesos(360, 400, 48, 112)] if W >= 400 else None
    r["margem_caixas"] = [acesos(8, 40, 128, 208), acesos(360, 392, 128, 208)] if W >= 400 else None
    # ritmo: anda e gira por 6 s; conta passos e quadros
    seg = []
    for k in range(6):
        q, p = md.r16(QUADRO_LOG), md.r16(JOG_PASSOS)
        md.run(60, ["UP", "LEFT", "DOWN", "RIGHT", "UP", "LEFT"][k])
        seg.append(((md.r16(QUADRO_LOG) - q) & 0xFFFF, (md.r16(JOG_PASSOS) - p) & 0xFFFF))
    r["quadros_passos"] = seg
    # Y (controle moderno) liga e desliga o agachar: com 2-3 passos por quadro o
    # aperto não pode valer duas vezes (voltaria em pé)
    md.run(200)
    alt = []
    for _ in range(2):
        md.press("Y", 12, 1)  # a 100% o jogo lê o controle a cada ~8 VBlanks
        md.run(200)
        v = md.r16(ALTURA)
        alt.append(v - 0x10000 if v & 0x8000 else v)
    r["agacha_levanta"] = alt
    # sem travar: 40 s com a entrada do teste_inimigos (andar, girar, atirar); os
    # inimigos aparecem, então o desenhista de sprites tem que rodar
    # (morrer para a lógica de propósito: para ali)
    rnd = random.Random(7)
    acoes = []
    while len(acoes) < 2400:
        acoes += [rnd.choice([("UP",), ("UP", "B"), ("LEFT",), ("RIGHT",), ("UP", "LEFT"), ("DOWN",), ("B",)])] * rnd.randint(10, 60)
    parado = 0
    s0 = md.r16(SPR_CONT)
    for k in range(40):
        if md.r8(VIDA) == 0:
            break
        q = md.r16(QUADRO_LOG)
        for f in range(60):
            md.run(1, *acoes[60 * k + f])
        if md.r16(QUADRO_LOG) == q:
            parado += 1
    r["sprites"] = (md.r16(SPR_CONT) - s0) & 0xFFFF
    r["segundos_parado"] = parado
    return r


def confere(r: dict) -> list:
    f = []
    oc = r["oc"]
    if "erro" in r:
        return [f"{oc}%: {r['erro']}"]
    if r["vis_n_titulo"] != 128 or r["dma_titulo"] != 0:
        f.append(f"{oc}%: antes do jogo a vista não é a original ({r['vis_n_titulo']}, dma {r['dma_titulo']})")
    if r["vis_n"] != 200 or r["dma"] != 1:
        f.append(f"{oc}%: no jogo a vista não está larga ({r['vis_n']}, dma {r['dma']})")
    if r["fb_b_cores"] < 3:
        f.append(f"{oc}%: framebuffer das colunas 128-199 vazio")
    if r["z_paredes"] < 36 or r["z_lados"] < 20:  # a vista inicial tem céu aberto no meio
        f.append(f"{oc}%: z-buffer largo com poucas paredes ({r['z_paredes']}, lados {r['z_lados']})")
    if r["largura"] < 400:
        f.append(f"{oc}%: tela com {r['largura']} px (núcleo Wide?)")
    else:
        if min(r["margem_vista"]) < 200:
            f.append(f"{oc}%: vista não chega às margens {r['margem_vista']}")
        if min(r["margem_caixas"]) < 100:
            f.append(f"{oc}%: caixas do HUD não estão nas margens {r['margem_caixas']}")
    qp = r["quadros_passos"]
    if oc == "100":
        if any(p != q for q, p in qp):
            f.append(f"100%: passos diferentes dos quadros {qp}")
    else:
        if any(not 25 <= p <= 31 for q, p in qp):
            f.append(f"{oc}%: passos por segundo fora de 25-31 {qp}")
    a = r["agacha_levanta"]
    if not (a[0] < 0 and a[1] == 0):
        f.append(f"{oc}%: Y não agachou e levantou uma vez cada (altura {a})")
    if r["sprites"] < 20:
        f.append(f"{oc}%: inimigos não desenhados ({r['sprites']} sprites em 40 s)")
    if r["segundos_parado"]:
        f.append(f"{oc}%: lógica parada em {r['segundos_parado']} s")
    return f


def main():
    if len(sys.argv) > 2:
        print(json.dumps(uma(sys.argv[2])))
        return 0
    ocs = [os.environ["MD_OC"]] if os.environ.get("MD_OC") else ["100", "400", "500"]
    procs = {oc: subprocess.Popen([sys.executable, __file__, ROM, oc], stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True) for oc in ocs}
    falhas = []
    for oc, p in procs.items():
        out, err = p.communicate()
        try:
            r = json.loads(out.strip().splitlines()[-1])
        except (ValueError, IndexError):
            falhas.append(f"{oc}%: processo falhou: {err.strip()[-300:]}")
            continue
        print(json.dumps(r))
        falhas += confere(r)
    for x in falhas:
        print("FALHA:", x)
    print("OK" if not falhas else f"{len(falhas)} falha(s)")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
