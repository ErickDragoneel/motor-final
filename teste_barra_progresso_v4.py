"""Teste da barra de progresso da v4 (10/12/2026, sem criar v5).

O Erick pediu: ao gerar uma prova (ex.: 15 questoes), a tela mostra
uma barrinha com quantas questoes ja foram geradas (7/15), a % e a
previsao de tempo — em vez de uma tela parada por minutos. Se a
geracao tentar de novo sozinha (ate 3 vezes), a barra mostra
"tentativa 2 de 3" e continua sem zerar e sem mostrar erro.

Roda sem chave real, com IA simulada (mock do cliente OpenAI):

    python3 teste_barra_progresso_v4.py

Casos:
1. Progresso em 10 questoes: os eventos on_progress chegam, com
   feitas crescendo ate 10/10, e a prova sai completa.
2. Progresso em 15 questoes: feitas chega a 15/15 (2 lotes).
3. Retentativa visivel: IA que so cobre 2 subtipos nas primeiras
   chamadas -> aparece "tentativa 2 de 3" nos eventos e a prova
   sai mesmo assim, sem o usuario clicar de novo.
4. Stream SSE: _stream_com_progresso emite progresso 0/10,
   progresso 10/10 e "concluido" com a prova, em ordem.
5. _gerar_prova_completa repassa on_progress (o Professor usa
   /gerar_prova_stream, que passa por ela).
6. Tela do cliente sem mencao a OpenAI/ChatGPT/custo da IA.
"""

import asyncio
import json
import re
import sys

import app

POOL = ["subtipo-%02d" % i for i in range(1, 13)]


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


class _FakeCompletions:
    """IA simulada: devolve N questoes com subtipos do POOL, em
    rodizio. `teimosa_ate`: nas primeiras N chamadas, so usa 2
    subtipos (para forcar a retentativa); depois usa o POOL todo."""

    def __init__(self, teimosa_ate=0):
        self.chamadas = 0
        self.teimosa_ate = teimosa_ate
        self.indice = 0
        self.indice_cheio = 2

    def create(self, **kwargs):
        prompt = kwargs.get("messages", [{}])[0].get("content", "")
        m = re.search(r"numeradas de (\d+) a (\d+)", prompt)
        inicio, fim = (int(m.group(1)), int(m.group(2))) if m else (1, 10)
        self.chamadas += 1
        partes = []
        for numero in range(inicio, fim + 1):
            if self.chamadas <= self.teimosa_ate:
                sub = POOL[self.indice % 2]
                self.indice += 1
            else:
                sub = POOL[self.indice_cheio % len(POOL)]
                self.indice_cheio += 1
            partes.append(_texto_questao(numero, sub))
        return _Resp("\n\n".join(partes))


class _FakeChat:
    def __init__(self, fake):
        self.completions = fake


class _FakeClient:
    def __init__(self, teimosa_ate=0):
        self.chat = _FakeChat(_FakeCompletions(teimosa_ate))


def _coletar_progresso():
    eventos = []

    def on_progress(feitas, total, mensagem):
        eventos.append((feitas, total, mensagem))

    return eventos, on_progress


def teste_progresso_10_questoes():
    eventos, on_progress = _coletar_progresso()
    blocos, _contagem, _subtipos, _info = app._gerar_blocos_com_retentativas(
        _FakeClient(), "Historia", "3o Ano - Ensino Medio",
        "Brasil Colonia", 10, False, on_progress=on_progress)
    assert len(blocos) == 10, f"esperava 10 blocos, veio {len(blocos)}"
    assert eventos, "nenhum evento de progresso chegou"
    feitas_max = max(f for f, _t, _m in eventos)
    assert feitas_max == 10, f"progresso parou em {feitas_max}/10: {eventos}"
    assert all(t == 10 for _f, t, _m in eventos), eventos
    assert any("tentativa 1 de 3" in m for _f, _t, m in eventos), eventos
    print("OK 1. progresso 10 questoes: eventos ate 10/10, prova completa")


def teste_progresso_15_questoes():
    eventos, on_progress = _coletar_progresso()
    blocos, _contagem, _subtipos, _info = app._gerar_blocos_com_retentativas(
        _FakeClient(), "Historia", "3o Ano - Ensino Medio",
        "Brasil Colonia", 15, False, on_progress=on_progress)
    assert len(blocos) == 15, f"esperava 15 blocos, veio {len(blocos)}"
    feitas_max = max(f for f, _t, _m in eventos)
    assert feitas_max == 15, f"progresso parou em {feitas_max}/15: {eventos}"
    assert all(t == 15 for _f, t, _m in eventos), eventos
    print("OK 2. progresso 15 questoes: eventos ate 15/15, prova completa")


