"""Teste das armas: mira de todas na vista larga (correção do wide.asm) e handgun mais fraca
no Steve Mode (patch/pistola.asm). Núcleo Genesis Plus GX Wide.

Rodar:  python projetos\\zero-tolerance\\testes\\teste_armas.py [ROM] [CENA]
Cada cena roda num processo. Com MD_OC=400 roda com overclock de 400%.

O jogador vai para onde nasce o inimigo do 1º andar e recebe a arma; quando o inimigo aparece,
os dois ficam presos a 250 (~1 célula) um do outro, e o jogador gira até ele estar no centro
da vista e atira. A vida do
inimigo (+$36 do objeto) diz cada acerto.

Cenas:
- arma_N (N = 7 hand grenade, 8 handgun, 10 laser aimed gun, 11 rocket launcher, 12 shotgun, 13 flame
  thrower, 14 pulse laser): com o Steve Mode On, o inimigo morre em até 20 s depois de
  visto. Na v0.6 a shotgun, o laser e o pulse laser não matavam (miravam a coluna 64).
- pistola: Steve Mode On, tiros de perto: cada acerto tira no máximo 1024/11, são precisos
  pelo menos 5 para matar, o empurrão é o de 1/6 do dano, o contador do mod conta cada um e o tiro que mata de perto faz
  a morte especial (objeto $158CC).
- pistola_off: Steve Mode Off, tiro de perto mata com 1 acerto, como no cartucho; o mod
  não mexe (contador parado).
- coop: o jogador 2 mata com a shotgun um inimigo perto dele (vista da metade direita).
Sai 0 se passou, 1 se falhou.
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import teste_coop as tc  # noqa: E402  (mesma ROM e mesmo núcleo)

ROM = tc.ROM
OPC = 0xFF0014          # byte: bit 1 Steve Mode
PST_CONT = 0xFFFF98     # acertos enfraquecidos (pistola.asm)
PST_ESPECIAL = 0xFFFF9A
PST_ESCALA = 0xFFFF9C   # (dano original / 6) >> 3 do último empurrão
GIB = 0x158CC           # objeto que a morte especial ($157CA) cria
ARMA = [0, 0, 2, 0, 4, 0, 0, 7, 8, 0, 10, 11, 12, 13, 14, 0]   # tipo -> arma ($11C1C)
NOMES = {7: "hand grenade", 8: "handgun", 10: "laser aimed gun", 11: "rocket launcher", 12: "shotgun",
         13: "flame thrower", 14: "pulse laser"}
sg = lambda v: v - 65536 if v > 32767 else v


def entra(steve, item=1):
    md = tc.novo()
    tc.ate_titulo(md)
    b = md.r8(OPC)
    md.w8(OPC, (b | 2) if steve else (b & ~2))
    md.run(30)
    tc.escolhe(md, item)
    tc.entra_no_jogo(md)
    tc.espera_p1(md)
    return md


def da_arma(md, tipo, base=0xFF1030):
    """Espaço 0 do inventário com a arma e munição cheia, arma na mão. Uma vez só: regravar a
    arma a cada quadro deixa o jogo trocando de arma sem parar (-$6FA8 preso) e sem atirar."""
    md.w16(base + 6, tipo)
    md.w16(base + 8, 0x6300)
    md.w8(base + 0x21, ARMA[tipo])


def luta(md, tipo, dist=250, quadros=1200, jog2=False):
    """Quando o inimigo aparece, prende ele onde está e o jogador na mesma reta a `dist` dele
    (a reta já estava livre: ele foi visto), mira e atira até ele morrer. Devolve (acertos
    [(vida antes, depois)], quadros desde que foi visto, morreu, tratadores vistos)."""
    if jog2:
        base = tc.P2_BUF + (0xFF0EB6 - tc.R1_INI) - 0xFF1030
        pos, obj = tc.P2_POS, tc.P2_OBJ
        tc.poe_jogador2(md, 4680, 6832, 120)
    else:
        base, pos, obj = 0, 0xFF0DEC, tc.OBJ_JOG
        md.w16(0xFF0DEC, 4680); md.w16(0xFF0DEE, 6832); md.w16(0xFF0E04, 120)
    pref = "2:" if jog2 else ""
    alvo, visto, acertos, vistos, ult, armado = None, None, [], set(), None, False
    for f in range(quadros + 3000):
        ativo = not jog2 or md.r16(tc.ATIVO) == 0
        if ativo:
            md.w8(0xFF0DE5, 100)
            if jog2:
                md.w8(tc.P2_BUF + (0xFF0DE5 - tc.R1_INI), 100)
            if not armado:
                da_arma(md, tipo, 0xFF1030 + base)
                armado = True
            md.w16(0xFF1038 + base, 0x6300)
        vistos |= {o[0] for o in tc.objetos(md)}
        if alvo is None and ativo:
            n, p = md.r16(0xFF24E8), md.r32(0xFF24EA)
            for _ in range(min(n, 40)):
                if md.r32(p + 0x12) == tc.INIMIGO:
                    alvo, visto, ult = p, f, md.r16(p + 0x36)
                    ex, ey = md.r16(p + 0x20), md.r16(p + 0x22)
                    jx, jy = md.r16(obj + 0x20), md.r16(obj + 0x22)
                    d = max(1.0, ((jx - ex) ** 2 + (jy - ey) ** 2) ** .5)
                    px, py = round(ex + (jx - ex) * dist / d), round(ey + (jy - ey) * dist / d)
                    break
                p = md.r32(p)
        botoes = [] if alvo is not None else [pref + "X"]
        if alvo is not None:
            if md.r32(alvo + 0x12) != tc.INIMIGO:
                return acertos, f - visto, True, vistos
            if f - visto > quadros:
                break
            md.w16(alvo + 0x20, ex); md.w16(alvo + 0x22, ey)
            if ativo:
                md.w16(pos, px); md.w16(pos + 2, py)
                if jog2:
                    s_ = sg(md.r16(tc.P2_BUF + 0xFF0E00 - tc.R1_INI))
                    c_ = sg(md.r16(tc.P2_BUF + 0xFF0E02 - tc.R1_INI))
                else:
                    s_, c_ = sg(md.r16(0xFF0E00)), sg(md.r16(0xFF0E02))
                dx, dy = ex - px, ey - py
                cruz, frente = s_ * dy - c_ * dx, s_ * dx + c_ * dy
                ok = frente > 0 and abs(cruz) < frente // 16
                botoes = [] if ok else [pref + ("Z" if cruz > 0 else "X")]
                if ok and f % 30 < (12 if tipo == 13 else 3):   # o B vale ao apertar (o lança-chamas segura mais)
                    botoes.append(pref + "B")
        md.run(1, *botoes)
        if alvo is not None:
            v = sg(md.r16(alvo + 0x36))
            if v < ult:
                acertos.append((ult, v))
            ult = v
    return acertos, None if visto is None else f - visto, False, vistos


def cena_arma(tipo):
    def cena():
        md = entra(True)
        acertos, t, morreu, _ = luta(md, tipo)
        assert t is not None, "o inimigo não apareceu"
        assert morreu, f"{NOMES[tipo]}: inimigo vivo depois de {t} quadros ({len(acertos)} acertos {acertos[:6]})"
        return f"{NOMES[tipo]}: morreu em {t} quadros com {len(acertos)} acerto(s)"
    return cena


def cena_pistola():
    md = entra(True)
    acertos, t, morreu, vistos = luta(md, 8)
    assert morreu, f"não morreu em {t} quadros ({acertos})"
    danos = [a - d for a, d in acertos]
    assert len(acertos) >= 5, f"morreu com {len(acertos)} acerto(s) {acertos}"
    assert max(danos) <= 1024 // 11, f"acerto tirou {max(danos)} (> 1024/11) {acertos}"
    d = danos[-1]   # dano original entre d*11 e d*11+10; empurrão na escala de 1/6
    esc = md.r16(PST_ESCALA)
    assert (d * 11 // 6) >> 3 <= esc <= ((d * 11 + 10) // 6) >> 3, f"escala do empurrão {esc} (dano {d})"
    n = md.r16(PST_CONT)
    assert n == len(acertos), f"contador do mod {n}, acertos {len(acertos)}"
    esp = md.r16(PST_ESPECIAL)
    assert esp == 1 and GIB in vistos, f"morte especial: contador {esp}, objeto {'sim' if GIB in vistos else 'não'}"
    return f"Steve On: {len(acertos)} acertos ({danos}), empurrão {esc}, morte especial no último"


def cena_pistola_off():
    md = entra(False)
    acertos, t, morreu, _ = luta(md, 8)
    assert morreu, f"não morreu em {t} quadros ({acertos})"
    assert len(acertos) == 1, f"Steve Off: {len(acertos)} acertos para matar {acertos}"
    assert md.r16(PST_CONT) == 0, "o mod enfraqueceu um tiro com o Steve Mode Off"
    return f"Steve Off: morreu com 1 acerto ({acertos[0][0]} -> {acertos[0][1]})"


def cena_coop():
    md = entra(True, 2)
    acertos, t, morreu, _ = luta(md, 12, jog2=True)
    assert t is not None, "o inimigo não apareceu perto do jogador 2"
    assert morreu, f"jogador 2 com a shotgun: vivo depois de {t} quadros ({acertos[:6]})"
    return f"jogador 2 com a shotgun: morreu em {t} quadros, {len(acertos)} acerto(s)"


CENAS = {f"arma_{t}": cena_arma(t) for t in NOMES}
CENAS.update({"pistola": cena_pistola, "pistola_off": cena_pistola_off, "coop": cena_coop})


def main():
    if len(sys.argv) > 2 and sys.argv[2] in CENAS:
        print(CENAS[sys.argv[2]]())
        return 0
    procs = {nome: subprocess.Popen([sys.executable, __file__, ROM, nome], stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE, text=True) for nome in CENAS}
    falhou = False
    for nome, p in procs.items():
        out, err = p.communicate()
        saida = out.strip() or (err.strip().splitlines()[-1] if err.strip() else "")
        print(f"[{'ok' if p.returncode == 0 else 'FALHOU'}] {nome}: {saida}")
        falhou |= p.returncode != 0
    return 1 if falhou else 0


if __name__ == "__main__":
    sys.exit(main())
