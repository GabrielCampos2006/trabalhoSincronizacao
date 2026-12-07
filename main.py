"""Ponto de entrada do Restaurante Express Concorrente."""
from __future__ import annotations

import pygame

from config import FPS, JANELA
from core.modelos import Tela
from core.snapshot import snapshot_exemplo
from ui import view
from ui.controller import atualizar_movimento, criar_garcom_rect
from ui.telas import GerenciadorTelas, OPCOES_MENU


def main() -> None:
    pygame.init()
    tela = pygame.display.set_mode(JANELA)
    pygame.display.set_caption('Restaurante Express Concorrente')
    relogio = pygame.time.Clock()

    gerenciador = GerenciadorTelas()
    garcom_rect = criar_garcom_rect()

    try:
        while not gerenciador.sair_app:
            dt = relogio.tick(FPS) / 1000.0

            for evento in pygame.event.get():
                gerenciador.tratar_evento(evento, garcom_rect)
                if gerenciador.sair_app:
                    break

            if gerenciador.sair_app:
                break

            snap = (
                gerenciador.jogo.snapshot()
                if gerenciador.jogo is not None
                else snapshot_exemplo('SEGURO')
            )
            gerenciador.sincronizar_fim_de_jogo(snap)

            if gerenciador.jogo is not None:
                snap = gerenciador.jogo.snapshot()

            if gerenciador.tela_atual == Tela.JOGANDO and not snap.get('pausado'):
                teclas = pygame.key.get_pressed()
                atualizar_movimento(garcom_rect, teclas, dt)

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