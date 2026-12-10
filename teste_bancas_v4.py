"""Teste das bancas de concurso ampliadas (10/12/2026, v4, SEM criar v5).

O Erick apontou que a parte de concurso ficou pouco trabalhada e
pediu o maximo possivel de bancas, com uma base ampla.

O que mudou:
- PERFIS_BANCA foi de 9 para 19 bancas: entram Consulplan, IADES,
  Fundatec, FUMARC, FUNDEP, IBAM, FEPESE, Legalle, Objetiva e
  FAUEL. Os 9 perfis antigos foram enriquecidos (formato, tipo de
  distrator, nivel e se cobra redacao).
- A tela do Concurso deixa a banca em aberto: "Outra banca (digite
  o nome)" usa o perfil padrao de concurso, sem inventar que
  conhece aquela banca. E ha uma caixa "esta banca cobra redacao",
  para o concurso cujo edital pede redacao.
- Redacao por banca agora e decidida por _cobra_redacao (lista
  BANCAS_COM_REDACAO), nao mais pelo texto do rotulo da tela.

REGRA JURIDICA (definida pelo Erick): o site NAO copia provas
inteiras nem reproduz questoes oficiais de 2015, 2020, 2024 ou
qualquer ano. As bancas sao privadas, sem API/banco aberto. O site
gera questoes NOVAS e INEDITAS no estilo e na dificuldade da banca,
usando provas anteriores SO como referencia de estilo. Nao existe
importacao de questoes reais de concurso nem mistura de questoes
reais de anos diferentes numa prova so.

Roda sem chave real, com IA simulada (mock do cliente OpenAI):

    python3 teste_bancas_v4.py

Casos:
1. 19 bancas, com as 10 novas presentes.
2. Perfis distintos e completos: cada perfil fala de formato,
   distrator, dificuldade e redacao.
3. _perfil_banca devolve o perfil certo por banca (e o apelido
   Cebraspe cai no CESPE); banca fora da lista usa o perfil padrao.
4. _cobra_redacao: True nas 9 bancas da lista, False nas demais
   e em banca desconhecida.
5. Geracao com IA simulada: 10 questoes para CESPE (antiga),
   Consulplan e Fundatec (novas) - o prompt leva o perfil da
   banca, e a prova sai completa, sem gabarito antes da entrega.
6. HTTP (TestClient, IA simulada): /bancas lista 19 bancas;
   /gerar_concurso_interativo com banca nova devolve 10 questoes.
7. Nao ha banco de questoes reais de concurso no codigo: nenhum
   arquivo banco_concurso.json nem importacao de concurso.
"""

import re
import sys

import app
from teste_barra_progresso_v4 import _FakeClient

NOVAS = ["CONSULPLAN", "IADES", "FUNDATEC", "FUMARC", "FUNDEP",
         "IBAM", "FEPESE", "LEGALLE", "OBJETIVA", "FAUEL"]
ANTIGAS = ["CESPE", "FGV", "FCC", "VUNESP", "AOCP", "CESGRANRIO",
           "IBFC", "QUADRIX", "IDECAN"]


def teste_total_19_bancas():
    assert len(app.PERFIS_BANCA) == 19, (
        f"esperava 19 bancas, veio {len(app.PERFIS_BANCA)}")
    for banca in ANTIGAS + NOVAS:
        assert banca in app.PERFIS_BANCA, f"falta a banca {banca}"
    print("OK 1. 19 bancas: 9 antigas + 10 novas "
          "(Consulplan, IADES, Fundatec, FUMARC, FUNDEP, IBAM, "
          "FEPESE, Legalle, Objetiva, FAUEL)")


def teste_perfis_distintos_e_completos():
    perfis = list(app.PERFIS_BANCA.values())
    assert len(set(perfis)) == 19, "ha perfis repetidos entre bancas"
    for banca, perfil in app.PERFIS_BANCA.items():
        texto = perfil.lower()
        assert "dificuldade" in texto, f"{banca} nao fala de dificuldade"
        assert "distrator" in texto, f"{banca} nao fala de distrator"
        assert "redacao" in texto, f"{banca} nao fala de redacao"
        assert len(perfil) > 150, f"perfil de {banca} curto demais"
    print("OK 2. perfis distintos, cada um com formato, distrator, "
          "dificuldade e redacao")


def teste_perfil_por_banca_e_alias():
    assert "JULGAMENTO" in app._perfil_banca("CESPE")
    assert "LONGO" in app._perfil_banca("FGV")
    assert "LETRA DA LEI" in app._perfil_banca("FCC")
    assert "Consulplan" in app._perfil_banca("CONSULPLAN")
    assert "Fundatec" in app._perfil_banca("FUNDATEC")
    # Apelido: Cebraspe cai no perfil do CESPE.
    assert app._perfil_banca("Cebraspe") == app._perfil_banca("CESPE")
    assert app._perfil_banca("Instituto AOCP") == app._perfil_banca("AOCP")
    # Banca fora da lista: perfil padrao, sem inventar conhecimento.
    assert app._perfil_banca("Banca XYZ") == app.PERFIL_BANCA_PADRAO
    assert app._perfil_banca("") == app.PERFIL_BANCA_PADRAO
    print("OK 3. perfil certo por banca, apelidos (Cebraspe, "
          "Instituto AOCP) e padrao para banca desconhecida")


