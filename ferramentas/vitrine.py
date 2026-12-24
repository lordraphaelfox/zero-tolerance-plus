"""vitrine - monta o vídeo curto de um mod (1080p60, sem narração) a partir das cenas do mdvideo.

Um item da lista por trecho, na ordem:
    Cena("troca", 0, 7.8, "switch X-Men mid-stage")            legenda embaixo (alto=True: em cima)
    Cartela("abertura", 0, 3.5, ["TÍTULO", "linha menor"])     texto no centro sobre a cena desfocada
    Compara("larga_original", "larga_plus", 7.4, 3.0, "original", "widescreen")   4:3 que se abre no meio
montar(itens, pasta_das_cenas, "musica", saida). As cenas passam pelo shader CRT (crt.py) já na ordem do vídeo.
Junto do vídeo saem NOME_folha.png (um quadro por item, para olhar) e NOME_tempos.txt (para os capítulos).
legenda = y do centro da legenda de baixo em 1080 linhas: 965 cai no placar; 895 fica logo acima de um placar de 24 linhas.
O 400x224 enche o 16:9 e o 320x224 fica centrado com barras, na mesma escala.
"""
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import crt
from PIL import Image, ImageDraw, ImageFont

FPS = "60000/1001"
FONTE = "C:/Windows/Fonts/bahnschrift.ttf"
TELA = f"setpts=N/({FPS})/TB,setsar=1,format=gbrp"
X264 = ["-c:v", "libx264", "-preset", "fast", "-threads", "8", "-crf", "17", "-pix_fmt", "yuv420p", "-r", FPS]
COR = "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"
TAGS = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]


@dataclass
class Cena:
    arquivo: str
    ini: float
    dur: float
    texto: str = ""
    alto: bool = False


@dataclass
class Cartela:
    arquivo: str
    ini: float
    dur: float
    linhas: list = field(default_factory=list)
    passo: float = 0.0          # segundos entre uma linha e a seguinte
    tamanhos: tuple = (64,)


@dataclass
class Compara:
    antes: str
    depois: str
    dur: float
    vira: float
    texto_antes: str
    texto_depois: str
    alto: bool = False          # legendas em cima, quando a base mostra a novidade (caixa de texto)


def _fonte(tam):
    f = ImageFont.truetype(FONTE, tam)
    f.set_variation_by_axes([700, 100])
    return f


def _texto(linhas, saida, largura=1720):
    """PNG 1920x1080 transparente; linhas = [(texto, y do centro, tamanho)]."""
    img = Image.new("RGBA", (1920, 1080))
    d = ImageDraw.Draw(img)
    for t, y, tam in linhas:
        f = _fonte(tam)
        while d.textlength(t, font=f) > largura:
            tam -= 2
            f = _fonte(tam)
        d.text((960, y + 4), t, font=f, anchor="mm", fill=(0, 0, 0, 170), stroke_width=9, stroke_fill=(0, 0, 0, 170))
        d.text((960, y), t, font=f, anchor="mm", fill="white", stroke_width=4, stroke_fill="black")
    img.save(saida)


def _sobe(n, ini, fim, dentro, fora):
    """Texto n entra em `ini` subindo 14 px com fade, e some em `fim`. ini/fim None = já estava / continua."""
    fades = ([f"fade=in:st={ini}:d=0.25:alpha=1"] if ini is not None else []) + (
        [f"fade=out:st={fim - 0.2}:d=0.2:alpha=1"] if fim is not None else [])
    y = f"14*max(0,1-(t-{ini})/0.25)" if ini is not None else "0"
    return (f"[{n}:v]{','.join(['format=rgba', *fades])}[t{n}];"
            f"[{dentro}][t{n}]overlay=0:'{y}':enable='gte(t,{ini or 0})'[{fora}]")


def _quadros(item):
    return round(item.dur * 60000 / 1001)


def _conta(arq):
    return int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-count_packets", "-show_entries",
                               "stream=nb_read_packets", "-of", "csv=p=0", str(arq)], capture_output=True, text=True).stdout.strip(" ,\n") or 0)


