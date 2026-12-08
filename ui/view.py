"""Desenho da interface. Dono: Renan / integração M5."""
from __future__ import annotations

from pathlib import Path
import pygame

import config
from assets.manifesto import ASSETS
from ui.telas import OPCOES_MENU, OPCOES_PAUSA

COR_TEXTO = (240, 240, 245)
COR_MUTED = (175, 180, 195)
COR_ALERTA = (255, 110, 110)
COR_DESTAQUE = (255, 215, 90)
COR_OK = (120, 225, 145)
COR_PAINEL = (20, 24, 34, 215)

_FONTES: dict[int, pygame.font.Font] = {}
_SPRITES: dict[str, pygame.Surface] = {}

_FRAMES_GARCOM: dict[str, list[pygame.Surface]] = {}
_ULTIMA_POS_GARCOM: tuple[int, int] | None = None
_DIRECAO_GARCOM: int = 0
_POSICOES_COZINHEIROS: dict[int, list[float]] = {}
_VELOCIDADE_COZINHEIRO = 190.0  # pixels por segundo
_FRAMES_PERSONAGEM: dict[tuple[str, int, int], list[pygame.Surface]] = {}
_DIRECOES_COZINHEIROS: dict[int, int] = {}

_ESTACAO_POR_ESTADO = {
    'CORTANDO': 'bancadas',
    'TOSTANDO': 'fogoes',
    'GRELHANDO': 'fogoes',
    'FRITANDO': 'fogoes',
    'MONTANDO': 'balcao_saida',
    'LAVANDO': 'pia',
    'REPONDO': 'despensa',
}

_SPRITES_3SLICE: dict[tuple[str, int, int], pygame.Surface] = {}


def _fonte(tamanho: int = 20) -> pygame.font.Font:
    if tamanho not in _FONTES:
        _FONTES[tamanho] = pygame.font.Font(None, tamanho)
    return _FONTES[tamanho]


def _carregar_sprite(chave: str) -> pygame.Surface:
    if chave in _SPRITES:
        return _SPRITES[chave]

    caminho = Path(config.DIR_ASSETS) / chave
    largura, altura, cor = ASSETS.get(chave, (32, 32, (120, 120, 120)))

    if caminho.exists():
        try:
            surf = pygame.image.load(str(caminho)).convert_alpha()
            if surf.get_size() != (largura, altura):
                surf = pygame.transform.scale(surf, (largura, altura))
            _SPRITES[chave] = surf
            return surf
        except pygame.error:
            pass

    surf = pygame.Surface((largura, altura), pygame.SRCALPHA)
    surf.fill((*cor, 235))
    pygame.draw.rect(surf, (20, 20, 25), surf.get_rect(), 2)
    _SPRITES[chave] = surf
    return surf

def _carregar_frames_4dir(chave: str, largura_alvo: int, altura_alvo: int) -> list[pygame.Surface]:
    cache_key = (chave, largura_alvo, altura_alvo)
    if cache_key in _FRAMES_PERSONAGEM:
        return _FRAMES_PERSONAGEM[cache_key]

    caminho = Path(config.DIR_ASSETS) / chave
    if not caminho.exists():
        base = _carregar_sprite(chave)
        _FRAMES_PERSONAGEM[cache_key] = [base] * 4
        return _FRAMES_PERSONAGEM[cache_key]

    sheet = pygame.image.load(str(caminho)).convert_alpha()
    w_total, h_total = sheet.get_size()
    largura_quadro = w_total // 4

    frames = []
    for i in range(4):
        rect_corte = pygame.Rect(i * largura_quadro, 0, largura_quadro, h_total)
        recorte = sheet.subsurface(rect_corte)
        if (largura_quadro, h_total) != (largura_alvo, altura_alvo):
            recorte = pygame.transform.scale(recorte, (largura_alvo, altura_alvo))
        frames.append(recorte)

    _FRAMES_PERSONAGEM[cache_key] = frames
    return frames

def _desenhar_caixa(tela: pygame.Surface, rect: pygame.Rect, cor_borda=(80, 95, 125)) -> None:
    painel = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
    painel.fill(COR_PAINEL)
    tela.blit(painel, rect.topleft)
    pygame.draw.rect(tela, cor_borda, rect, 2)


