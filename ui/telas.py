"""Máquina de telas (menu, controles, jogando, pausado, falha, resultado). Dono: Gabriel (M5)."""
from __future__ import annotations

from dataclasses import dataclass
import pygame

from core.jogo import Jogo
from core.modelos import Config, Modo, Tela, TipoComando, config_demo
from ui.controller import disparar_acao_garcom

TRANSICOES = {
    Tela.MENU: {Tela.JOGANDO, Tela.CONTROLES},
    Tela.CONTROLES: {Tela.MENU},
    Tela.JOGANDO: {Tela.PAUSADO, Tela.FALHA, Tela.RESULTADO, Tela.MENU},
    Tela.PAUSADO: {Tela.JOGANDO, Tela.MENU},
    Tela.FALHA: {Tela.JOGANDO, Tela.MENU},        # JOGANDO = reinício (novo Jogo)
    Tela.RESULTADO: {Tela.JOGANDO, Tela.MENU},
}

OPCOES_MENU = (
    'Jogar (seguro)',
    'Jogar (inseguro)',
    'Demonstracao acelerada (inseguro, garcom auto)',
    'Controles',
    'Sair',
)

OPCOES_PAUSA = (
    'Continuar',
    'Reiniciar',
    'Menu',
)


def pode_ir(de: Tela, para: Tela) -> bool:
    return para in TRANSICOES[de]


@dataclass
class GerenciadorTelas:
    tela_atual: Tela = Tela.MENU
    indice_menu: int = 0
    indice_pausa: int = 0
    jogo: Jogo | None = None
    ultimo_config: Config | None = None
    status_msg: str = ''
    sair_app: bool = False

    def ir_para(self, nova_tela: Tela) -> bool:
        if pode_ir(self.tela_atual, nova_tela):
            self.tela_atual = nova_tela
            return True
        return False

    def iniciar_partida(self, cfg: Config) -> None:
        self.encerrar_jogo_atual()
        self.ultimo_config = cfg
        novo_jogo = Jogo(cfg)
        novo_jogo.iniciar()
        self.jogo = novo_jogo
        self.status_msg = ''
        self.tela_atual = Tela.JOGANDO

    def reiniciar_partida(self) -> None:
        cfg = self.ultimo_config or Config(modo=Modo.SEGURO)
        self.iniciar_partida(cfg)

    def voltar_ao_menu(self) -> None:
        self.encerrar_jogo_atual()
        self.status_msg = ''
        self.tela_atual = Tela.MENU

    def encerrar_jogo_atual(self) -> None:
        if self.jogo is not None:
            self.jogo.encerrar()
            self.jogo = None

    def sincronizar_fim_de_jogo(self, snap: dict | None) -> None:
        if self.tela_atual == Tela.JOGANDO and snap and snap.get('fim'):
            # Para as threads: a tela final mostra o placar congelado, sem o jogo
            # continuar rodando por trás (pontos e erros ainda mudariam).
            if self.jogo is not None:
                self.jogo.encerrar()
            if snap['fim'] == 'ERROS':
                self.ir_para(Tela.FALHA)
            else:
                self.ir_para(Tela.RESULTADO)

    def _ativar_opcao_menu(self) -> None:
        opcao = OPCOES_MENU[self.indice_menu]
        if opcao == 'Jogar (seguro)':
            self.iniciar_partida(Config(modo=Modo.SEGURO))
        elif opcao == 'Jogar (inseguro)':
            self.iniciar_partida(Config(modo=Modo.INSEGURO))
        elif opcao.startswith('Demonstracao'):
            self.iniciar_partida(config_demo(Modo.INSEGURO))
        elif opcao == 'Controles':
            self.ir_para(Tela.CONTROLES)
        elif opcao == 'Sair':
            self.encerrar_jogo_atual()
            self.sair_app = True

    def _ativar_opcao_pausa(self) -> None:
        opcao = OPCOES_PAUSA[self.indice_pausa]
        if opcao == 'Continuar':
            if self.jogo is not None:
                self.jogo.continuar()
            self.ir_para(Tela.JOGANDO)
        elif opcao == 'Reiniciar':
            self.reiniciar_partida()
        elif opcao == 'Menu':
            self.voltar_ao_menu()

    def tratar_evento(self, evento: pygame.event.Event, garcom_rect: pygame.Rect) -> None:
        if evento.type == pygame.QUIT:
            self.encerrar_jogo_atual()
            self.sair_app = True
            return

        if evento.type != pygame.KEYDOWN:
            return

        key = evento.key

        if self.tela_atual == Tela.MENU:
            if key in (pygame.K_UP, pygame.K_w):
                self.indice_menu = (self.indice_menu - 1) % len(OPCOES_MENU)
            elif key in (pygame.K_DOWN, pygame.K_s):
                self.indice_menu = (self.indice_menu + 1) % len(OPCOES_MENU)
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._ativar_opcao_menu()
            elif key == pygame.K_q:
                self.encerrar_jogo_atual()
                self.sair_app = True

        elif self.tela_atual == Tela.CONTROLES:
            if key in (pygame.K_ESCAPE, pygame.K_BACKSPACE, pygame.K_RETURN):
                self.ir_para(Tela.MENU)
            elif key == pygame.K_q:
                self.encerrar_jogo_atual()
                self.sair_app = True

        elif self.tela_atual == Tela.JOGANDO:
            if key == pygame.K_p:
                if self.jogo is not None:
                    self.jogo.pausar()
                self.indice_pausa = 0
                self.ir_para(Tela.PAUSADO)
            elif key == pygame.K_ESCAPE:
                self.voltar_ao_menu()
            elif key == pygame.K_q:
                self.encerrar_jogo_atual()
                self.sair_app = True
            elif key in (pygame.K_f, pygame.K_e) and self.jogo is not None:
                if self.jogo.config.garcom_auto:
                    # Na demonstração o GarcomAuto é o único a mexer na bandeja
                    # (confinamento de thread): comandos do teclado ficam de fora.
                    self.status_msg = 'Demonstracao: garcom automatico ativo'
                else:
                    tipo = TipoComando.PEGAR if key == pygame.K_f else TipoComando.ENTREGAR
                    self.status_msg = disparar_acao_garcom(self.jogo, garcom_rect, tipo)

        elif self.tela_atual == Tela.PAUSADO:
            if key in (pygame.K_UP, pygame.K_w):
                self.indice_pausa = (self.indice_pausa - 1) % len(OPCOES_PAUSA)
            elif key in (pygame.K_DOWN, pygame.K_s):
                self.indice_pausa = (self.indice_pausa + 1) % len(OPCOES_PAUSA)
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._ativar_opcao_pausa()
            elif key == pygame.K_p:
                if self.jogo is not None:
                    self.jogo.continuar()
                self.ir_para(Tela.JOGANDO)
            elif key == pygame.K_r:
                self.reiniciar_partida()
            elif key == pygame.K_ESCAPE:
                self.voltar_ao_menu()

        elif self.tela_atual in (Tela.FALHA, Tela.RESULTADO):
            if key == pygame.K_r:
                self.reiniciar_partida()
            elif key == pygame.K_ESCAPE:
                self.voltar_ao_menu()
            elif key == pygame.K_q:
                self.encerrar_jogo_atual()
                self.sair_app = True