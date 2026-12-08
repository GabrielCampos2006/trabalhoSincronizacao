"""A Auditoria precisa enxergar todos os recursos do Jogo, inclusive as mesas."""
from core.jogo import Jogo
from core.modelos import Config, Modo


def test_violacao_das_mesas_aparece_no_relatorio():
    jogo = Jogo(Config(modo=Modo.INSEGURO))           # sem semáforo: tentar() sempre dá True
    for _ in range(jogo.config.n_mesas + 1):
        jogo.recursos['mesas'].tentar()
    rel = jogo.auditoria.relatorio(jogo)
    assert rel['violacoes_recursos'] == {'mesas': jogo.config.n_mesas + 1}


def test_modo_seguro_sem_violacao():
    jogo = Jogo(Config(modo=Modo.SEGURO))
    for _ in range(10):
        jogo.recursos['mesas'].tentar()
    assert jogo.auditoria.relatorio(jogo)['violacoes_recursos'] == {}
