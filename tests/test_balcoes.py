"""Testes do BalcaoSaida e da PilhaSuja. Dono: Denis."""
from __future__ import annotations

import threading

from core.jogo import Jogo
from core.modelos import Config, Modo, Prato


def _prato(i):
    return Prato(id=i, pedido_id=100 + i, mesa=i)


def test_balcao_pega_os_mais_antigos_primeiro():
    jogo = Jogo(Config())
    for i in range(1, 5):
        jogo.balcao.colocar(_prato(i))
    assert [p.id for p in jogo.balcao.pegar(2)] == [1, 2]
    assert [p.id for p in jogo.balcao.pegar(5)] == [3, 4]
    assert jogo.balcao.pegar(2) == []
    assert jogo.balcao.pegar(0) == []


def test_balcao_remover_e_snapshot():
    jogo = Jogo(Config())
    jogo.balcao.colocar(_prato(1))
    jogo.balcao.colocar(_prato(2))
    assert jogo.balcao.remover(999) is None
    assert jogo.balcao.remover(102).id == 2
    assert jogo.balcao.snapshot() == [{'prato_id': 1, 'pedido_id': 101, 'mesa': 1}]


def test_pilha_empilhar_suja_o_prato_e_cria_lavagem():
    jogo = Jogo(Config())
    prato = _prato(1)
    jogo.sujos.empilhar(prato)
    assert prato.sujo and prato.ciclo == 1
    assert jogo.sujos.snapshot() == 1
    assert jogo.quadro.snapshot()['tarefas_prontas'] == 1     # a tarefa LAVAR
    assert jogo.sujos.retirar() is prato
    assert jogo.sujos.retirar() is None


def test_pilha_segura_nunca_entrega_o_mesmo_prato_duas_vezes():
    jogo = Jogo(Config())
    for i in range(50):
        jogo.sujos.empilhar(_prato(i))
    retirados = []
    largada = threading.Barrier(8)

    def cozinheiro():
        largada.wait()
        while (prato := jogo.sujos.retirar()) is not None:
            retirados.append(prato.id)

    threads = [threading.Thread(target=cozinheiro) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(retirados) == list(range(50))


def test_pilha_insegura_pode_repetir_prato():
    # Só mostra o efeito: com o sleep na janela, 8 threads disputando 1 prato
    # quase sempre pegam o mesmo prato mais de uma vez. Não falha se não acontecer.
    jogo = Jogo(Config(modo=Modo.INSEGURO, atraso_critico=0.01))
    jogo.sujos.empilhar(_prato(1))
    retirados = []
    largada = threading.Barrier(8)

    def cozinheiro():
        largada.wait()
        prato = jogo.sujos.retirar()
        if prato is not None:
            retirados.append(prato.id)

    threads = [threading.Thread(target=cozinheiro) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print('prato 1 retirado', len(retirados), 'vez(es)')
    assert len(retirados) >= 1
