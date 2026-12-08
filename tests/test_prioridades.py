"""Prioridade dos cozinheiros (seção 4.6), laço ocupado e fila de pedidos do snapshot."""
from __future__ import annotations

from core.jogo import Jogo
from core.modelos import Config, Modo, Pedido, Prato, StatusPedido, TipoTarefa


def _pedido(pid, itens, criado_em=0.0, prazo=100.0):
    return Pedido(id=pid, mesa=1, itens=itens, pontos=10, prazo=prazo, criado_em=criado_em)


def _executar_tudo(jogo, n_max=20):
    """Escolhe e conclui tarefas até acabar; devolve [(tipo, pedido_id), ...] na ordem."""
    ordem = []
    for _ in range(n_max):
        t = jogo.quadro.escolher(0)
        if t is None:
            break
        ordem.append((t.tipo, t.pedido_id, t.ingrediente))
        if t.recurso is not None:
            jogo.recursos[t.recurso].liberar()
        jogo.quadro.concluir(t)
    return ordem


def test_preparo_vem_antes_de_repor_quando_ainda_ha_estoque():
    jogo = Jogo(Config(estoque_inicial=3))            # tudo abaixo de 4: todas as reposições existem
    jogo.quadro.novo_pedido(_pedido(1, ('Queijo',)))
    primeira = jogo.quadro.escolher(0)
    assert primeira.tipo == TipoTarefa.CORTAR


def test_repor_ingrediente_zerado_sobe_na_frente_do_preparo():
    jogo = Jogo(Config())
    jogo.estoque.itens['Tomate'] = 0
    jogo.quadro.novo_pedido(_pedido(1, ('Queijo',)))
    primeira = jogo.quadro.escolher(0)
    assert primeira.tipo == TipoTarefa.REPOR and primeira.ingrediente == 'Tomate'


def test_montar_antes_de_lavar_quando_ha_pratos_limpos():
    jogo = Jogo(Config(n_pratos=6))
    jogo.quadro.novo_pedido(_pedido(1, ('Queijo',)))
    jogo.quadro.criar_lavagem(Prato(id=99, sujo=True))
    tipos = [t for t, _, _ in _executar_tudo(jogo)]
    assert tipos == [TipoTarefa.CORTAR, TipoTarefa.MONTAR, TipoTarefa.LAVAR]


def test_lavar_primeiro_quando_sobra_um_prato_limpo():
    jogo = Jogo(Config(n_pratos=2))                   # o pedido reserva 1: sobra 1 limpo
    jogo.quadro.novo_pedido(_pedido(1, ('Queijo',)))
    jogo.quadro.criar_lavagem(Prato(id=99, sujo=True))
    assert jogo.quadro.escolher(0).tipo == TipoTarefa.LAVAR


def test_preparo_segue_o_pedido_mais_antigo_e_nao_o_menor_prazo():
    jogo = Jogo(Config())
    jogo.quadro.novo_pedido(_pedido(1, ('Queijo',), criado_em=0.0, prazo=100.0))    # antigo, prazo longo
    jogo.quadro.novo_pedido(_pedido(2, ('Queijo',), criado_em=5.0, prazo=10.0))     # novo, vence antes
    assert jogo.quadro.escolher(0).pedido_id == 1


def _jogo_com_carne_zerada(modo):
    """Pedido 1 precisa de Carne (zerada, vai ao fogão); pedido 2 só precisa cortar Queijo."""
    jogo = Jogo(Config(modo=modo, atraso_critico=0))
    jogo.estoque.itens['Carne'] = 0
    jogo.quadro._reposicoes_ativas.add('Carne')       # sem tarefa REPOR no caminho do teste
    jogo.quadro.novo_pedido(_pedido(1, ('Carne',), criado_em=0.0))
    jogo.quadro.novo_pedido(_pedido(2, ('Queijo',), criado_em=1.0))
    return jogo


def test_tarefa_sem_estoque_nao_pega_recurso_a_toa():
    """Antes, o cozinheiro pegava o fogão, falhava no estoque e devolvia (acordando todo mundo)."""
    jogo = _jogo_com_carne_zerada(Modo.SEGURO)
    t = jogo.quadro.escolher(0)
    assert t.pedido_id == 2 and t.tipo == TipoTarefa.CORTAR
    assert jogo.recursos['fogoes'].snapshot()['max_em_uso'] == 0


def test_inseguro_tambem_ignora_tarefa_sem_estoque():
    jogo = _jogo_com_carne_zerada(Modo.INSEGURO)
    t = jogo.quadro.escolher(0)
    assert t.pedido_id == 2 and t.tipo == TipoTarefa.CORTAR
    assert jogo.recursos['fogoes'].snapshot()['max_em_uso'] == 0


def test_snapshot_so_traz_pedidos_ativos():
    jogo = Jogo(Config())
    for i in (1, 2, 3, 4):
        jogo.quadro.novo_pedido(_pedido(i, ('Queijo',)))
    jogo.quadro.reservar_pratos()
    jogo.quadro.transicionar(jogo.quadro.pedido(1), StatusPedido.EM_PREPARO, StatusPedido.PRONTO)
    jogo.quadro.transicionar(jogo.quadro.pedido(1), StatusPedido.PRONTO, StatusPedido.SERVIDO)
    jogo.quadro.cancelar_pedido(jogo.quadro.pedido(2))
    ids = [p['id'] for p in jogo.quadro.snapshot()['pedidos']]
    assert ids == [3, 4]                              # servido e cancelado saem da fila
