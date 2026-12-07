"""Supervisor: relógios do salão e fim da partida. Dono: Denis.

CONTRATO do run() (hoje só espera o jogo encerrar; implementar no marco M4)
    a cada 0,25 s (respeitando a pausa):
      - mesa COMENDO com agora >= termina_em: salao.transicionar(n, COMENDO, SUJA)
      - pedido com agora > criado_em + FATOR_PACIENCIA * prazo e mesa ESPERANDO:
            anterior = jogo.quadro.cancelar_pedido(pedido)
            se anterior is not None (ganhou):
                NA_FILA: nada | EM_PREPARO: jogo.recursos['pratos'].liberar()
                PRONTO: prato = jogo.balcao.remover(pedido.id); jogo.sujos.empilhar(prato)
                jogo.placar.registrar(-10, 'cancelado', 'supervisor')
                jogo.salao.transicionar(pedido.mesa, ESPERANDO, LIVRE)
      - fim da partida: o próprio Jogo.terminou() decide (tempo ou erros); o Supervisor só
        avisa a interface pelo snapshot['fim'].
"""
from __future__ import annotations

import threading

import config
from core.modelos import EstadoMesa, StatusPedido


class Supervisor(threading.Thread):
    def __init__(self, jogo):
        super().__init__(name='supervisor', daemon=True)
        self.jogo = jogo

    INTERVALO = 0.25

    def run(self) -> None:
        while not self.jogo.parar.is_set():
            self.jogo.parar.wait(self.INTERVALO)
            if self.jogo.pausado.is_set() or self.jogo.parar.is_set():
                continue        # pausado: os relógios não andam, nada a verificar
            self.verificar()

    def verificar(self) -> None:
        """Uma rodada de verificação (separada do run para dar para testar sem thread)."""
        jogo = self.jogo
        agora = jogo.agora()
        for mesa in jogo.salao.mesas:
            # leitura rápida sem lock; quem decide de verdade é o transicionar()
            if mesa.estado == EstadoMesa.COMENDO:
                if mesa.termina_em is not None and agora >= mesa.termina_em:
                    jogo.salao.transicionar(mesa.numero, EstadoMesa.COMENDO, EstadoMesa.SUJA)

            elif mesa.estado == EstadoMesa.ESPERANDO and mesa.pedido_id is not None:
                pedido = jogo.quadro.pedido(mesa.pedido_id)
                if pedido is None:
                    continue
                if agora > pedido.criado_em + config.FATOR_PACIENCIA * pedido.prazo:
                    self.cancelar(pedido)

    def cancelar(self, pedido) -> None:
        jogo = self.jogo
        anterior = jogo.quadro.cancelar_pedido(pedido)
        if anterior is None:
            return              # perdeu a corrida: o garçom serviu antes
        if anterior == StatusPedido.EM_PREPARO:
            jogo.recursos['pratos'].liberar()     # o prato reservado volta limpo
        elif anterior == StatusPedido.PRONTO:
            prato = jogo.balcao.remover(pedido.id)
            if prato is not None:
                jogo.sujos.empilhar(prato)        # já foi usado: vai para a pia
            # se for None, o prato está na bandeja; o garçom descarta no balcão de sujos
        jogo.placar.registrar(-10, 'cancelado', self.name)
        jogo.salao.transicionar(pedido.mesa, EstadoMesa.ESPERANDO, EstadoMesa.LIVRE)
