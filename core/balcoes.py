"""Balcão de saída (pratos prontos) e pilha de pratos sujos. Dono: Denis. Ambos com Lock.

BalcaoSaida(jogo)
- colocar(prato)                Chamado pelo Cozinheiro depois de montar.
- pegar(vagas) -> list[Prato]   Tira até 'vagas' pratos, os mais antigos primeiro (bandeja do garçom).
- remover(pedido_id) -> Prato | None   Tira o prato de um pedido cancelado (Supervisor).
- snapshot() -> list[dict]      [{'prato_id', 'pedido_id', 'mesa'}]

PilhaSuja(jogo)
- empilhar(prato)               prato.sujo = True; prato.ciclo += 1; guarda o prato e chama
                                jogo.quadro.criar_lavagem(prato).
- retirar() -> Prato | None     Chamado pelo Cozinheiro na tarefa LAVAR. None se estiver vazia.
                                INSEGURO: confere, sleep(config.atraso_critico), retira
                                (o mesmo prato pode ser lavado duas vezes).
- snapshot() -> int             quantidade de pratos sujos no balcão
"""
from __future__ import annotations

import threading
import time

from core.modelos import Modo, Prato


class BalcaoSaida:
    def __init__(self, jogo):
        self.jogo = jogo
        self.lock = threading.Lock()
        self.pratos: list[Prato] = []

    def colocar(self, prato: Prato) -> None:
        with self.lock:
            self.pratos.append(prato)       # fim da lista = mais novo

    def pegar(self, vagas: int) -> list:
        with self.lock:
            vagas = max(0, vagas)
            pegos = self.pratos[:vagas]     # começo da lista = mais antigos
            del self.pratos[:vagas]
            return pegos

    def remover(self, pedido_id: int) -> Prato | None:
        with self.lock:
            for i, prato in enumerate(self.pratos):
                if prato.pedido_id == pedido_id:
                    return self.pratos.pop(i)
            return None

    def snapshot(self) -> list:
        with self.lock:
            return [{'prato_id': p.id, 'pedido_id': p.pedido_id, 'mesa': p.mesa}
                    for p in self.pratos]


class PilhaSuja:
    def __init__(self, jogo):
        self.jogo = jogo
        self.lock = threading.Lock()
        self.pratos: list[Prato] = []

    def empilhar(self, prato: Prato) -> None:
        with self.lock:
            prato.sujo = True
            prato.ciclo += 1
            self.pratos.append(prato)
        # Fora do lock, pelo mesmo motivo do Salao: o quadro tem lock próprio.
        self.jogo.quadro.criar_lavagem(prato)

    def retirar(self) -> Prato | None:
        if self.jogo.config.modo == Modo.SEGURO:
            with self.lock:
                return self.pratos.pop() if self.pratos else None

        # INSEGURO: confere e retira em dois momentos separados, sem lock.
        # O sleep abre a "janela" em que outro cozinheiro pode pegar o MESMO prato.
        if not self.pratos:
            return None
        prato = self.pratos[-1]
        time.sleep(self.jogo.config.atraso_critico)
        try:
            self.pratos.remove(prato)
        except ValueError:
            pass        # outra thread já tirou: este prato vai ser lavado duas vezes
        return prato

    def snapshot(self) -> int:
        with self.lock:
            return len(self.pratos)