def _alvo_cozinheiro(idx: int, estado: str) -> tuple[float, float]:
    estacao = _ESTACAO_POR_ESTADO.get(estado)
    if estacao and estacao in config.ESTACOES:
        x, y, w, h = config.ESTACOES[estacao]
        desloc_x = (idx - 1) * 34
        alvo_x = x + w / 2 - 24 + desloc_x
        alvo_y = y + h - 20
        return float(alvo_x), float(alvo_y)

    # OCIOSO: fica na faixa de cozinha abaixo das estações superiores
    return float(110 + idx * 150), 175.0


def _atualizar_posicao_cozinheiro(idx: int, estado: str, dt: float) -> tuple[int, int]:
    alvo_x, alvo_y = _alvo_cozinheiro(idx, estado)
    if idx not in _POSICOES_COZINHEIROS:
        _POSICOES_COZINHEIROS[idx] = [alvo_x, alvo_y]
        _DIRECOES_COZINHEIROS[idx] = 0
        return round(alvo_x), round(alvo_y)

    atual_x, atual_y = _POSICOES_COZINHEIROS[idx]
    dx = alvo_x - atual_x
    dy = alvo_y - atual_y
    dist = (dx * dx + dy * dy) ** 0.5
    passo = _VELOCIDADE_COZINHEIRO * max(dt, 1 / 120)

    if dist <= passo or dist == 0:
        _POSICOES_COZINHEIROS[idx] = [alvo_x, alvo_y]
        # Quando chega na estação trabalhando, vira de costas (2) para a bancada; se ocioso, olha para frente (0)
        _DIRECOES_COZINHEIROS[idx] = 0 if estado == 'OCIOSO' else 2
    else:
        if abs(dx) >= abs(dy):
            _DIRECOES_COZINHEIROS[idx] = 1 if dx > 0 else 3  # 1 = direita, 3 = esquerda
        else:
            _DIRECOES_COZINHEIROS[idx] = 0 if dy > 0 else 2  # 0 = baixo, 2 = cima

        _POSICOES_COZINHEIROS[idx][0] = atual_x + (dx / dist) * passo
        _POSICOES_COZINHEIROS[idx][1] = atual_y + (dy / dist) * passo

    return round(_POSICOES_COZINHEIROS[idx][0]), round(_POSICOES_COZINHEIROS[idx][1])


