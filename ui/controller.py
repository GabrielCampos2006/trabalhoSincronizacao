"""Teclas -> Comando e movimento do garçom. Dono: Gabriel (marco M5)."""

from __future__ import annotations

import pygame

import config
from core.modelos import Comando, TipoComando

VELOCIDADE_GARCOM = 240.0  # pixels por segundo


def criar_garcom_rect() -> pygame.Rect:
    """Retângulo inicial do garçom dentro da área permitida."""
    area = pygame.Rect(*config.AREA_GARCOM)
    largura, altura = 128, 128
    x = area.centerx - largura // 2
    y = area.centery - altura // 2
    rect = pygame.Rect(x, y, largura, altura)
    return _limitar_na_area(rect, area)


def _limitar_na_area(rect: pygame.Rect, area: pygame.Rect) -> pygame.Rect:
    if rect.left < area.left:
        rect.left = area.left
    if rect.right > area.right:
        rect.right = area.right
    if rect.top < area.top:
        rect.top = area.top
    if rect.bottom > area.bottom:
        rect.bottom = area.bottom
    return rect


def atualizar_movimento(garcom_rect: pygame.Rect, teclas, dt: float) -> None:
    """Move o garçom com setas ou WASD dentro de config.AREA_GARCOM."""
    dx = 0.0
    dy = 0.0
    if teclas[pygame.K_LEFT] or teclas[pygame.K_a]:
        dx -= 1.0
    if teclas[pygame.K_RIGHT] or teclas[pygame.K_d]:
        dx += 1.0
    if teclas[pygame.K_UP] or teclas[pygame.K_w]:
        dy -= 1.0
    if teclas[pygame.K_DOWN] or teclas[pygame.K_s]:
        dy += 1.0

    if dx != 0.0 and dy != 0.0:
        inv_raiz = 0.70710678
        dx *= inv_raiz
        dy *= inv_raiz

    if dx == 0.0 and dy == 0.0:
        return

    garcom_rect.x += round(dx * VELOCIDADE_GARCOM * dt)
    garcom_rect.y += round(dy * VELOCIDADE_GARCOM * dt)
    _limitar_na_area(garcom_rect, pygame.Rect(*config.AREA_GARCOM))


def detectar_alvo_proximo(garcom_rect: pygame.Rect) -> str | None:
    """Retorna 'balcao_saida', 'balcao_sujos' ou 'mesa:N' se estiver dentro da margem."""
    zona_alcance = garcom_rect.inflate(config.MARGEM_INTERACAO * 2, config.MARGEM_INTERACAO * 2)
    candidatos_ordem = ('balcao_saida', 'balcao_sujos') + tuple(
        f'mesa:{i}' for i in range(1, 6)
    )

    melhor_alvo: str | None = None
    melhor_dist: float | None = None

    for nome in candidatos_ordem:
        coords = config.ESTACOES.get(nome)
        if not coords:
            continue
        est_rect = pygame.Rect(*coords)
        if zona_alcance.colliderect(est_rect):
            gx, gy = garcom_rect.center
            ex, ey = est_rect.center
            dist = (gx - ex) ** 2 + (gy - ey) ** 2
            if melhor_dist is None or dist < melhor_dist:
                melhor_dist = dist
                melhor_alvo = nome

    return melhor_alvo


def disparar_acao_garcom(jogo, garcom_rect: pygame.Rect, tipo: TipoComando) -> str:
    """Envia PEGAR ou ENTREGAR para a estação/mesa próxima."""
    alvo = detectar_alvo_proximo(garcom_rect)
    if alvo is None:
        return 'Chegue perto do balcão ou de uma mesa'
    jogo.enviar_comando(Comando(tipo, alvo))
    return f'{tipo.name.capitalize()} -> {alvo}'