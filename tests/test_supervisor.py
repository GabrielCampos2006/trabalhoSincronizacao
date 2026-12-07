"""Testes do Supervisor (sem subir as threads: chamamos verificar() na mão). Dono: Denis."""
from __future__ import annotations

from core.jogo import Jogo
from core.modelos import Config, EstadoMesa, Pedido, Prato, StatusPedido
from core.supervisor import Supervisor


def _jogo_com_pedido(prazo=10.0):
    jogo = Jogo(Config(n_mesas=2))
    mesa = jogo.salao.sentar(1)
    pedido = Pedido(id=1, mesa=mesa, itens=('Pao', 'Carne'), pontos=20,
                    prazo=prazo, criado_em=0.0)
    jogo.quadro.novo_pedido(pedido)
    return jogo, pedido


def _relogio(jogo, t):
    jogo.agora = lambda: t       # relógio falso para não precisar esperar


def test_dentro_da_paciencia_nada_acontece():
    jogo, pedido = _jogo_com_pedido(prazo=10.0)
    _relogio(jogo, 14.9)          # paciência = 1,5 x 10 = 15 s
    Supervisor(jogo).verificar()
    assert pedido.status == StatusPedido.NA_FILA
    assert jogo.placar.erros == 0


def test_paciencia_esgotada_cancela_e_libera_mesa():
    jogo, pedido = _jogo_com_pedido(prazo=10.0)
    _relogio(jogo, 15.1)
    Supervisor(jogo).verificar()
    assert pedido.status == StatusPedido.CANCELADO
    assert jogo.placar.pontos == -10 and jogo.placar.erros == 1
    assert jogo.salao.mesa(pedido.mesa).estado == EstadoMesa.LIVRE


def test_cancelar_em_preparo_devolve_o_prato_reservado():
    jogo, pedido = _jogo_com_pedido()
    jogo.quadro.reservar_pratos()
    assert pedido.status == StatusPedido.EM_PREPARO
    assert jogo.recursos['pratos'].em_uso == 1
    _relogio(jogo, 100.0)
    Supervisor(jogo).verificar()
    assert jogo.recursos['pratos'].em_uso == 0


def test_cancelar_pronto_manda_o_prato_para_lavar():
    jogo, pedido = _jogo_com_pedido()
    jogo.quadro.reservar_pratos()
    jogo.quadro.transicionar(pedido, StatusPedido.EM_PREPARO, StatusPedido.PRONTO)
    jogo.balcao.colocar(Prato(id=1, pedido_id=1, mesa=pedido.mesa))
    _relogio(jogo, 100.0)
    Supervisor(jogo).verificar()
    assert jogo.balcao.snapshot() == []
    assert jogo.sujos.snapshot() == 1


def test_fim_da_refeicao_suja_a_mesa():
    jogo, pedido = _jogo_com_pedido()
    mesa = jogo.salao.mesa(pedido.mesa)
    jogo.salao.transicionar(mesa.numero, EstadoMesa.ESPERANDO, EstadoMesa.COMENDO)
    mesa.termina_em = 20.0
    _relogio(jogo, 19.0)
    Supervisor(jogo).verificar()
    assert mesa.estado == EstadoMesa.COMENDO
    _relogio(jogo, 20.0)
    Supervisor(jogo).verificar()
    assert mesa.estado == EstadoMesa.SUJA
