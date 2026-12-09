"""Teste das retentativas automaticas da v4 (09/12/2026, sem criar v5).

Correcao do problema que o Erick apontou: quando a IA gerava uma
prova com subtipos repetidos, o site recusava a prova inteira e o
usuario tinha de clicar em "gerar" de novo. Agora o servidor tenta
sozinho ate 3 vezes, gera so as questoes que faltam e afrouxa o
minimo de subtipos a cada tentativa.

Roda sem chave real, com IA simulada (mock do cliente OpenAI):

    python3 teste_retentativas_v4.py

Casos:
1. Caso do Erick: 1a geracao com 5 subtipos em 10 questoes -> o
   site completa a variedade sozinho (reposicao parcial) e entrega
   a prova, sem erro e sem o usuario clicar de novo.
2. IA teimosa (sempre os mesmos 2 subtipos): depois de 3
   tentativas automaticas o site devolve erro claro dizendo que
   tentou 3 vezes — e NAO entrega prova repetitiva.
3. Relaxamento: IA que so cobre 7 subtipos em 10 questoes -> a
   tentativa 1 (minimo 10) falha, a tentativa 2 (minimo 6) passa
   e a prova e entregue, com gabarito equilibrado.
4. Quantidade incompleta: IA gera 6 de 10 na 1a chamada -> o site
   completa so as 4 que faltam e entrega 10.
5. Gabarito todo em B: o equilibrador deixa 2 de cada letra, sem
   3 seguidas iguais.
"""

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
    """Mock do cliente OpenAI: create(prompt) -> texto de prova."""

    def __init__(self, fake):
        self.chat = _Chat(fake)
        self.chamadas = 0


def _fazer_fake(fake):
    client = FakeClient(fake)
    original = client.chat.completions.create

    def _criar(**kwargs):
        client.chamadas += 1
        return original(**kwargs)

    client.chat.completions.create = _criar
    return client


def _subtipos_exigidos(prompt):
    m = re.search(r"use SOMENTE estes subtipos[^:]*:\s*([^\n.]+)", prompt)
    if m:
        return [s.strip() for s in m.group(1).split(",") if s.strip()]
    return []


def _subtipos_usados(prompt):
    m = re.search(
        r"SUBTIPOS JA USADOS NOS LOTES ANTERIORES"
        r"(?: \(NAO repita nenhum deles neste lote\))?:\s*([^\n]+)",
        prompt)
    if m:
        return [s.strip().rstrip(".") for s in m.group(1).split(",")
                if s.strip()]
    return []


def _quantidade_no_prompt(prompt):
    # O prompt pede "QUESTAO inicio a fim" ou "N questoes"; usa o
    # numero de questoes pedido no lote (10 por padrao, 1 na reposicao).
    m = re.search(r"QUEST[ÃA]O\s+(\d+)\s+a\s+(\d+)", prompt)
    if m:
        return int(m.group(2)) - int(m.group(1)) + 1
    m = re.search(r"(\d+)\s+quest", prompt, re.I)
    return int(m.group(1)) if m else 10


def _gerar_com(client, **kwargs):
    kwargs.setdefault("subtipos_lista", None)
    kwargs.setdefault("on_progress", None)
    kwargs.setdefault("perfil_banca", None)
    return app._gerar_blocos_com_retentativas(client, **kwargs)


# ---------------------------------------------------------- caso 1
def teste_caso_do_erick():
    """5 subtipos em 10 questoes -> reposicao parcial resolve sozinha."""
    chamadas = {"n": 0}

    def fake(prompt):
        chamadas["n"] += 1
        exigidos = _subtipos_exigidos(prompt)
        usados = _subtipos_usados(prompt)
        qtd = _quantidade_no_prompt(prompt)
        if exigidos:
            subtipos = [exigidos[0]] * qtd
        elif usados:
            livres = [s for s in POOL if s not in usados]
            subtipos = [livres[0]] * qtd if livres else [POOL[0]] * qtd
        else:
            # 1a geracao completa: so 5 subtipos, cada um 2 vezes.
            subtipos = [POOL[i % 5] for i in range(qtd)]
        return "\n\n".join(
            _texto_questao(i + 1, s) for i, s in enumerate(subtipos))

    client = _fazer_fake(fake)
    blocos, contagem, subtipos, info = _gerar_com(
        client, materia="História", nivel="Médio",
        tema="Brasil Colônia", quantidade=10, adaptada=False)
    assert len(blocos) == 10, f"esperava 10, veio {len(blocos)}"
    assert len(subtipos) >= 6, f"variedade baixa: {subtipos}"
    letras = [b["gabarito"] for b in blocos]
    assert not any(letras[i - 2] == letras[i - 1] == letras[i]
                   for i in range(2, len(letras))), "tripla no gabarito"
    assert client.chamadas > 1, "devia ter tentado de novo sozinho"
    print(f"1. caso do Erick: OK — {len(subtipos)} subtipos, "
          f"tentativas={info['tentativas']}, chamadas={client.chamadas}, "
          f"gabarito {contagem}")


