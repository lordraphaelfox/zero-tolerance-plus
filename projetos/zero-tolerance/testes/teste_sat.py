"""Teste da lista de sprites no VBlank (patch/sat.asm): o pé dos números de munição não pisca.

Rodar:  python projetos\\zero-tolerance\\testes\\teste_sat.py [ROM]
Roda 100% e 400% (cada uma num processo, núcleo Wide); com MD_OC=400 só 400%.

- no jogo, parado, 240 quadros seguidos: nenhum pixel das linhas 0-39 (painel de cima com os
  espaços do inventário) muda de um quadro para o outro. Sem o item, a 400% as linhas 32-34
  piscam (a lista de sprites ia ao VDP no meio da tela);
- a fila de DMA foi mandada no VBlank (SAT_CONT sobe);
- o jogo continua andando (quadro de lógica sobe).
Sai 0 se passou, 1 se falhou.
"""
import json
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
SAT_CONT = 0xFFFF90


def uma(oc: str) -> dict:
    md = MD(ROM, nucleo=WIDE, opcoes={"genesis_plus_gx_wide_overclock": oc})
    r = {"oc": oc}
    md.run(600)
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
    md.run(300)
    sat0, q0 = md.r16(SAT_CONT), md.r16(QUADRO_LOG)
    ant = None
    linhas = {}
    for _ in range(240):
        md.run(1)
        im = md.image().convert("RGB")
        px = im.load()
        W = im.size[0]
        cur = [[px[x, y] for x in range(W)] for y in range(40)]
        if ant is not None:
            for y in range(40):
                n = sum(1 for a, b in zip(ant[y], cur[y]) if a != b)
                if n:
                    linhas[y] = linhas.get(y, 0) + n
        ant = cur
    r["linhas_mudando"] = linhas
    r["sat"] = (md.r16(SAT_CONT) - sat0) & 0xFFFF
    r["quadros"] = (md.r16(QUADRO_LOG) - q0) & 0xFFFF
    return r


def main() -> int:
    if len(sys.argv) > 2 and sys.argv[2] == "--uma":
        print(json.dumps(uma(sys.argv[3])))
        return 0
    ocs = [os.environ["MD_OC"]] if os.environ.get("MD_OC") else ["100", "400"]
    ok = True
    for oc in ocs:
        env = dict(os.environ)
        env.pop("MD_OC", None)
        out = subprocess.run([sys.executable, __file__, ROM, "--uma", oc], capture_output=True,
                             text=True, env=env)
        try:
            r = json.loads(out.stdout.strip().splitlines()[-1])
        except Exception:
            print(f"{oc}%: falhou o processo\n{out.stdout}\n{out.stderr}")
            ok = False
            continue
        falhas = []
        if "erro" in r:
            falhas.append(r["erro"])
        else:
            if r["linhas_mudando"]:
                falhas.append(f"linhas piscando no painel de cima: {r['linhas_mudando']}")
            if r["sat"] < 20:
                falhas.append(f"fila mandada no VBlank só {r['sat']} vezes")
            if r["quadros"] < 20:
                falhas.append(f"jogo parado ({r['quadros']} quadros de lógica)")
        print(f"{oc}%: {'OK' if not falhas else 'FALHOU'}  sat={r.get('sat')} quadros={r.get('quadros')}"
              + "".join(f"\n  - {f}" for f in falhas))
        ok &= not falhas
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