def teste_cobra_redacao():
    for banca in ("CESPE", "FGV", "FCC", "VUNESP", "AOCP", "CESGRANRIO",
                  "CONSULPLAN", "IADES", "FUNDATEC"):
        assert app._cobra_redacao(banca), f"{banca} devia cobrar redacao"
    for banca in ("IBFC", "QUADRIX", "IDECAN", "FUMARC", "FUNDEP",
                  "IBAM", "FEPESE", "LEGALLE", "OBJETIVA", "FAUEL"):
        assert not app._cobra_redacao(banca), (
            f"{banca} nao devia cobrar redacao por padrao")
    assert not app._cobra_redacao("Banca XYZ")
    print("OK 4. redacao: 9 bancas cobram com frequencia; as demais "
          "so quando o edital pede (caixa na tela)")


class _FakeGravador:
    """IA simulada que grava o prompt recebido, para provar que o
    perfil da banca vai para a geracao."""

    def __init__(self):
        self.prompts = []
        self._base = _FakeClient()

    def create(self, **kwargs):
        msgs = kwargs.get("messages", [{}])
        self.prompts.append(msgs[0].get("content", ""))
        return self._base.chat.completions.create(**kwargs)


class _ClienteGravador:
    def __init__(self):
        self.chat = _FakeGravador()
        # _FakeClient guarda o completions em chat.completions; aqui
        # o chat JA e o gravador, entao completions = ele mesmo.
        self.chat.completions = self.chat


def _gerar_10(banca):
    gravador = _ClienteGravador()
    blocos, _c, _s, _i = app._gerar_blocos_com_retentativas(
        gravador, "Direito Constitucional", f"Concurso - {banca}",
        "Analista", 10, False, perfil_banca=app._perfil_banca(banca))
    assert len(blocos) == 10, f"{banca}: esperava 10, veio {len(blocos)}"
    return gravador.chat.prompts


def teste_geracao_3_bancas():
    prompts_cespe = _gerar_10("CESPE")
    assert any("CESPE" in p for p in prompts_cespe), (
        "o prompt do CESPE nao levou o perfil da banca")
    prompts_consulplan = _gerar_10("CONSULPLAN")
    assert any("Consulplan" in p for p in prompts_consulplan), (
        "o prompt da Consulplan nao levou o perfil da banca")
    prompts_fundatec = _gerar_10("FUNDATEC")
    assert any("Fundatec" in p for p in prompts_fundatec), (
        "o prompt da Fundatec nao levou o perfil da banca")
    # Os 3 prompts sao diferentes: o estilo muda por banca.
    assert prompts_cespe[0] != prompts_consulplan[0] != prompts_fundatec[0]
    print("OK 5. geracao com IA simulada: 10 questoes para CESPE, "
          "Consulplan e Fundatec, cada uma com o perfil da banca "
          "no prompt")


def teste_http_bancas_e_geracao():
    from pathlib import Path
    from fastapi.testclient import TestClient
    import teste_barra_progresso_v4 as tbp

    base = Path(__file__).resolve().parent
    cliente = TestClient(app.app)
    r = cliente.get("/bancas")
    assert r.status_code == 200, f"/bancas: {r.status_code}"
    dados = r.json()
    assert dados["total"] == 19, f"/bancas: total {dados['total']}"
    nomes = [b["banca"] for b in dados["bancas"]]
    assert "CONSULPLAN" in nomes and "FUNDATEC" in nomes
    # Geracao com banca nova, IA simulada (sem chave real).
    app._get_client_orig = app._get_client
    app._get_client = lambda: tbp._FakeClient()
    try:
        r = cliente.get("/gerar_concurso_interativo",
                        params={"materia": "Direito Constitucional",
                                "banca": "CONSULPLAN",
                                "quantidade": 10})
        assert r.status_code == 200, f"gerar concurso: {r.status_code}"
        d = r.json()
        assert len(d.get("questoes", [])) == 10, (
            f"esperava 10 questoes, veio {len(d.get('questoes', []))}")
        # Sem gabarito antes da entrega: nenhuma questao traz a
        # resposta correta junto.
        for q in d["questoes"]:
            assert "resposta_correta" not in q, (
                "gabarito vazou antes da entrega")
    finally:
        app._get_client = app._get_client_orig
    print("OK 6. HTTP: /bancas lista 19; /gerar_concurso_interativo "
          "com Consulplan devolve 10 questoes sem gabarito")


def teste_sem_banco_real_de_concurso():
    from pathlib import Path
    base = Path(__file__).resolve().parent
    assert not (base / "banco_concurso.json").exists(), (
        "nao deve existir banco de questoes reais de concurso")
    codigo = (base / "app.py").read_text(encoding="utf-8")
    for proibido in ("importar_concurso", "banco_concurso",
                     "questoes_reais_concurso"):
        assert proibido not in codigo, (
            f"app.py menciona {proibido!r}: nao pode haver importacao "
            "de questoes reais de concurso")
    html = (base / "concurso.html").read_text(encoding="utf-8")
    assert "OUTRA" in html and "bancaOutra" in html, (
        "a tela nao tem a opcao de digitar outra banca")
    assert "cobraRedacao" in html, "a tela nao tem a caixa de redacao"
    print("OK 7. sem banco real de concurso: nada de importacao nem "
          "copia de questao oficial; tela com outra banca e redacao")


if __name__ == "__main__":
    teste_total_19_bancas()
    teste_perfis_distintos_e_completos()
    teste_perfil_por_banca_e_alias()
    teste_cobra_redacao()
    teste_geracao_3_bancas()
    teste_http_bancas_e_geracao()
    teste_sem_banco_real_de_concurso()
    print("\nTodos os testes das bancas passaram.")