# ---------------------------------------------------------- caso 2
def teste_ia_teimosa():
    """IA que so devolve 2 subtipos: erro so depois de 3 tentativas."""

    def fake(prompt):
        qtd = _quantidade_no_prompt(prompt)
        subtipos = [POOL[i % 2] for i in range(qtd)]
        return "\n\n".join(
            _texto_questao(i + 1, s) for i, s in enumerate(subtipos))

    client = _fazer_fake(fake)
    try:
        _gerar_com(client, materia="História", nivel="Médio",
                   tema="Brasil Colônia", quantidade=10, adaptada=False)
    except RuntimeError as e:
        assert "3 vezes" in str(e), f"erro devia citar 3 tentativas: {e}"
        print(f"2. IA teimosa: OK — erro so depois de 3 tentativas "
              f"({client.chamadas} chamadas), sem entregar prova repetida")
        return
    raise AssertionError("devia ter falhado, mas entregou prova")


# ---------------------------------------------------------- caso 3
def teste_relaxamento():
    """IA cobre 7 subtipos em 10: tentativa 1 falha, tentativa 2 passa."""

    def fake(prompt):
        qtd = _quantidade_no_prompt(prompt)
        subtipos = [POOL[i % 7] for i in range(qtd)]
        return "\n\n".join(
            _texto_questao(i + 1, s) for i, s in enumerate(subtipos))

    client = _fazer_fake(fake)
    blocos, contagem, subtipos, info = _gerar_com(
        client, materia="História", nivel="Médio",
        tema="Brasil Colônia", quantidade=10, adaptada=False)
    assert len(blocos) == 10
    assert len(subtipos) == 7, f"esperava 7 subtipos, veio {subtipos}"
    assert info["tentativas"] == 2, f"esperava tentativa 2, veio {info}"
    letras = [b["gabarito"] for b in blocos]
    assert not any(letras[i - 2] == letras[i - 1] == letras[i]
                   for i in range(2, len(letras)))
    print(f"3. relaxamento: OK — entregue na tentativa 2, "
          f"7 subtipos, gabarito {contagem}")


# ---------------------------------------------------------- caso 4
def teste_quantidade_incompleta():
    """IA gera 6 de 10 na 1a chamada: completa so as 4 que faltam."""
    estado = {"primeira": True}

    def fake(prompt):
        qtd = _quantidade_no_prompt(prompt)
        if estado["primeira"]:
            estado["primeira"] = False
            qtd = 6
        subtipos = [POOL[i % 12] for i in range(qtd)]
        return "\n\n".join(
            _texto_questao(i + 1, s) for i, s in enumerate(subtipos))

    client = _fazer_fake(fake)
    blocos, contagem, subtipos, info = _gerar_com(
        client, materia="Matemática", nivel="Médio",
        tema="Funções", quantidade=10, adaptada=False)
    assert len(blocos) == 10, f"esperava 10, veio {len(blocos)}"
    print(f"4. quantidade incompleta: OK — completou para 10 questoes "
          f"({client.chamadas} chamadas)")


# ---------------------------------------------------------- caso 5
def teste_gabarito_todo_b():
    """Gabarito todo em B -> equilibrado, sem tripla."""
    def fake(prompt):
        qtd = _quantidade_no_prompt(prompt)
        subtipos = [POOL[i % 12] for i in range(qtd)]
        return "\n\n".join(
            _texto_questao(i + 1, s, gabarito="B")
            for i, s in enumerate(subtipos))

    client = _fazer_fake(fake)
    blocos, contagem, subtipos, info = _gerar_com(
        client, materia="Português", nivel="Médio",
        tema="Figuras de Linguagem", quantidade=10, adaptada=False)
    letras = [b["gabarito"] for b in blocos]
    assert sorted(letras) == sorted("AABBCCDDEE"), f"gabarito: {letras}"
    assert not any(letras[i - 2] == letras[i - 1] == letras[i]
                   for i in range(2, len(letras)))
    print(f"5. gabarito todo em B: OK — equilibrado para {contagem}")


def teste_regras():
    assert app._regras_cobertura_relaxada(10, 1) == (10, 1)
    assert app._regras_cobertura_relaxada(10, 2) == (6, 2)
    assert app._piso_aceitacao_melhor(10) == (3, 3)
    assert app._piso_aceitacao_melhor(45) == (11, 8)
    print("0. regras de relaxamento: OK — 10q: t1=(10,1) t2=(6,2) "
          "piso=(3,3); 45q: piso=(11,8)")


if __name__ == "__main__":
    teste_regras()
    teste_caso_do_erick()
    teste_ia_teimosa()
    teste_relaxamento()
    teste_quantidade_incompleta()
    teste_gabarito_todo_b()
    print("\nTodos os testes das retentativas passaram.")
