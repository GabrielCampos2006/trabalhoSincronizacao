from __future__ import annotations

from core.garcom import calcular_pontos
from core.modelos import Pedido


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