def _trecho(i, itens, video, inicios, tmp, legenda=965):
    item = itens[i]

    def entrada(k):
        return ["-threads", "4", "-ss", f"{(k - 0.5) / crt.HZ:.5f}", "-t", f"{(_quadros(item) + 2) / crt.HZ:.5f}", "-i", video]
    igual = lambda j: 0 <= j < len(itens) and isinstance(itens[j], Cena) and itens[j].texto == item.texto
    saida, png = tmp / f"t{i:02}.mkv", lambda k: tmp / f"t{i:02}_{k}.png"
    dur, ent, textos = item.dur, [], []
    if isinstance(item, Compara):
        ent = entrada(inicios[0]) + entrada(inicios[1])
        v = item.vira
        # o 4:3 fica no centro e se dissolve no Wide enquanto as laterais se abrem
        base = (f"[0:v]{TELA},settb=AVTB,fps={FPS}[a];[1:v]{TELA},settb=AVTB,fps={FPS}[b];"
                f"[a][b]xfade=transition=horzopen:duration=0.6:offset={v}[v0]")
        y = 118 if item.alto else legenda
        textos = [([(item.texto_antes, y, 76)], 0.15, v + 0.2), ([(item.texto_depois, y, 76)], v + 0.35, dur)]
    else:
        ent = entrada(inicios[0])
        if isinstance(item, Cartela):
            base = f"[0:v]{TELA},gblur=sigma=16,eq=brightness=-0.10:contrast=0.62[v0]"
            tam = [item.tamanhos[min(k, len(item.tamanhos) - 1)] for k in range(len(item.linhas))]
            alt = [t * 1.55 for t in tam]
            y = 540 - sum(alt) / 2
            for k, t in enumerate(item.linhas):
                textos.append(([(t, y + alt[k] / 2, tam[k])], 0.2 + k * item.passo, None if i == len(itens) - 1 else dur))
                y += alt[k]
        else:
            base = f"[0:v]{TELA}[v0]"
            if item.texto:
                textos = [([(item.texto, 118 if item.alto else legenda, 76)], None if igual(i - 1) else 0.15,
                           None if igual(i + 1) else dur)]
    filtro, n0, atual = [base], ent.count("-i"), "v0"
    for k, (linhas, a, b) in enumerate(textos):
        # a legenda de baixo cabe entre os marcadores do P1 e do P2 no placar
        _texto(linhas, png(k), 1130 if linhas[0][1] == 965 else 1720)
        ent += ["-loop", "1", "-r", FPS, "-t", str(dur), "-i", png(k)]
        filtro.append(_sobe(n0 + k, a, b, atual, f"v{k + 1}"))
        atual = f"v{k + 1}"
    filtro.append(f"[{atual}]{COR}[fim]")
    cmd = ["ffmpeg", "-y", "-v", "error", *map(str, ent), "-filter_complex", ";".join(filtro), "-map", "[fim]",
           "-frames:v", str(_quadros(item)), *X264, *TAGS, str(saida)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"trecho {i}: {r.stderr[-800:]}")
    n = _conta(saida)
    assert n == _quadros(item), f"trecho {i}: {n} quadros, esperava {_quadros(item)}"
    return saida


