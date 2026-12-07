"""Testes do demo_corrida.py: o modo SEGURO tem que sair zerado; o INSEGURO só imprime."""
from core.modelos import Modo
from demo_corrida import consistente, imprimir_tabela, rodar


def test_demo_modo_seguro_tudo_zerado():
    """Modo SEGURO: nenhuma inconsistência e nenhum recurso acima do limite."""
    r = rodar(Modo.SEGURO, duracao=3, semente=1, progresso=False)
    assert consistente(r), r['auditoria']
    for nome, s in r['recursos'].items():
        assert s['max_em_uso'] <= s['capacidade'], nome


def test_demo_modo_inseguro_roda_e_imprime(capsys):
    """Modo INSEGURO: só confere que roda e imprime a tabela.
    A corrida é provável, mas não garantida, então não exige inconsistência."""
    r = rodar(Modo.INSEGURO, duracao=3, semente=1, progresso=False)
    imprimir_tabela(r)
    assert 'modo INSEGURO' in capsys.readouterr().out  