def teste_progresso_mostra_tentativa_2():
    eventos, on_progress = _coletar_progresso()
    blocos, _contagem, _subtipos, _info = app._gerar_blocos_com_retentativas(
        _FakeClient(teimosa_ate=20), "Historia", "3o Ano - Ensino Medio",
        "Brasil Colonia", 10, False, on_progress=on_progress)
    assert len(blocos) == 10, f"esperava 10 blocos, veio {len(blocos)}"
    assert any("tentativa 2 de 3" in m for _f, _t, m in eventos), (
        "a barra nao mostrou 'tentativa 2 de 3': "
        + str([m for _f, _t, m in eventos]))
    feitas_max = max(f for f, _t, _m in eventos)
    assert feitas_max == 10, f"progresso parou em {feitas_max}/10"
    print("OK 3. retentativa visivel: 'tentativa 2 de 3' no progresso, "
          "prova entregue sem clicar de novo")


def teste_stream_sse():
    def rodar(progresso):
        progresso(0, 10, "Gerando... tentativa 1 de 3")
        progresso(10, 10, "Geradas 10 de 10 questoes")
        return {"prova": "PROVA " + "x" * 30}

    resposta = app._stream_com_progresso(rodar)

    async def coletar():
        pedacos = []
        async for pedaco in resposta.body_iterator:
            pedacos.append(pedaco.decode("utf-8")
                           if isinstance(pedaco, bytes) else pedaco)
        return "".join(pedacos)

    texto = asyncio.run(coletar())
    eventos = []
    for bloco in texto.split("\n\n"):
        bloco = bloco.strip()
        if bloco.startswith("data:"):
            eventos.append(json.loads(bloco[5:].strip()))
    assert len(eventos) == 3, f"esperava 3 eventos SSE, vieram {eventos}"
    assert eventos[0]["tipo"] == "progresso"
    assert (eventos[0]["feitas"], eventos[0]["total"]) == (0, 10), eventos[0]
    assert (eventos[1]["feitas"], eventos[1]["total"]) == (10, 10), eventos[1]
    assert eventos[2]["tipo"] == "concluido", eventos[2]
    assert eventos[2]["prova"].startswith("PROVA "), eventos[2]
    print("OK 4. stream SSE: progresso 0/10, 10/10 e concluido, em ordem")


def teste_responder_geracao_repasse_progresso():
    eventos, on_progress = _coletar_progresso()
    cliente = _FakeClient()
    original = app._get_client
    app._get_client = lambda: cliente
    try:
        prova, _gab, _cont, _subs = app._gerar_prova_completa(
            "Historia", "3o Ano - Ensino Medio", "Brasil Colonia",
            15, False, on_progress=on_progress)
    finally:
        app._get_client = original
    assert prova.count("QUESTAO") == 15, (
        f"esperava 15 QUESTAO na prova, vieram {prova.count('QUESTAO')}")
    feitas_max = max(f for f, _t, _m in eventos)
    assert feitas_max == 15, f"progresso parou em {feitas_max}/15: {eventos}"
    print("OK 5. _gerar_prova_completa repassa o progresso ate 15/15")


def teste_rotas_stream_existem():
    rotas = [r.path for r in app.app.routes]
    for rota in ("/gerar_prova_stream",
                 "/gerar_prova_interativa_stream",
                 "/gerar_concurso_interativo_stream"):
        assert rota in rotas, f"rota {rota} nao existe: {rotas}"
    print("OK 6. rotas de stream existem: /gerar_prova_stream, "
          "/gerar_prova_interativa_stream, /gerar_concurso_interativo_stream")


def teste_tela_sem_mencao_openai():
    from pathlib import Path
    base = Path(__file__).resolve().parent
    for nome in ("professor.html", "aluno.html", "concurso.html"):
        texto = (base / nome).read_text(encoding="utf-8")
        for proibido in ("OpenAI", "ChatGPT", "crédito", "credito"):
            assert proibido not in texto, (
                f"{nome} ainda menciona {proibido!r} na tela do cliente")
        assert "bp-barra" in texto, f"{nome} nao tem a barra de progresso"
        assert "tentativa" in texto.lower(), (
            f"{nome} nao fala da tentativa automatica")
    print("OK 7. telas sem OpenAI/ChatGPT/custo da IA, com barra de progresso")


if __name__ == "__main__":
    teste_progresso_10_questoes()
    teste_progresso_15_questoes()
    teste_progresso_mostra_tentativa_2()
    teste_stream_sse()
    teste_responder_geracao_repasse_progresso()
    teste_rotas_stream_existem()
    teste_tela_sem_mencao_openai()
    print("\nTodos os testes da barra de progresso passaram.")
