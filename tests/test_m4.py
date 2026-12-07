"""Marco M4: o salão funciona sozinho com o garçom automático. Dono: Denis."""
from __future__ import annotations

import threading
import time

from core.jogo import Jogo
from core.modelos import Config


def test_marco_m4_clientes_chegam_comem_e_pratos_voltam():
    antes = threading.active_count()
    cfg = Config(garcom_auto=True, escala_tempo=0.1, intervalo_clientes=(0.3, 0.6),
                 tempo_comer=(5, 8), semente=1)
    jogo = Jogo(cfg)
    jogo.iniciar()
    time.sleep(8)
    snap = jogo.snapshot()
    jogo.encerrar()

    assert snap['servidos'] > 5                      # clientes foram atendidos
    assert jogo.auditoria.lavagens_por_prato         # pratos voltaram pela pia
    assert snap['recursos']['mesas']['max_em_uso'] <= cfg.n_mesas
    assert snap['recursos']['pratos']['max_em_uso'] <= cfg.n_pratos
    assert threading.active_count() == antes         # nenhuma thread sobrou
