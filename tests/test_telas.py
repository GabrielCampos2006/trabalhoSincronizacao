"""Máquina de telas: fim da partida, reinício limpo e demonstração. Precisa do pygame instalado."""
import threading

import pytest

pygame = pytest.importorskip('pygame')

from core.modelos import Config, Modo, Tela, config_demo
from ui.telas import GerenciadorTelas


def test_fim_por_erros_vai_para_falha_e_encerra_as_threads():
    antes = threading.active_count()
    g = GerenciadorTelas()
    g.iniciar_partida(Config(limite_erros=0))         # 0 erros já bastam para terminar
    g.sincronizar_fim_de_jogo(g.jogo.snapshot())
    assert g.tela_atual == Tela.FALHA
    assert threading.active_count() == antes          # nada rodando por trás da tela de falha
    g.encerrar_jogo_atual()


def test_fim_por_tempo_vai_para_resultado_e_encerra_as_threads():
    antes = threading.active_count()
    g = GerenciadorTelas()
    g.iniciar_partida(Config(duracao_partida=0))
    g.sincronizar_fim_de_jogo(g.jogo.snapshot())
    assert g.tela_atual == Tela.RESULTADO
    assert threading.active_count() == antes
    g.encerrar_jogo_atual()


def test_cinco_partidas_seguidas_nao_deixam_thread_sobrando():
    antes = threading.active_count()
    g = GerenciadorTelas()
    g.iniciar_partida(Config())
    for _ in range(4):
        g.reiniciar_partida()
    g.voltar_ao_menu()
    assert g.tela_atual == Tela.MENU
    assert threading.active_count() == antes


def test_demonstracao_ignora_f_e_do_teclado():
    g = GerenciadorTelas()
    g.iniciar_partida(config_demo(Modo.INSEGURO))
    for tecla in (pygame.K_f, pygame.K_e):
        g.tratar_evento(pygame.event.Event(pygame.KEYDOWN, key=tecla), None)
        assert g.jogo.comandos.empty()
        assert 'automatico' in g.status_msg
    g.encerrar_jogo_atual()
