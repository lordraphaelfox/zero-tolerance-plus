"""mdsprite - recorta personagens do jogo com fundo transparente, para a thumb da vitrine.

    from mdsprite import quadros, recorta
    quadros(md, "RIGHT:10 B:4 -:20", pasta, "heroi")     # heroi_003.png, ... e a folha numerada folha_heroi.png
    recorta(pasta / "heroi_012.png", (x0, y0, x1, y1), pasta / "heroi.png")     # apara e amplia sem borrar

Desenha a tabela de sprites do VDP (endereço e largura lidos dos registradores). O que o jogo desenha como
cenário (plano A/B) não aparece: chefe grande costuma ser cenário.
"""
from pathlib import Path

from mdtest import VRAM_NO_STATE
from PIL import Image, ImageDraw


def sprites(md):
    """Camada de sprites da tela atual, RGBA, no tamanho da imagem do jogo."""
    v, c, reg = md.vram(), md.cram(), md.save_state()[VRAM_NO_STATE + 0x10100:][:0x20]
    larg, alt = md.image().size
    h40 = reg[12] & 1
    base, margem = (reg[5] & (0x7E if h40 else 0x7F)) << 9, (larg - (320 if h40 else 256)) // 2
    img = Image.new("RGBA", (larg, alt))
    px, lista, i = img.load(), [], 0
    for _ in range(80 if h40 else 64):
        o = base + i * 8
        pal = [v[o + k] << 8 | v[o + k + 1] for k in (0, 2, 4, 6)]
        lista.append(((pal[3] & 0x1FF) - 128 + margem, (pal[0] & 0x3FF) - 128, pal[1] >> 8 & 15, pal[2]))
        i = pal[1] & 0x7F
        if not i:
            break
    for x, y, s, a in reversed(lista):
        w, h, p = (s >> 2) + 1, (s & 3) + 1, (a >> 13 & 3) * 16
        for yy in range(max(0, -y), min(h * 8, alt - y)):
            for xx in range(max(0, -x), min(w * 8, larg - x)):
                sx = w * 8 - 1 - xx if a & 0x800 else xx
                sy = h * 8 - 1 - yy if a & 0x1000 else yy
                b = v[((a + (sx >> 3) * h + (sy >> 3)) & 0x7FF) * 32 + (sy & 7) * 4 + (sx & 7) // 2]
                k = b & 15 if sx & 1 else b >> 4
                if k:
                    m = c[p + k]
                    px[x + xx, y + yy] = (*((m >> n & 7) * 255 // 7 for n in (0, 3, 6)), 255)
    return img


def quadros(md, roteiro, pasta, nome, cada=3):
    pasta, n, feitos = Path(pasta), 0, []
    pasta.mkdir(parents=True, exist_ok=True)
    for passo in roteiro.split():
        b, k = passo.rsplit(":", 1)
        for _ in range(int(k)):
            md.run(1, *([] if b == "-" else b.replace("P2", "2:").split("+")))
            n += 1
            if n % cada == 0:
                img = sprites(md)
                img.save(pasta / f"{nome}_{n:03}.png")
                feitos.append((n, img))
    feitos = feitos[::max(1, -(-len(feitos) // 20))]
    larg, alt = feitos[0][1].size
    folha = Image.new("RGB", (5 * larg, -(-len(feitos) // 5) * alt), "#406080")
    d = ImageDraw.Draw(folha)
    for k, (n, img) in enumerate(feitos):
        x, y = k % 5 * larg, k // 5 * alt
        folha.paste(img, (x, y), img)
        d.rectangle((x, y, x + larg - 1, y + alt - 1), outline="black")
        d.text((x + 4, y + 4), f"{n:03}", fill="yellow")
    folha.save(pasta / f"folha_{nome}.png")
    return pasta / f"folha_{nome}.png"


def recorta(arquivo, caixa, saida, escala=6):
    img = Image.open(arquivo).convert("RGBA").crop(caixa)
    img = img.crop(img.getbbox())
    img.resize((img.width * escala, img.height * escala), Image.NEAREST).save(saida)
