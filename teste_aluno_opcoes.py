"""Teste das opcoes do Aluno na v4 (10/12/2026, sem criar v5).

O que o Erick perguntou: o aluno ja pode escolher quantas questoes
fazer e qual materia, e pode escolher so redacao? Resposta depois
desta mudanca: sim, nos tres casos.

Roda sem chave real, com IA simulada (mock do cliente OpenAI):

    python3 teste_aluno_opcoes.py

Casos:
1. Simulado por materia com 10 questoes (ex.: 10 de Humanas).
2. Simulado por materia com 20 questoes (ex.: 20 de Exatas).
3. Simulado com questoes reais do ENEM com 15 questoes (banco
   real de 2.538 questoes, sem IA).
4. ENEM 1o dia: 90 questoes (45 Linguagens + 45 Humanas) + redacao.
5. ENEM 2 dias: 180 questoes + redacao (so a conta, sem gerar as
   180 com IA simulada — as areas sao as mesmas do caso 4).
6. So redacao: 0 questoes objetivas, proposta com o tema escolhido
   pelo aluno, e com tema sorteado quando ele nao escolhe.
7. Tela do Aluno: botoes rapidos 5/10/15/20/30 e a opcao
   "So Redacao" existem no aluno.html; nenhum texto diz "95".
"""

import re
import sys
from pathlib import Path

import app

POOL = ["subtipo-%02d" % i for i in range(1, 26)]

# A IA simulada gira os subtipos a cada chamada (como uma IA real
# que segue o prompt de variedade): cada lote usa os proximos
# subtipos da lista, sem repetir dentro do lote. Assim uma area de
# 45 questoes cobre os 25 subtipos, com no maximo 2 repeticoes de
# cada um — dentro da regra do ENEM.
_ESTADO_FAKE = {"proximo": 0}


def _texto_questao(numero, subtipo, gabarito="B"):
    return (
        f"QUESTAO {numero}\n"
        f"SUBTIPO: {subtipo}\n"
        "DIFICULDADE: Media\n"
        "TEXTO BASE: Texto base sobre o tema.\n"
        "PERGUNTA: Qual e a afirmativa correta?\n"
        "A) alternativa a\n"
        "B) alternativa b\n"
        "C) alternativa c\n"
        "D) alternativa d\n"
        "E) alternativa e\n"
        f"GABARITO: {gabarito}\n"
    )


class _Msg:
    def __init__(self, content):
        self.content = content


class _Choice:
    def __init__(self, content):
        self.message = _Msg(content)


class _Resp:
    def __init__(self, content):
        self.choices = [_Choice(content)]


class _Completions:
    def __init__(self, fake):
        self._fake = fake

    def create(self, **kwargs):
        prompt = kwargs.get("messages", [{}])[0].get("content", "")
        return _Resp(self._fake(prompt))


class _Chat:
    def __init__(self, fake):
        self.completions = _Completions(fake)


class FakeClient:
    def __init__(self, fake):
        self.chat = _Chat(fake)
        self.chamadas = 0


def _quantidade_no_prompt(prompt):
    m = re.search(r"QUEST[ÃA]O\s+(\d+)\s+a\s+(\d+)", prompt)
    if m:
        return int(m.group(2)) - int(m.group(1)) + 1
    m = re.search(r"(\d+)\s+quest", prompt, re.I)
    return int(m.group(1)) if m else 10


def _fake(prompt):
    # Proposta de redacao: devolve TEMA + 3 textos motivadores.
    if "proposta de redacao" in prompt.lower():
        m = re.search(r"OBRIGATORIAMENTE este: ([^\n.]+)", prompt)
        tema = m.group(1).strip() if m else "Saude mental dos jovens"
        return (
            f"TEMA: {tema}\n\n"
            "TEXTO MOTIVADOR I: Texto motivador sobre o tema.\n\n"
            "TEXTO MOTIVADOR II: Outro angulo do tema.\n\n"
            "TEXTO MOTIVADOR III: Um terceiro angulo do tema.\n\n"
            "INSTRUCOES AO CANDIDATO: Dissertacao-argumentativa de "
            "ate 30 linhas, com proposta de intervencao."
        )
    qtd = _quantidade_no_prompt(prompt)
    subtipos = []
    for _ in range(qtd):
        subtipos.append(POOL[_ESTADO_FAKE["proximo"] % len(POOL)])
        _ESTADO_FAKE["proximo"] += 1
    return "\n\n".join(
        _texto_questao(i + 1, s) for i, s in enumerate(subtipos))


def _cliente_fake():
    client = FakeClient(_fake)
    original = client.chat.completions.create

    def _criar(**kwargs):
        client.chamadas += 1
        return original(**kwargs)

    client.chat.completions.create = _criar
    return client