def _folha(itens, video):
    """Um quadro de cada item (dois na Compara) com número e tempo, e a lista de tempos."""
    momentos, linhas, t = [], [], 0.0
    for i, it in enumerate(itens):
        nome = f"{it.antes} -> {it.depois}" if isinstance(it, Compara) else it.arquivo
        texto = (f"{it.texto_antes} -> {it.texto_depois}" if isinstance(it, Compara)
                 else it.texto if isinstance(it, Cena) else " / ".join(it.linhas))
        linhas.append(f"{int(t // 60)}:{t % 60:04.1f}  {i:2}  {nome}  |  {texto}")
        partes = ((it.vira * 0.6, (it.vira + it.dur) / 2 + 0.3) if isinstance(it, Compara)
                  else (it.dur * (0.85 if isinstance(it, Cartela) else 0.55),))
        momentos += [(i, t + d) for d in partes]
        t += _quadros(it) * 1001 / 60000

    def um(m):
        b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{m[1]:.3f}", "-i", str(video), "-frames:v", "1", "-vf", "scale=480:270",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        return Image.frombytes("RGB", (480, 270), b)
    with ThreadPoolExecutor(4) as ex:
        imgs = list(ex.map(um, momentos))
    folha = Image.new("RGB", (4 * 480, -(-len(imgs) // 4) * 270))
    d = ImageDraw.Draw(folha)
    for k, ((i, m), img) in enumerate(zip(momentos, imgs)):
        x, y = k % 4 * 480, k // 4 * 270
        folha.paste(img, (x, y))
        d.text((x + 6, y + 4), f"{i}  {int(m // 60)}:{m % 60:04.1f}", font=_fonte(24), fill="yellow", stroke_width=3, stroke_fill="black")
    folha.save(video.with_name(video.stem + "_folha.png"))
    video.with_name(video.stem + "_tempos.txt").write_text("\n".join(linhas) + "\n", encoding="utf8")


def montar(itens, cenas, musica, saida, processos=3, legenda=965):
    cenas, saida = Path(cenas), Path(saida)
    tmp = cenas / "montagem"
    tmp.mkdir(exist_ok=True)
    saida.parent.mkdir(parents=True, exist_ok=True)
    trechos, donos = [], []
    for i, it in enumerate(itens):
        for arq, ini in ([(it.antes, 0), (it.depois, 0)] if isinstance(it, Compara) else [(it.arquivo, it.ini)]):
            trechos.append((cenas / f"{arq}.mkv", ini, _quadros(it)))
            donos.append(i)
    tem = {a: _conta(a) if a.exists() else 0 for a in {a for a, _, _ in trechos}}
    curtas = [f"{a.stem}: a partir de {ini} s sobram {max(0, tem[a] - round(ini * 60000 / 1001))} quadros, o item pede {q}"
              for a, ini, q in trechos if tem[a] - round(ini * 60000 / 1001) < q - 1]
    if curtas:
        raise SystemExit("cenas curtas demais (alongue o roteiro ou encurte o item):\n  " + "\n  ".join(curtas))
    guarda = tmp / "crt.json"                       # legenda nova não repete a passagem pelo shader
    chave = [crt.HZ, (crt.AQUI / "tocador.c").stat().st_mtime] + [[str(a), a.stat().st_mtime, b, c] for a, b, c in trechos]
    feito = json.loads(guarda.read_text()) if guarda.exists() else {}
    if feito.get("chave") != chave:
        video, inicios = crt.filtrar(trechos, tmp / "crt")
        feito = {"chave": chave, "video": str(video), "inicios": inicios}
        guarda.write_text(json.dumps(feito))
    por_item = [[k for k, d in zip(feito["inicios"], donos) if d == i] for i in range(len(itens))]
    with ThreadPoolExecutor(processos) as ex:
        partes = list(ex.map(lambda i: _trecho(i, itens, feito["video"], por_item[i], tmp, legenda), range(len(itens))))
    lista = tmp / "lista.txt"
    lista.write_text("".join(f"file '{p.name}'\n" for p in partes), encoding="utf8")
    total = sum(map(_quadros, itens)) * 1001 / 60000
    # loudnorm em uma passada alteraria a dinâmica: mede e aplica ganho fixo até -16 LUFS, com teto
    m = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(cenas / f"{musica}.mkv"), "-t", str(total), "-af", "ebur128",
                        "-f", "null", "-"], capture_output=True, text=True, encoding="utf8", errors="replace").stderr
    lufs = float(m.rsplit("I:", 1)[1].split("LUFS")[0])
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-i", str(lista), "-i", str(cenas / f"{musica}.mkv"),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af",
                    f"volume={-16 - lufs:.2f}dB,alimiter=limit=0.84:level=0,aresample=48000,"
                    f"afade=in:d=0.3,afade=out:st={total - 2:.2f}:d=2",
                    "-c:a", "aac", "-b:a", "256k", "-t", f"{total:.3f}", "-movflags", "+faststart", str(saida)], check=True)
    assert _conta(saida) == sum(map(_quadros, itens)), "o vídeo final perdeu quadros"
    _folha(itens, saida)
    print(f"{saida}  {total:.1f} s, música {lufs} -> -16 LUFS")
