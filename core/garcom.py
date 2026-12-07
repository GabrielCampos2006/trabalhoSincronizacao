"""Ações do garçom, a thread que as aplica e o garçom automático da demo. Dono: Denis.

CONTRATO
- calcular_pontos(pedido, agora) -> (delta_pontos, tipo)     (função pura)
    No prazo: round(pontos * (1 + 0.5 * tempo_que_sobrou / prazo)), tipo 'servido'.
    Atrasado (agora > criado_em + prazo): pontos // 2, tipo 'atrasado'.
- aplicar(jogo, comando) -> str      Aplica UMA ação do garçom e devolve uma mensagem curta para o HUD.
    PEGAR 'balcao_saida': balcao.pegar(vagas livres da bandeja) -> jogo.bandeja
    PEGAR 'mesa:N' (mesa SUJA): se há vaga, salao.transicionar(N, SUJA, LIVRE), prato sujo -> bandeja
    ENTREGAR 'mesa:N': prato PRONTO da bandeja com prato.mesa == N e mesa ESPERANDO:
        quadro.transicionar(pedido, PRONTO, SERVIDO); se ganhou: calcular_pontos -> placar.registrar,
        salao.transicionar(N, ESPERANDO, COMENDO) e grava termina_em = agora + sorteio em
        config.tempo_comer * escala_tempo
    ENTREGAR 'balcao_sujos': todos os pratos sujos da bandeja -> sujos.empilhar
    Outros tipos de comando (PAUSAR, REINICIAR, SAIR_MENU) são da interface: ignorar aqui.
    A bandeja (jogo.bandeja) só é alterada por esta função, chamada por UMA thread por vez.
- ProcessadorComandos(jogo)  thread: lê jogo.comandos (queue.Queue) com timeout e chama aplicar.
- GarcomAuto(jogo)           thread só da demo (config.garcom_auto): faz o papel do garçom em
                             laço, montando Comandos e chamando aplicar.
"""
from __future__ import annotations

import queue
import threading

from core.modelos import Comando, EstadoMesa, Pedido, StatusPedido, TipoComando


def calcular_pontos(pedido: Pedido, agora: float) -> tuple[int, str]:
    limite = pedido.criado_em + pedido.prazo
    if agora > limite:
        # passou do prazo: metade dos pontos e conta como erro no Placar
        return pedido.pontos // 2, 'atrasado'
    # no prazo: bônus de até 50%, proporcional ao tempo que ainda sobrava
    sobrou = limite - agora
    return round(pedido.pontos * (1 + 0.5 * sobrou / pedido.prazo)), 'servido'


def aplicar(jogo, comando: Comando) -> str:
    alvo = comando.alvo or ''
    if comando.tipo == TipoComando.PEGAR:
        if alvo == 'balcao_saida':
            return _pegar_do_balcao(jogo)
        if alvo.startswith('mesa:'):
            return _recolher_mesa(jogo, int(alvo.split(':')[1]))
    elif comando.tipo == TipoComando.ENTREGAR:
        if alvo == 'balcao_sujos':
            return _largar_sujos(jogo)
        if alvo.startswith('mesa:'):
            return _servir_mesa(jogo, int(alvo.split(':')[1]))
    return ''       # PAUSAR, REINICIAR, SAIR_MENU ou alvo errado: não é com o garçom


def _vagas(jogo) -> int:
    return jogo.config.bandeja_max - len(jogo.bandeja)


def _pegar_do_balcao(jogo) -> str:
    if _vagas(jogo) <= 0:
        return 'Bandeja cheia'
    pratos = jogo.balcao.pegar(_vagas(jogo))
    if not pratos:
        return 'Nenhum prato pronto'
    jogo.bandeja.extend(pratos)
    return f'Pegou {len(pratos)} prato(s)'


def _recolher_mesa(jogo, numero: int) -> str:
    mesa = jogo.salao.mesa(numero)
    if mesa.estado != EstadoMesa.SUJA:
        return f'Mesa {numero} não está suja'
    if _vagas(jogo) <= 0:
        return 'Bandeja cheia'
    prato = mesa.prato                      # guardar antes: ao liberar, a mesa limpa o prato
    if not jogo.salao.transicionar(numero, EstadoMesa.SUJA, EstadoMesa.LIVRE):
        return f'Mesa {numero} não está suja'
    if prato is not None:
        prato.sujo = True
        jogo.bandeja.append(prato)
    return f'Recolheu a mesa {numero}'


