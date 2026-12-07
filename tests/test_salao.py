"""Testes do Salao (mesas). Dono: Denis."""
from __future__ import annotations

import threading

from core.jogo import Jogo
from core.modelos import Config, EstadoMesa


def test_sentar_ocupa_mesas_ate_acabar():
    jogo = Jogo(Config(n_mesas=3))
    assert [jogo.salao.sentar(i) for i in (1, 2, 3)] == [1, 2, 3]
    assert jogo.salao.sentar(4) is None          # salão cheio: cliente vai embora
    assert jogo.salao.mesa(2).estado == EstadoMesa.ESPERANDO
    assert jogo.salao.mesa(2).pedido_id == 2


def test_transicionar_so_vale_do_estado_certo():
    jogo = Jogo(Config(n_mesas=2))
    n = jogo.salao.sentar(10)
    assert not jogo.salao.transicionar(n, EstadoMesa.COMENDO, EstadoMesa.SUJA)
    assert jogo.salao.transicionar(n, EstadoMesa.ESPERANDO, EstadoMesa.COMENDO)
    assert jogo.salao.mesa(n).estado == EstadoMesa.COMENDO


def test_liberar_mesa_limpa_e_devolve_a_vaga():
    jogo = Jogo(Config(n_mesas=1))
    n = jogo.salao.sentar(5)
    jogo.salao.mesa(n).termina_em = 99.0
    assert jogo.salao.sentar(6) is None
    assert jogo.salao.transicionar(n, EstadoMesa.ESPERANDO, EstadoMesa.LIVRE)
    mesa = jogo.salao.mesa(n)
    assert (mesa.pedido_id, mesa.prato, mesa.termina_em) == (None, None, None)
    assert jogo.recursos['mesas'].em_uso == 0
    assert jogo.salao.sentar(6) == n             # a vaga voltou


def test_snapshot():
    jogo = Jogo(Config(n_mesas=2))
    n = jogo.salao.sentar(1)
    jogo.salao.transicionar(n, EstadoMesa.ESPERANDO, EstadoMesa.COMENDO)
    jogo.salao.mesa(n).termina_em = 10.0         # jogo não iniciado: agora() = 0
    snap = jogo.salao.snapshot()
    assert snap[0] == {'numero': 1, 'estado': 'COMENDO', 'pedido_id': 1, 'refeicao_restante': 10.0}
    assert snap[1] == {'numero': 2, 'estado': 'LIVRE', 'pedido_id': None, 'refeicao_restante': None}


def test_muitas_threads_sentando_ao_mesmo_tempo():
    jogo = Jogo(Config(n_mesas=5))
    resultados = []
    largada = threading.Barrier(30)

    def cliente(i):
        largada.wait()
        resultados.append(jogo.salao.sentar(i))

    threads = [threading.Thread(target=cliente, args=(i,)) for i in range(30)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    sentados = [r for r in resultados if r is not None]
    assert sorted(sentados) == [1, 2, 3, 4, 5]   # cada mesa para um cliente só
    assert jogo.recursos['mesas'].max_em_uso <= 5


def test_so_uma_thread_ganha_a_transicao():
    jogo = Jogo(Config(n_mesas=1))
    n = jogo.salao.sentar(1)
    ganhou = []
    largada = threading.Barrier(10)

    def tenta():
        largada.wait()
        ganhou.append(jogo.salao.transicionar(n, EstadoMesa.ESPERANDO, EstadoMesa.LIVRE))

    threads = [threading.Thread(target=tenta) for _ in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert ganhou.count(True) == 1
    assert jogo.recursos['mesas'].em_uso == 0    # liberou uma vez só
