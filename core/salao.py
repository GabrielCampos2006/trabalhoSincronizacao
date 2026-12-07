"""Salão: as mesas. Dono: Denis.

CONTRATO
- Salao(jogo)
- mesas: list[Mesa]   (config.n_mesas mesas, numeradas a partir de 1)
- mesa(numero) -> Mesa
- sentar(id_pedido) -> int | None
    Tenta pegar uma mesa: jogo.recursos['mesas'].tentar(); se deu, escolhe uma LIVRE, faz
    LIVRE -> ESPERANDO, grava pedido_id e devolve o número. None se não há mesa (o cliente vai embora).
- transicionar(numero, de, para) -> bool
    Só vale se o estado ainda for 'de'; True só para quem ganhou. ÚNICA forma de mudar o estado.
    Quando 'para' é LIVRE: limpa pedido_id, prato e termina_em e chama
    jogo.recursos['mesas'].liberar().
- snapshot() -> list[dict]
    [{'numero', 'estado', 'pedido_id', 'refeicao_restante'}]   refeicao_restante: segundos ou None
"""
from __future__ import annotations

import threading

from core.modelos import EstadoMesa, Mesa


class Salao:
    def __init__(self, jogo):
        self.jogo = jogo
        self.lock = threading.Lock()
        self.mesas = [Mesa(numero=i + 1) for i in range(jogo.config.n_mesas)]

    def mesa(self, numero: int) -> Mesa:
        return self.mesas[numero - 1]

    def sentar(self, id_pedido: int) -> int | None:
        # O semáforo das mesas diz SE tem lugar; o lock decide QUAL mesa.
        if not self.jogo.recursos['mesas'].tentar():
            return None
        with self.lock:
            for mesa in self.mesas:
                if mesa.estado == EstadoMesa.LIVRE:
                    mesa.estado = EstadoMesa.ESPERANDO
                    mesa.pedido_id = id_pedido
                    return mesa.numero
        # Só chega aqui no modo INSEGURO (o tentar() sempre deixa passar):
        # não achou mesa livre, então devolve a vaga que "pegou".x
        self.jogo.recursos['mesas'].liberar()
        return None

    def transicionar(self, numero: int, de: EstadoMesa, para: EstadoMesa) -> bool:
        mesa = self.mesa(numero)
        with self.lock:
            # Compara e troca: se outra thread já mudou o estado, esta perde.
            if mesa.estado != de:
                return False
            mesa.estado = para
            if para == EstadoMesa.LIVRE:
                mesa.pedido_id = None
                mesa.prato = None
                mesa.termina_em = None
        # liberar() avisa o QuadroTarefas, que tem lock próprio. Chamando fora do
        # nosso lock, nunca seguramos dois locks ao mesmo tempo (evita deadlock).
        if para == EstadoMesa.LIVRE:
            self.jogo.recursos['mesas'].liberar()
        return True

    def snapshot(self) -> list:
        agora = self.jogo.agora()
        with self.lock:
            resultado = []
            for mesa in self.mesas:
                restante = None
                if mesa.estado == EstadoMesa.COMENDO and mesa.termina_em is not None:
                    restante = max(0.0, mesa.termina_em - agora)
                resultado.append({'numero': mesa.numero, 'estado': mesa.estado.name,
                                  'pedido_id': mesa.pedido_id, 'refeicao_restante': restante})
            return resultado