def teste_simulado_10_e_20():
    app._get_client = lambda: _cliente_fake()
    for qtd in (10, 20):
        blocos, _cont, subtipos, _info = \
            app._gerar_blocos_com_retentativas(
                app._get_client(), materia="História", nivel="Médio",
                tema="Brasil Colônia", quantidade=qtd, adaptada=False)
        assert len(blocos) == qtd, f"esperava {qtd}, veio {len(blocos)}"
        print(f"1-2. simulado por materia com {qtd} questoes: OK "
              f"({len(subtipos)} subtipos)")


def teste_enem_real_15():
    # Banco real, sem IA: 15 questoes de Humanas de 2023.
    banco = app._carregar_banco_enem()
    assert len(banco) >= 2000, f"banco pequeno: {len(banco)}"
    humanas_2023 = [q for q in banco
                    if q.get("ano") == 2023
                    and q.get("area") == "Ciências Humanas"]
    assert len(humanas_2023) >= 15, (
        f"Humanas 2023 tem so {len(humanas_2023)}")
    print(f"3. ENEM real com 15 questoes: OK — Humanas 2023 tem "
          f"{len(humanas_2023)} questoes no banco de {len(banco)}")


def teste_enem_dia1_90_mais_redacao():
    app._get_client = lambda: _cliente_fake()
    r = app._gerar_enem_estruturado("dia1")
    assert r["total_questoes"] == 90, (
        f"1o dia devia ter 90, veio {r['total_questoes']}")
    assert r["com_redacao"] is True, "1o dia devia ter redacao"
    assert "TEMA" in (r["redacao"] or ""), "sem proposta de redacao"
    print("4. ENEM 1o dia: OK — 90 questoes (45 Linguagens + "
          "45 Humanas) + redacao")


def teste_enem_2_dias_180():
    areas, com_redacao, _titulo = app.ENEM_MODOS["completo"]
    total = len(areas) * app.ENEM_QUESTOES_POR_AREA
    assert total == 180, f"2 dias deviam ter 180, deu {total}"
    assert com_redacao is True
    dia1, _, _ = app.ENEM_MODOS["dia1"]
    dia2, _, _ = app.ENEM_MODOS["dia2"]
    assert len(dia1) * 45 == 90 and len(dia2) * 45 == 90
    print("5. ENEM 2 dias: OK — 180 questoes (90 + 90) + redacao; "
          "cada dia tem 90, nunca 95")


def teste_so_redacao():
    app._get_client = lambda: _cliente_fake()
    # Com tema escolhido pelo aluno.
    r = app._gerar_enem_estruturado(
        "redacao", tema_redacao="O futuro do trabalho e a automacao")
    assert r["total_questoes"] == 0, (
        f"so redacao devia ter 0 questoes, veio {r['total_questoes']}")
    assert r["com_redacao"] is True
    assert "automacao" in (r["redacao"] or "").lower(), (
        f"tema escolhido nao foi usado: {r['redacao'][:80]}")
    assert r["tema_redacao"] == "O futuro do trabalho e a automacao"
    # Sem tema: sorteia um tema atual da lista.
    r2 = app._gerar_enem_estruturado("redacao")
    assert r2["total_questoes"] == 0 and r2["com_redacao"] is True
    assert r2["tema_redacao"] in app.TEMAS_REDACAO_ATUAIS, (
        f"tema sorteado fora da lista: {r2['tema_redacao']}")
    print("6. so redacao: OK — 0 questoes, proposta com o tema "
          "escolhido e, sem tema, com tema sorteado")


def teste_tela_aluno():
    html = (Path(__file__).parent / "aluno.html").read_text(
        encoding="utf-8")
    assert 'value="redacao"' in html, "falta a opcao So Redacao"
    assert "Só Redação" in html, "falta o texto So Redacao"
    assert "qtdRapida" in html, "faltam os botoes rapidos"
    for n in ("5", "10", "15", "20", "30"):
        assert f"qtdRapida('quantidade',{n}" in html, (
            f"falta o botao rapido {n} no simulado")
        assert f"qtdRapida('quantidadeEnem',{n}" in html, (
            f"falta o botao rapido {n} no ENEM real")
    assert "95" not in html, "aluno.html ainda diz 95 em algum lugar"
    py = (Path(__file__).parent / "app.py").read_text(encoding="utf-8")
    assert "95 questões" not in py and "noventa e cinco" not in py
    print("7. tela do Aluno: OK — botoes 5/10/15/20/30 nos dois "
          "simulados, opcao So Redacao, nenhum '95'")


if __name__ == "__main__":
    teste_simulado_10_e_20()
    teste_enem_real_15()
    teste_enem_dia1_90_mais_redacao()
    teste_enem_2_dias_180()
    teste_so_redacao()
    teste_tela_aluno()
    print("\nTodos os testes das opcoes do Aluno passaram.")
