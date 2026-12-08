"""Ponto de entrada do Restaurante Express Concorrente."""
from __future__ import annotations

import time

import pygame

from config import FPS, JANELA
from core.modelos import Tela
from core.snapshot import snapshot_exemplo
from ui import view
from ui.controller import atualizar_movimento, criar_garcom_rect
from ui.telas import GerenciadorTelas, OPCOES_MENU

# O HUD em texto é atualizado 4 vezes por segundo, a partir de um snapshot do núcleo.
# O desenho e o movimento do garçom continuam a 40 quadros por segundo.
PERIODO_SNAPSHOT = 0.25


def main() -> None:
    pygame.init()
    tela = pygame.display.set_mode(JANELA)
    pygame.display.set_caption('Restaurante Express Concorrente')
    relogio = pygame.time.Clock()

    gerenciador = GerenciadorTelas()
    garcom_rect = criar_garcom_rect()
    snap = snapshot_exemplo('SEGURO')       # usado fora da partida (menu, controles)
    proximo_snap = 0.0
    tela_anterior = None

    try:
        while not gerenciador.sair_app:
            dt = relogio.tick(FPS) / 1000.0

            for evento in pygame.event.get():
                gerenciador.tratar_evento(evento, garcom_rect)
                if gerenciador.sair_app:
                    break

            if gerenciador.sair_app:
                break

            # Snapshot periódico. Ao trocar de tela, tira outro na hora: na falha e no
            # resultado o jogo já foi encerrado, então esse é o placar final.
            agora = time.monotonic()
            mudou_de_tela = gerenciador.tela_atual != tela_anterior
            tela_anterior = gerenciador.tela_atual
            if gerenciador.jogo is None:
                snap = snapshot_exemplo('SEGURO')
            elif mudou_de_tela or agora >= proximo_snap:
                snap = gerenciador.jogo.snapshot()
                proximo_snap = agora + PERIODO_SNAPSHOT
                gerenciador.sincronizar_fim_de_jogo(snap)

            if gerenciador.tela_atual == Tela.JOGANDO:
                atualizar_movimento(garcom_rect, pygame.key.get_pressed(), dt)

            tela.fill((25, 28, 36))

            if gerenciador.tela_atual == Tela.MENU:
                view.desenhar_menu(tela, OPCOES_MENU, gerenciador.indice_menu)
            elif gerenciador.tela_atual == Tela.CONTROLES:
                view.desenhar_controles(tela)
            elif gerenciador.tela_atual == Tela.JOGANDO:
                view.desenhar_salao(tela, snap, garcom_rect, dt)
                view.desenhar_hud(tela, snap, gerenciador.status_msg)
            elif gerenciador.tela_atual == Tela.PAUSADO:
                view.desenhar_salao(tela, snap, garcom_rect, dt)
                view.desenhar_hud(tela, snap, gerenciador.status_msg)
                view.desenhar_pausa(tela, snap, gerenciador.indice_pausa)
            elif gerenciador.tela_atual == Tela.FALHA:
                view.desenhar_salao(tela, snap, garcom_rect, dt)
                view.desenhar_falha(tela, snap)
            elif gerenciador.tela_atual == Tela.RESULTADO:
                view.desenhar_salao(tela, snap, garcom_rect, dt)
                view.desenhar_resultado(tela, snap)

            pygame.display.flip()
    finally:
        gerenciador.encerrar_jogo_atual()
        pygame.quit()


if __name__ == '__main__':
    main()