def desenhar_hud(tela: pygame.Surface, snap: dict, status_msg: str = '') -> None:
    """Painel textual/HUD atualizado a partir do snapshot."""
    topo = pygame.Rect(10, 8, 940, 44)
    _desenhar_caixa(tela, topo, COR_DESTAQUE if snap.get('modo') == 'INSEGURO' else (80, 140, 200))

    f_hud = _fonte(22)
    f_peq = _fonte(18)

    linha1 = (
        f"Tempo: {snap['tempo_restante']:5.1f}s  |  "
        f"Pontos: {snap['pontos']}  |  "
        f"Erros: {snap['erros']}/{snap['limite_erros']}  |  "
        f"Modo: {snap['modo']}  |  "
        f"Pratos limpos: {snap['pratos_limpos']}/{snap['recursos']['pratos']['capacidade']}  |  "
        f"Bandeja: {len(snap['bandeja'])}"
    )
    tela.blit(f_hud.render(linha1, True, COR_TEXTO), (20, 14))

    linha2 = (
        f"Servidos: {snap['servidos']}  Atrasados: {snap['atrasados']}  Cancelados: {snap['cancelados']}  "
        f"Tarefas prontas: {snap['tarefas_prontas']}"
        + (f"  |  {status_msg}" if status_msg else '')
    )
    tela.blit(f_peq.render(linha2, True, COR_DESTAQUE if status_msg else COR_MUTED), (20, 34))

    # Painel lateral direito: cozinheiros, recursos, estoque e auditoria
    painel_dir = pygame.Rect(670, 155, 280, 260)
    _desenhar_caixa(tela, painel_dir)
    y = painel_dir.y + 8
    x = painel_dir.x + 10

    tela.blit(f_peq.render('COZINHEIROS', True, COR_DESTAQUE), (x, y))
    y += 18
    for c in snap['cozinheiros']:
        ocioso = c['estado'] == 'OCIOSO'
        cor = COR_ALERTA if ocioso else COR_TEXTO
        desc = c['tarefa'] or 'ocioso'
        tela.blit(f_peq.render(f"#{c['id']} [{c['estado']}] {desc}", True, cor), (x, y))
        y += 17

    y += 4
    tela.blit(f_peq.render('RECURSOS', True, COR_DESTAQUE), (x, y))
    y += 18
    for nome in ('fogoes', 'bancadas', 'pia', 'mesas'):
        r = snap['recursos'][nome]
        estourou = r['max_em_uso'] > r['capacidade']
        cor = COR_ALERTA if estourou else COR_TEXTO
        tela.blit(
            f_peq.render(f"{nome}: {r['em_uso']}/{r['capacidade']} (max {r['max_em_uso']})", True, cor),
            (x, y),
        )
        y += 16

    y += 4
    tela.blit(f_peq.render('ESTOQUE', True, COR_DESTAQUE), (x, y))
    y += 18
    for ing, qtd in snap['estoque'].items():
        falta = qtd <= 0
        baixo = 0 < qtd < config.LIMITE_REPOSICAO
        cor = COR_ALERTA if falta else (COR_DESTAQUE if baixo else COR_OK)
        tela.blit(f_peq.render(f"{ing:<7}: {qtd:>2}", True, cor), (x, y))
        y += 15

    # Painel inferior: fila de pedidos e auditoria (no modo INSEGURO)
    painel_ped = pygame.Rect(10, 595, 640, 94)
    _desenhar_caixa(tela, painel_ped)
    tela.blit(_fonte(19).render('PEDIDOS ATIVOS', True, COR_DESTAQUE), (20, 600))
    py = 618
    for p in snap['pedidos'][:3]:
        cor = COR_ALERTA if p['atrasado'] else COR_TEXTO
        itens_txt = ', '.join(p['itens'])
        texto = (
            f"#{p['id']} Mesa {p['mesa']} [{p['status']}] "
            f"prazo {p['prazo_restante']:.0f}s / pac {p['paciencia_restante']:.0f}s: {itens_txt}"
        )
        tela.blit(f_peq.render(texto, True, cor), (20, py))
        py += 18

    # Faixa fixa de controles principais na parte inferior da tela do jogo
    barra_controles = pygame.Rect(10, 692, 640, 22)
    _desenhar_caixa(tela, barra_controles, (90, 120, 160))
    txt_controles = (
        'WASD/Setas: mover  |  F: pegar (balcao/sujo)  |  E: entregar (mesa/sujos)  |  '
        'P: pausar  |  ESC: menu'
    )
    tela.blit(f_peq.render(txt_controles, True, COR_DESTAQUE), (18, 696))

    painel_aud = pygame.Rect(660, 595, 290, 115)
    _desenhar_caixa(tela, painel_aud, COR_ALERTA if snap.get('auditoria') else (70, 85, 110))
    tela.blit(_fonte(19).render('AUDITORIA (INSEGURO)', True, COR_DESTAQUE), (670, 602))
    if snap.get('auditoria'):
        aud = snap['auditoria']
        ay = 622
        linhas_aud = [
            f"Est. neg/inc: {aud['estoque_negativos']} / {aud['estoque_inconsistencia']}",
            f"Div. placar: {aud['placar_divergencia']}",
            f"Tarefas dup: {aud['tarefas_duplicadas']} | Lav. dup: {aud['lavagens_duplicadas']}",
            f"Viol. rec: {aud['violacoes_recursos'] or 'nenhuma'}",
        ]
        for l_aud in linhas_aud:
            tela.blit(f_peq.render(l_aud, True, COR_ALERTA), (670, ay))
            ay += 20
    else:
        tela.blit(f_peq.render('Modo SEGURO ativo (sem corrida).', True, COR_OK), (670, 628))