def _servir_mesa(jogo, numero: int) -> str:
    prato = next((p for p in jogo.bandeja if not p.sujo and p.mesa == numero), None)
    if prato is None:
        return f'Nenhum prato da mesa {numero} na bandeja'
    mesa = jogo.salao.mesa(numero)
    pedido = jogo.quadro.pedido(prato.pedido_id)
    if mesa.estado != EstadoMesa.ESPERANDO or pedido is None:
        return f'Mesa {numero} não está esperando'
    # Disputa com o Supervisor: se ele cancelou primeiro, esta transição falha.
    if not jogo.quadro.transicionar(pedido, StatusPedido.PRONTO, StatusPedido.SERVIDO):
        return 'O cliente já foi embora'
    agora = jogo.agora()
    delta, tipo = calcular_pontos(pedido, agora)
    jogo.placar.registrar(delta, tipo, threading.current_thread().name)
    jogo.bandeja.remove(prato)
    cfg = jogo.config
    mesa.prato = prato
    mesa.termina_em = agora + jogo.rng.uniform(*cfg.tempo_comer) * cfg.escala_tempo
    jogo.salao.transicionar(numero, EstadoMesa.ESPERANDO, EstadoMesa.COMENDO)
    return f'Mesa {numero}: {delta:+d} pontos'


def _largar_sujos(jogo) -> str:
    # Sujos e também pratos prontos de pedidos cancelados (ficaram sem dono).
    descarte = []
    for prato in jogo.bandeja:
        pedido = jogo.quadro.pedido(prato.pedido_id) if prato.pedido_id else None
        if prato.sujo or (pedido is not None and pedido.status == StatusPedido.CANCELADO):
            descarte.append(prato)
    if not descarte:
        return 'Nenhum prato sujo na bandeja'
    for prato in descarte:
        jogo.bandeja.remove(prato)
        jogo.sujos.empilhar(prato)
    return f'Deixou {len(descarte)} prato(s) para lavar'


class ProcessadorComandos(threading.Thread):
    def __init__(self, jogo):
        super().__init__(name='processador-comandos', daemon=True)
        self.jogo = jogo
        self.ultima_mensagem = ''       # texto curto do último comando (para o HUD)

    def run(self) -> None:
        while not self.jogo.parar.is_set():
            try:
                # timeout para conseguir conferir o parar de vez em quando
                comando = self.jogo.comandos.get(timeout=0.1)
            except queue.Empty:
                continue
            mensagem = aplicar(self.jogo, comando)
            if mensagem:
                self.ultima_mensagem = mensagem


class GarcomAuto(threading.Thread):
    def __init__(self, jogo):
        super().__init__(name='garcom-auto', daemon=True)
        self.jogo = jogo

    def run(self) -> None:
        jogo = self.jogo
        pausa = 0.2 * jogo.config.escala_tempo
        while not jogo.parar.is_set():
            if jogo.pausado.is_set():
                jogo.parar.wait(0.1)
                continue
            # 1) serve o que estiver na bandeja
            for prato in list(jogo.bandeja):
                if not prato.sujo and prato.mesa is not None:
                    aplicar(jogo, Comando(TipoComando.ENTREGAR, f'mesa:{prato.mesa}'))
            # 2) larga sujos e pratos sem dono
            aplicar(jogo, Comando(TipoComando.ENTREGAR, 'balcao_sujos'))
            # 3) recolhe as mesas sujas e pega pratos novos no balcão
            for mesa in jogo.salao.mesas:
                if mesa.estado == EstadoMesa.SUJA:
                    aplicar(jogo, Comando(TipoComando.PEGAR, f'mesa:{mesa.numero}'))
            aplicar(jogo, Comando(TipoComando.PEGAR, 'balcao_saida'))
            jogo.parar.wait(pausa)
