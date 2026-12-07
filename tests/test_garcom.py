from __future__ import annotations

from core.garcom import aplicar, calcular_pontos
from core.jogo import Jogo
from core.modelos import Comando, Config, EstadoMesa, Pedido, Prato, StatusPedido, TipoComando


def _pedido(pontos=20, prazo=40.0, criado_em=100.0):
    return Pedido(id=1, mesa=1, itens=('Pao', 'Carne'), pontos=pontos,
                  prazo=prazo, criado_em=criado_em)


def test_entrega_imediata_ganha_bonus_cheio():
    assert calcular_pontos(_pedido(), 100.0) == (30, 'servido')


def test_entrega_na_metade_do_prazo():
    # sobrou metade do prazo -> bônus de 25%
    assert calcular_pontos(_pedido(), 120.0) == (25, 'servido')


def test_entrega_no_limite_ainda_conta_no_prazo():
    assert calcular_pontos(_pedido(), 140.0) == (20, 'servido')


def test_entrega_atrasada_vale_metade():
    assert calcular_pontos(_pedido(), 140.1) == (10, 'atrasado')
    assert calcular_pontos(_pedido(pontos=25), 500.0) == (12, 'atrasado')


# ---------- aplicar() ----------

def _jogo_com_pedido_pronto():
    jogo = Jogo(Config(n_mesas=2))
    jogo.agora = lambda: 5.0
    mesa = jogo.salao.sentar(1)
    pedido = _pedido(criado_em=0.0)
    pedido.mesa = mesa
    jogo.quadro.novo_pedido(pedido)
    jogo.quadro.reservar_pratos()
    jogo.quadro.transicionar(pedido, StatusPedido.EM_PREPARO, StatusPedido.PRONTO)
    jogo.balcao.colocar(Prato(id=1, pedido_id=pedido.id, mesa=mesa))
    return jogo, pedido, mesa


def test_ciclo_completo_do_garcom():
    jogo, pedido, n = _jogo_com_pedido_pronto()
    assert aplicar(jogo, Comando(TipoComando.PEGAR, 'balcao_saida')) == 'Pegou 1 prato(s)'
    msg = aplicar(jogo, Comando(TipoComando.ENTREGAR, f'mesa:{n}'))
    assert pedido.status == StatusPedido.SERVIDO
    assert jogo.placar.pontos > 0 and msg.startswith(f'Mesa {n}')
    mesa = jogo.salao.mesa(n)
    assert mesa.estado == EstadoMesa.COMENDO and mesa.termina_em > 5.0
    assert jogo.bandeja == []

    jogo.salao.transicionar(n, EstadoMesa.COMENDO, EstadoMesa.SUJA)    # (papel do Supervisor)
    aplicar(jogo, Comando(TipoComando.PEGAR, f'mesa:{n}'))
    assert mesa.estado == EstadoMesa.LIVRE and jogo.bandeja[0].sujo
    aplicar(jogo, Comando(TipoComando.ENTREGAR, 'balcao_sujos'))
    assert jogo.bandeja == [] and jogo.sujos.snapshot() == 1


def test_bandeja_tem_limite():
    jogo = Jogo(Config(bandeja_max=2))
    for i in range(3):
        jogo.balcao.colocar(Prato(id=i, pedido_id=i, mesa=1))
    aplicar(jogo, Comando(TipoComando.PEGAR, 'balcao_saida'))
    assert len(jogo.bandeja) == 2
    assert aplicar(jogo, Comando(TipoComando.PEGAR, 'balcao_saida')) == 'Bandeja cheia'


def test_entregar_depois_do_cancelamento_nao_pontua():
    jogo, pedido, n = _jogo_com_pedido_pronto()
    aplicar(jogo, Comando(TipoComando.PEGAR, 'balcao_saida'))
    jogo.quadro.cancelar_pedido(pedido)          # o Supervisor ganhou a corrida
    aplicar(jogo, Comando(TipoComando.ENTREGAR, f'mesa:{n}'))
    assert jogo.placar.pontos == 0
    # o prato que sobrou na bandeja vai para a pia
    aplicar(jogo, Comando(TipoComando.ENTREGAR, 'balcao_sujos'))
    assert jogo.bandeja == [] and jogo.sujos.snapshot() == 1


def test_comandos_da_interface_sao_ignorados():
    jogo = Jogo(Config())
    assert aplicar(jogo, Comando(TipoComando.PAUSAR)) == ''
