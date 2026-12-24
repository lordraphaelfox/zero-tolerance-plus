"""vez - fila entre sessões para o que o PC só tem um (RetroArch do shader, Affinity).

    with vez("crt"): ...      espera a vez; a trava é do Windows e some sozinha se o processo cair
"""
import msvcrt
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def vez(nome, limite=3600):
    with open(Path(tempfile.gettempdir()) / f"vitrine_{nome}.trava", "a+b") as f:
        t0 = time.time()
        while True:
            f.seek(0)
            try:
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                if time.time() - t0 > limite:
                    raise TimeoutError(f"outra sessão segura '{nome}' há mais de {limite // 60} min") from None
                if time.time() - t0 < 1:
                    print(f"outra sessão está usando '{nome}'; esperando a vez", flush=True)
                time.sleep(1)
        try:
            yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
