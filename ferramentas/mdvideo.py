"""mdvideo - grava vídeo e som do mdtest, para as vitrines dos mods (vídeo curto, sem narração).

    from mdvideo import Gravador
    md = Gravador(rom, nucleo=..., pad=6)
    md.run(300)                  # fora de gravar() nada é gravado
    with md.gravar("cena.mkv"):  # FFV1 na resolução do jogo + PCM
        md.run(240, "RIGHT")

O resto é o MD de sempre (memória, estados, botões). Um Gravador por processo: no cenas.py do mod, cada cena é uma
função f(saida), e principal(CENAS, __file__) roda cada uma no seu processo, em paralelo.
"""
import contextlib
import ctypes as C
import os
import subprocess
import sys
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from mdtest import AUDIO_BATCH_CB, AUDIO_CB, MD, AVInfo

FPS = "60000/1001"


class Gravador(MD):
    def __init__(self, *a, **kw):
        self._ff = self._som = None
        super().__init__(*a, **kw)
        self._cb_som = (AUDIO_CB(self._amostra), AUDIO_BATCH_CB(self._lote))   # referência: o GC não pode levar
        self.lib.retro_set_audio_sample(self._cb_som[0])
        self.lib.retro_set_audio_sample_batch(self._cb_som[1])
        av = AVInfo()
        self.lib.retro_get_system_av_info(C.byref(av))
        self.hz = round(av.timing.sample_rate)

    def _amostra(self, e, d):
        if self._som is not None:
            self._som += int(e).to_bytes(2, "little", signed=True) + int(d).to_bytes(2, "little", signed=True)

    def _lote(self, dados, n):
        if self._som is not None:
            self._som += C.string_at(dados, n * 4)
        return n

    def run(self, frames=1, *botoes):
        if self._ff is None:
            return super().run(frames, *botoes)
        for _ in range(frames):
            super().run(1, *botoes)
            img = self.image()
            if img.size != self._tam:
                raise RuntimeError(f"a resolução mudou no meio da cena: {self._tam} -> {img.size}")
            self._ff.stdin.write(img.tobytes())
            self.gravados += 1
        return self

    @contextlib.contextmanager
    def gravar(self, saida):
        saida = Path(saida)
        saida.parent.mkdir(parents=True, exist_ok=True)
        mudo, wav = saida.with_suffix(".mudo.mkv"), saida.with_suffix(".wav")
        self._tam, self.gravados, self._som = self.image().size, 0, bytearray()
        self._ff = subprocess.Popen(
            ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % self._tam,
             "-r", FPS, "-i", "-", "-c:v", "ffv1", str(mudo)], stdin=subprocess.PIPE)
        try:
            yield self
        finally:
            ff, som, self._ff, self._som = self._ff, bytes(self._som), None, None
            ff.stdin.close()
            if ff.wait():
                raise RuntimeError("ffmpeg falhou ao gravar " + str(mudo))
        with wave.open(str(wav), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(self.hz)
            w.writeframes(som)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mudo), "-i", str(wav), "-c:v", "copy",
                        "-c:a", "pcm_s16le", str(saida)], check=True)
        os.remove(mudo)
        os.remove(wav)


def toca(md, texto):
    """Roteiro: "RIGHT:40 RIGHT+C:20 P2A:4 -:10" (botões:quadros, - = nada, P2 = controle 2)."""
    for passo in texto.split():
        b, n = passo.rsplit(":", 1)
        md.run(int(n), *([] if b == "-" else b.replace("P2", "2:").split("+")))


def principal(cenas, arquivo, processos=10):
    """cenas.py PASTA            todas as cenas
       cenas.py PASTA NOME...    só as que começam por NOME
    Com o nome exato de uma cena (e o que mais vier depois não sendo cena), roda aqui mesmo, neste processo."""
    cenas, pasta, pedidas = {f.__name__: f for f in cenas}, Path(sys.argv[1]).resolve(), sys.argv[2:]
    pasta.mkdir(parents=True, exist_ok=True)
    if pedidas and pedidas[0] in cenas and not any(p in cenas for p in pedidas[1:]):
        cenas[pedidas[0]](pasta / (pedidas[0] + ".mkv"))
        return 0
    nomes = [n for n in cenas if not pedidas or n.startswith(tuple(pedidas))]
    assert nomes, f"nenhuma cena com esse nome; existem: {', '.join(cenas)}"

    def um(n):
        r = subprocess.run([sys.executable, "-X", "utf8", arquivo, str(pasta), n], capture_output=True, text=True, encoding="utf8")
        return n, r.returncode, (r.stdout + r.stderr)[-600:]
    with ThreadPoolExecutor(processos) as ex:
        res = list(ex.map(um, nomes))
    for n, c, saida in res:
        print("FALHA" if c else "ok   ", n, saida.strip())
    return int(any(c for _, c, _ in res))
