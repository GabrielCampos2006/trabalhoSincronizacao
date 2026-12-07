from __future__ import annotations

import random

import config
from core.gerador import sortear_pedido
from core.modelos import StatusPedido


def _soma_duracoes(itens):
    total = config.DURACAO_MONTAGEM
    for nome in itens:
        total += sum(p.duracao for p in config.CATALOGO[nome].passos)
    return total


def test_pedido_tem_campos_basicos():
    pedido = sortear_pedido(random.Random(1), id_pedido=7, mesa=3, agora=12.5)
    assert pedido.id == 7
    assert pedido.mesa == 3
    assert pedido.criado_em == 12.5
    assert pedido.status == StatusPedido.NA_FILA


def test_itens_seguem_algum_modelo():
    rng = random.Random(42)
    for i in range(500):
        pedido = sortear_pedido(rng, i, 1, 0.0)
        # tem que bater com pelo menos um modelo: obrigatórios no começo,
        # extras permitidos, sem repetição e quantidade dentro do limite
        ok = False
        for modelo in config.MODELOS_PEDIDO:
            obrig = tuple(modelo['obrigatorios'])
            if pedido.itens[:len(obrig)] != obrig:
                continue
            extras = pedido.itens[len(obrig):]
            if (all(e in modelo['extras'] for e in extras)
                    and len(set(extras)) == len(extras)
                    and modelo['extras_min'] <= len(extras) <= modelo['extras_max']):
                ok = True
        assert ok, pedido.itens


def test_pontos_e_prazo():
    rng = random.Random(3)
    for i in range(200):
        pedido = sortear_pedido(rng, i, 1, 0.0)
        valor = sum(config.CATALOGO[n].valor for n in pedido.itens)
        assert pedido.pontos == valor + config.VALOR_MONTAGEM
        esperado = config.PRAZO_BASE + config.FATOR_PRAZO * _soma_duracoes(pedido.itens)
        assert pedido.prazo == esperado


def test_mesma_semente_mesmo_pedido():
    # a demo usa --semente para repetir a mesma partida, então isso precisa valer
    rng_a, rng_b = random.Random(99), random.Random(99)
    a = [sortear_pedido(rng_a, i, 1, 0.0).itens for i in range(20)]
    b = [sortear_pedido(rng_b, i, 1, 0.0).itens for i in range(20)]
    assert a == b


def test_chances_aproximadas():
    # com muitos sorteios, a frequência de cada modelo fica perto da 'chance'
    rng = random.Random(2026)
    n = 4000
    contagem = {m['nome']: 0 for m in config.MODELOS_PEDIDO}
    for i in range(n):
        itens = sortear_pedido(rng, i, 1, 0.0).itens
        if itens[:3] == ('Pao', 'Carne', 'Batata'):
            contagem['Combo'] += 1
        elif itens[:2] == ('Pao', 'Carne'):
            contagem['Sanduiche'] += 1
        elif itens[:2] == ('Alface', 'Tomate'):
            contagem['Salada'] += 1
        else:
            contagem['Porcao de batata'] += 1
    for modelo in config.MODELOS_PEDIDO:
        assert abs(contagem[modelo['nome']] / n - modelo['chance']) < 0.04
