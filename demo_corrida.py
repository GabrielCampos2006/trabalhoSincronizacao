"""Demonstração da condição de corrida.

    python demo_corrida.py --modo inseguro   -> as inconsistências aparecem
    python demo_corrida.py --modo seguro     -> tudo zerado e dentro dos limites
"""
from __future__ import annotations

import argparse
import dataclasses
import threading
import time

from core.jogo import Jogo
from core.modelos import Modo, config_demo


class Caixa(threading.Thread):
    """Thread extra que registra pontos sem parar, para forçar a corrida no Placar"""

    def __init__(self, jogo, numero: int):
        super().__init__(name=f'caixa-{numero}', daemon=True)
        self.jogo = jogo

    def run(self) -> None:
        while not self.jogo.parar.is_set():
            self.jogo.placar.registrar(1, 'servido', self.name)


def rodar(modo: Modo, cozinheiros: int = 8, duracao: float = 20, semente: int | None = None,
          caixas: int = 4, progresso: bool = True) -> dict:
    """Roda uma partida com o perfil config_demo e devolve o relatório da Auditoria."""
    config = dataclasses.replace(config_demo(modo), n_cozinheiros=cozinheiros,
                                 duracao_partida=duracao, semente=semente)
    jogo = Jogo(config)
    extras = [Caixa(jogo, i + 1) for i in range(caixas)]
    jogo.iniciar()
    for t in extras:
        t.start()
    try:
        while jogo.terminou() is None:
            time.sleep(0.5)
            if progresso:
                print(f'\r  {modo.name}: {jogo.tempo_restante():5.1f} s restantes', end='', flush=True)
    finally:
        jogo.encerrar()  # para todas as threads do jogo
        for t in extras:
            t.join(timeout=2)
    if progresso:
        print()

    return {
        'modo': modo.name,
        'auditoria': jogo.auditoria.relatorio(jogo),
        'recursos': {nome: r.snapshot() for nome, r in jogo.recursos.items()},
        'placar': jogo.placar.snapshot(),
        'estoque': jogo.estoque.snapshot(),
    }


def imprimir_tabela(r: dict) -> None:
    """Imprime as medições da Auditoria e o uso máximo de cada recurso."""
    aud = r['auditoria']
    linhas = [
        ('Estoque negativo (retiradas)', aud['estoque_negativos']),
        ('Inconsistência do estoque', aud['estoque_inconsistencia']),
        ('Divergência do placar', aud['placar_divergencia']),
        ('Tarefas duplicadas', aud['tarefas_duplicadas']),
        ('Pratos lavados duas vezes', aud['lavagens_duplicadas']),
    ]
    print(f'\n=== Resultado: modo {r["modo"]} ===')
    for nome, valor in linhas:
        print(f'  {nome:<32}{valor:>8}  {"OK" if valor == 0 else "INCONSISTENTE"}')
    print('  Uso máximo dos recursos:')
    for nome, s in r['recursos'].items():
        excedeu = s['max_em_uso'] > s['capacidade']
        print(f'    {nome:<10}{s["max_em_uso"]:>4} / {s["capacidade"]:<4}'
              f'{"ACIMA DO LIMITE" if excedeu else "OK"}')
    print(f'  Estoque final: {r["estoque"]}')
    print(f'  Pontos no placar: {r["placar"]["pontos"]}')


def consistente(r: dict) -> bool:
    """True se a Auditoria não achou nenhum problema."""
    aud = r['auditoria']
    return not aud['violacoes_recursos'] and all(
        aud[k] == 0 for k in ('estoque_negativos', 'estoque_inconsistencia', 'placar_divergencia',
                              'tarefas_duplicadas', 'lavagens_duplicadas'))


def main(argv: list[str] | None = None) -> int:
    """Lê os argumentos da linha de comando, roda a demo e imprime o resultado."""
    p = argparse.ArgumentParser(description='Demonstração de condição de corrida.')
    p.add_argument('--modo', choices=['seguro', 'inseguro'], default='inseguro')
    p.add_argument('--cozinheiros', type=int, default=8)
    p.add_argument('--duracao', type=float, default=20, help='segundos de partida')
    p.add_argument('--semente', type=int, default=None)
    p.add_argument('--caixas', type=int, default=4, help='threads extras disputando o placar')
    a = p.parse_args(argv)

    modo = Modo.SEGURO if a.modo == 'seguro' else Modo.INSEGURO
    r = rodar(modo, a.cozinheiros, a.duracao, a.semente, a.caixas)
    imprimir_tabela(r)
    ok = consistente(r)
    print('\nNenhuma inconsistência.' if ok else '\nInconsistências encontradas (corrida).')
    return 0 if ok or modo == Modo.INSEGURO else 1  # no seguro, 1 = erro de sincronização


if __name__ == '__main__':
    raise SystemExit(main())
