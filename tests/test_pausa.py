"""A pausa congela as tarefas dos cozinheiros; encerrar acorda na hora."""
import threading
import time

from core.cozinheiro import Cozinheiro
from core.jogo import Jogo
from core.modelos import Config


def _dormir_em_thread(jogo, segundos):
    t = threading.Thread(target=Cozinheiro(jogo, 0)._dormir, args=(segundos,), daemon=True)
    t.start()
    return t


def test_pausa_congela_a_espera_do_cozinheiro():
    jogo = Jogo(Config())
    t = _dormir_em_thread(jogo, 0.3)
    time.sleep(0.05)
    jogo.pausar()
    time.sleep(0.6)                                   # o dobro da espera: sem pausa já teria acabado
    assert t.is_alive()
    jogo.continuar()
    t.join(timeout=2)
    assert not t.is_alive()


def test_parar_acorda_a_espera_na_hora():
    jogo = Jogo(Config())
    t = _dormir_em_thread(jogo, 30)
    time.sleep(0.05)
    jogo.parar.set()
    t.join(timeout=1)
    assert not t.is_alive()
