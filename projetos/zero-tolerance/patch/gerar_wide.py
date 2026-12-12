"""Gera patch/wide_tab.inc: tabelas de ângulo dos raios para a vista larga.

O jogo original usa 129 ângulos em $9124 para 128 colunas de 2 px (256 px), com
a coluna 64 no centro e a mesma distância focal de 64 colunas:
    ângulo(i) = trunc(atan((i - 64) / 64) * 256 / pi)   (512 = volta inteira)
A fórmula reproduz a tabela original byte a byte. Para uma vista de N colunas com
centro C (mesma focal, mais campo de visão), a tabela tem N + 1 entradas.

Rodar:  python projetos\\zero-tolerance\\patch\\gerar_wide.py
"""
import math
from pathlib import Path

AQUI = Path(__file__).resolve().parent


def tabela(n: int, c: int) -> list[int]:
    return [int(math.atan((i - c) / 64) * 256 / math.pi) for i in range(n + 1)]


def main():
    linhas = ["; Gerado por gerar_wide.py: não editar à mão.", ""]
    for nome, n, c in (("TabAng200", 200, 100), ("TabAng100", 100, 50)):
        t = tabela(n, c)
        linhas.append(f"{nome}:                      ; {n} colunas, centro {c}: {t[0]}..{t[-1]}")
        for k in range(0, len(t), 12):
            linhas.append("        dc.w    " + ",".join(str(v) for v in t[k:k + 12]))
        linhas.append("")
    (AQUI / "wide_tab.inc").write_text("\n".join(linhas), encoding="utf-8")
    assert tabela(128, 64)[0] == -64 and tabela(128, 64)[60] == -5


if __name__ == "__main__":
    main()