def desenhar_salao(
    tela: pygame.Surface,
    snap: dict,
    garcom_rect: pygame.Rect,
    dt: float = 1 / 40,
) -> None:
    """Desenha cenário, estações, mesas com clientes/pedidos, cozinheiros e garçom."""
    tela.blit(_carregar_sprite('cenario/salao.png'), (0, 0))

    f_peq = _fonte(17)
    f_med = _fonte(19)

    for chave, coords in config.ESTACOES.items():
        rect = pygame.Rect(*coords)
        if chave.startswith('mesa:'):
            sprite_key = 'estacoes/mesa.png'
        else:
            sprite_key = f'estacoes/{chave}.png'
        tela.blit(_carregar_sprite(sprite_key), rect.topleft)
        tela.blit(f_peq.render(chave, True, COR_TEXTO), (rect.x + 4, rect.y + 2))

    # Desenha estado de cada mesa e cliente
    # 1. Desenha primeiro as estações que NÃO são mesas (balcões, fogões, pia, etc.)
    for chave, coords in config.ESTACOES.items():
        if not chave.startswith('mesa:'):
            rect = pygame.Rect(*coords)
            tela.blit(_carregar_sprite(f'estacoes/{chave}.png'), rect.topleft)

    # 2. Desenha cada cliente (atrás), depois a mesa (por cima) e por último os textos/pratos
    largura_cli, altura_cli = 128, 128
    frames_cli = _carregar_frames_4dir('personagens/cliente.png', largura_cli, altura_cli)

    for mesa in snap['mesas']:
        chave_mesa = f"mesa:{mesa['numero']}"
        coords = config.ESTACOES.get(chave_mesa)
        if not coords:
            continue
        m_rect = pygame.Rect(*coords)
        estado = mesa['estado']

        # Camada de trás: Cliente (se estiver esperando ou comendo)
        if estado in ('ESPERANDO', 'COMENDO'):
            cli = frames_cli[0]
            # Ajuste o "+ 24" para descer mais o cliente atrás da mesa
            pos_y_cli = m_rect.y - cli.get_height() + 12
            tela.blit(cli, (m_rect.centerx - cli.get_width() // 2, pos_y_cli))

        # Camada da frente: Sprite da mesa (cobre a parte de baixo do cliente)
        tela.blit(_carregar_sprite('estacoes/mesa.png'), m_rect.topleft)

        # Camada de topo: Textos de status e prato sujo sobre a mesa
        cor_est = COR_OK if estado == 'LIVRE' else (COR_ALERTA if estado == 'SUJA' else COR_DESTAQUE)
        tela.blit(f_med.render(estado, True, cor_est), (m_rect.x + 6, m_rect.y + 22))

        if mesa['pedido_id'] is not None:
            tela.blit(f_peq.render(f"Ped #{mesa['pedido_id']}", True, COR_TEXTO), (m_rect.x + 6, m_rect.y + 42))

        if estado == 'COMENDO' and mesa.get('refeicao_restante') is not None:
            tela.blit(
                f_peq.render(f"Come: {mesa['refeicao_restante']:.1f}s", True, COR_OK),
                (m_rect.x + 6, m_rect.y + 62),
            )
        elif estado == 'SUJA':
            prato_sujo = _carregar_sprite('icones/prato_sujo.png')
            tela.blit(prato_sujo, (m_rect.right - 36, m_rect.bottom - 36))

    # Balcão de saída: quantidade de pratos prontos
    prontos = snap['balcao']['prontos']
    if prontos:
        b_rect = pygame.Rect(*config.ESTACOES['balcao_saida'])
        tela.blit(
            f_med.render(f"Prontos ({len(prontos)}): mesas {[p['mesa'] for p in prontos]}", True, COR_OK),
            (b_rect.x + 8, b_rect.y + 24),
        )

    # Balcão de sujos
    sujos_qtd = snap['balcao']['sujos']
    if sujos_qtd:
        s_rect = pygame.Rect(*config.ESTACOES['balcao_sujos'])
        tela.blit(f_med.render(f"Sujos no balcao: {sujos_qtd}", True, COR_ALERTA), (s_rect.x + 8, s_rect.y + 24))

    # Cozinheiros caminhando até a estação da tarefa atual
    largura_coz, altura_coz = 128, 128  # Ajuste aqui caso queira o cozinheiro maior ou menor
    for idx, coz in enumerate(snap['cozinheiros']):
        coz_key = f"personagens/cozinheiro_{(idx % 3) + 1}.png"
        frames_coz = _carregar_frames_4dir(coz_key, largura_coz, altura_coz)
        cx, cy = _atualizar_posicao_cozinheiro(coz['id'], coz['estado'], dt)

        direcao = _DIRECOES_COZINHEIROS.get(coz['id'], 0)
        tela.blit(frames_coz[direcao], (cx, cy))

        est_key = f"icones/estado_{coz['estado'].lower()}.png"
        tela.blit(_carregar_sprite(est_key), (cx + largura_coz + 4, cy + 4))
        tela.blit(f_peq.render(f"C{coz['id']}: {coz['estado']}", True, COR_TEXTO), (cx, cy + altura_coz + 2))

    # Garçom (muda sprite conforme a bandeja)
    global _ULTIMA_POS_GARCOM, _DIRECAO_GARCOM

    # Calcula a direção comparando a posição atual com o frame anterior
    pos_atual = (garcom_rect.x, garcom_rect.y)
    if _ULTIMA_POS_GARCOM is not None and pos_atual != _ULTIMA_POS_GARCOM:
        dx = pos_atual[0] - _ULTIMA_POS_GARCOM[0]
        dy = pos_atual[1] - _ULTIMA_POS_GARCOM[1]
        if abs(dx) >= abs(dy):
            _DIRECAO_GARCOM = 1 if dx > 0 else 3
        else:
            _DIRECAO_GARCOM = 0 if dy > 0 else 2
    _ULTIMA_POS_GARCOM = pos_atual

    garcom_key = 'personagens/empregada_total.png'

    frames_garcom = _carregar_frames_4dir(garcom_key, garcom_rect.width, garcom_rect.height)
    tela.blit(frames_garcom[_DIRECAO_GARCOM], garcom_rect.topleft)

    garcom_key = 'personagens/empregada total.png'  # ou o nome exato que você salvou em assets/personagens/
    frames_garcom = _carregar_frames_4dir(garcom_key, garcom_rect.width, garcom_rect.height)
    tela.blit(frames_garcom[_DIRECAO_GARCOM], garcom_rect.topleft)


def desenhar_menu(tela: pygame.Surface, opcoes: tuple[str, ...] | list[str], selecionada: int) -> None:
    tela.blit(_carregar_sprite('telas/menu.png'), (0, 0))
    caixa = pygame.Rect(180, 130, 600, 440)
    _desenhar_caixa(tela, caixa, COR_DESTAQUE)

    titulo = _fonte(42).render('RESTAURANTE EXPRESS CONCORRENTE', True, COR_DESTAQUE)
    sub = _fonte(22).render('Programacao Concorrente e Sincronizacao', True, COR_MUTED)
    tela.blit(titulo, (caixa.centerx - titulo.get_width() // 2, 165))
    tela.blit(sub, (caixa.centerx - sub.get_width() // 2, 212))

    f_opc = _fonte(28)
    for i, texto in enumerate(opcoes):
        ativa = i == selecionada
        cor = COR_DESTAQUE if ativa else COR_TEXTO
        prefixo = '> ' if ativa else '  '
        surf = f_opc.render(prefixo + texto, True, cor)
        tela.blit(surf, (240, 275 + i * 44))

    rodape = _fonte(19).render('Setas/W/S: navegar   ENTER: confirmar   Q: sair', True, COR_MUTED)
    tela.blit(rodape, (caixa.centerx - rodape.get_width() // 2, 525))


def desenhar_controles(tela: pygame.Surface) -> None:
    tela.blit(_carregar_sprite('telas/menu.png'), (0, 0))
    caixa = pygame.Rect(150, 100, 660, 520)
    _desenhar_caixa(tela, caixa, COR_DESTAQUE)

    tela.blit(_fonte(36).render('CONTROLES E REGRAS', True, COR_DESTAQUE), (190, 125))
    f_txt = _fonte(22)
    linhas = [
        'Setas ou WASD : mover o garcom (bandeja comporta ate 2 pratos)',
        'F             : pegar prato pronto no balcao ou prato sujo na mesa',
        'E             : entregar prato na mesa do cliente ou sujos no balcao',
        'P             : pausar / continuar partida',
        'R             : reiniciar partida (na pausa, falha ou resultado)',
        'ESC           : voltar ao menu',
        'Q             : sair do jogo',
        '',
        'Cozinheiros (3 threads) preparam pedidos, lavam pratos e repoe estoque.',
        '5 erros (atrasos ou clientes desistindo) encerram em FALHA.',
    ]
    y = 185
    for linha in linhas:
        tela.blit(f_txt.render(linha, True, COR_TEXTO), (185, y))
        y += 32

    voltar = _fonte(20).render('Pressione ESC ou ENTER para voltar ao menu', True, COR_OK)
    tela.blit(voltar, (caixa.centerx - voltar.get_width() // 2, 575))


def desenhar_pausa(tela: pygame.Surface, snap: dict, selecionada: int) -> None:
    caixa = pygame.Rect(270, 190, 420, 320)
    _desenhar_caixa(tela, caixa, COR_DESTAQUE)

    tit = _fonte(36).render('JOGO PAUSADO', True, COR_DESTAQUE)
    tela.blit(tit, (caixa.centerx - tit.get_width() // 2, 215))

    info = _fonte(20).render(
        f"Tempo restante: {snap['tempo_restante']:.1f}s  |  Pontos: {snap['pontos']}",
        True,
        COR_MUTED,
    )
    tela.blit(info, (caixa.centerx - info.get_width() // 2, 260))

    f_opc = _fonte(26)
    for i, texto in enumerate(OPCOES_PAUSA):
        ativa = i == selecionada
        cor = COR_DESTAQUE if ativa else COR_TEXTO
        surf = f_opc.render(('> ' if ativa else '  ') + texto, True, cor)
        tela.blit(surf, (350, 310 + i * 42))

    rodape = _fonte(18).render('P: continuar   R: reiniciar   ESC: menu', True, COR_MUTED)
    tela.blit(rodape, (caixa.centerx - rodape.get_width() // 2, 468))


def desenhar_falha(tela: pygame.Surface, snap: dict) -> None:
    tela.blit(_carregar_sprite('telas/falha.png'), (0, 0))
    caixa = pygame.Rect(180, 140, 600, 440)
    _desenhar_caixa(tela, caixa, COR_ALERTA)

    tit = _fonte(40).render('RESTAURANTE FECHADO (FALHA)', True, COR_ALERTA)
    tela.blit(tit, (caixa.centerx - tit.get_width() // 2, 170))

    f_txt = _fonte(24)
    motivo = 'Limite de erros atingido' if snap.get('fim') == 'ERROS' else 'Encerrado por falha'
    linhas = [
        f"Motivo: {motivo} ({snap['erros']}/{snap['limite_erros']} erros)",
        f"Pontuacao final: {snap['pontos']}",
        f"Servidos: {snap['servidos']}  |  Atrasados: {snap['atrasados']}  |  Cancelados: {snap['cancelados']}",
        f"Modo: {snap['modo']}",
    ]
    y = 245
    for linha in linhas:
        tela.blit(f_txt.render(linha, True, COR_TEXTO), (225, y))
        y += 42

    if snap.get('auditoria'):
        aud = snap['auditoria']
        resumo = (
            f"Auditoria -> Est.neg: {aud['estoque_negativos']} | "
            f"Placar div: {aud['placar_divergencia']} | "
            f"Tar.dup: {aud['tarefas_duplicadas']} | Lav.dup: {aud['lavagens_duplicadas']}"
        )
        tela.blit(_fonte(19).render(resumo, True, COR_DESTAQUE), (210, 435))

    rodape = _fonte(22).render('Pressione R para reiniciar   |   ESC para o menu', True, COR_OK)
    tela.blit(rodape, (caixa.centerx - rodape.get_width() // 2, 515))


def desenhar_resultado(tela: pygame.Surface, snap: dict) -> None:
    tela.blit(_carregar_sprite('telas/resultado.png'), (0, 0))
    caixa = pygame.Rect(180, 140, 600, 440)
    _desenhar_caixa(tela, caixa, COR_OK)

    tit = _fonte(40).render('FIM DE EXPEDIENTE (RESULTADO)', True, COR_OK)
    tela.blit(tit, (caixa.centerx - tit.get_width() // 2, 170))

    f_txt = _fonte(24)
    linhas = [
        f"Pontuacao final: {snap['pontos']}",
        f"Pedidos servidos: {snap['servidos']}",
        f"Entregas atrasadas: {snap['atrasados']}",
        f"Clientes cancelados: {snap['cancelados']}",
        f"Erros: {snap['erros']}/{snap['limite_erros']}  |  Modo: {snap['modo']}",
    ]
    y = 235
    for linha in linhas:
        tela.blit(f_txt.render(linha, True, COR_TEXTO), (225, y))
        y += 38

    if snap.get('auditoria'):
        aud = snap['auditoria']
        resumo = (
            f"Auditoria -> Est.neg: {aud['estoque_negativos']} | "
            f"Placar div: {aud['placar_divergencia']} | "
            f"Tar.dup: {aud['tarefas_duplicadas']} | Lav.dup: {aud['lavagens_duplicadas']}"
        )
        tela.blit(_fonte(19).render(resumo, True, COR_DESTAQUE), (210, 445))

    rodape = _fonte(22).render('Pressione R para reiniciar   |   ESC para o menu', True, COR_DESTAQUE)
    tela.blit(rodape, (caixa.centerx - rodape.get_width() // 2, 515))