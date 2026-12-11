"""Teste do nivel das questoes da v4 (11/12/2026, sem criar v5).

Relato do Brian (Bita), testador: as provas do ENEM geradas estavam
muito faceis, nivel 2o ano do Ensino Medio, questoes pequenas e com
a resposta dentro da propria questao. O ENEM real tem textos longos
e exige interpretacao.

Medicao no banco real (banco_enem.json, 2.538 questoes 2009-2023):
enunciado+pergunta tem media 105 palavras / 684 caracteres, mediana
100 palavras / 645 caracteres; Linguagens: media 149 palavras /
938 caracteres (p90: 190 palavras). O prompt antigo pedia TEXTO BASE
de 100-130 palavras e nao tinha escolha de dificuldade: `nivel` era
a TURMA, nao a dificuldade.

Correcao testada aqui, sem chave real (IA simulada):
- ENEM: texto base de 150-250 palavras, 7 dificeis / 3 medias por
  lote de 10, nenhuma facil, regra anti-resposta-explicita.
- Professor: dificuldade escolhida (Facil 40-70 palavras, Media
  90-140, Dificil 180-280 palavras, nivel Machado de Assis/ENEM).
- max_tokens por lote subiu (4000 -> 12000 no ENEM/Dificil, 8000
  nos demais), porque 10 textos longos nao cabiam no limite antigo.

    python3 teste_nivel_v4.py
"""

import re
import statistics
import sys

import app

FRASE_LONGA = (
    "Na obra de Machado de Assis, a ironia nao e um simples recurso "
    "de estilo, mas um modo de olhar o mundo: o narrador finge "
    "concordar com as aparencias sociais para, logo depois, revelar "
    "o calculo, a vaidade e o interesse que se escondem por tras "
    "delas. Em Dom Casmurro, Bentinho conta a propria historia como "
    "quem procura a verdade, mas cada lembranca vem carregada de "
    "suspeita, de ciume e de uma memoria que se contradiz. O leitor, "
    "entao, precisa decidir o que acreditar, porque o texto nao "
    "entrega a resposta pronta: ele distribui indicios, silencia "
    "detalhes e deixa que a interpretacao faca o trabalho que a "
    "frase sozinha nao faz. Essa e a marca do romance realista, que "
    "troca a certeza do enredo pela duvida sobre quem conta e por "
    "que conta. Assim, compreender Machado exige mais do que "
    "reconhecer figuras de linguagem: exige perceber a tensao entre "
    "o que se diz e o que se quer dizer, entre a versao oficial dos "
    "fatos e a versao que o narrador, sem perceber, deixa escapar "
    "nas entrelinhas de cada capitulo da sua propria vida."
)
assert 150 <= len(FRASE_LONGA.split()) <= 250, len(FRASE_LONGA.split())

FRASE_CURTA = (
    "O texto conta a historia de um menino que planta uma arvore na "
    "escola e cuida dela todos os dias, regando, limpando o canteiro "
    "e protegendo a muda do sol forte, ate ela crescer, dar sombra "
    "e frutos para toda a turma no recreio."
)
assert 40 <= len(FRASE_CURTA.split()) <= 70, len(FRASE_CURTA.split())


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


def _questao(numero, subtipo, gabarito, texto_base, dificuldade):
    letras = ["A", "B", "C", "D", "E"]
    alts = {
        "A": "a ironia revela o interesse por tras das aparencias.",
        "B": "o narrador e totalmente confiavel em tudo o que conta.",
        "C": "a memoria de Bentinho e exata e sem contradicoes.",
        "D": "o romance realista entrega a verdade pronta ao leitor.",
        "E": "as figuras de linguagem sao o unico tema do romance.",
    }
    linhas = [
        f"QUESTAO {numero}",
        f"SUBTIPO: {subtipo}",
        f"DIFICULDADE: {dificuldade}",
        f"TEXTO BASE: {texto_base}",
        "PERGUNTA: Segundo o texto, qual e a funcao da ironia na obra de Machado de Assis?",
    ]
    for letra in letras:
        linhas.append(f"{letra}) {alts[letra]}")
    linhas.append(f"GABARITO: {gabarito}")
    return "\n".join(linhas) + "\n"


def _fake_por_modo(prompt):
    """IA simulada que OBEDECE o tamanho pedido no prompt."""
    m = re.search(r"numeradas de (\d+) a (\d+)", prompt)
    inicio, fim = (int(m.group(1)), int(m.group(2))) if m else (1, 10)
    if "MODO ENEM" in prompt:
        base, dif = FRASE_LONGA, "Dificil"
    elif "MODO DIFICIL" in prompt:
        base, dif = FRASE_LONGA, "Dificil"
    elif "MODO FACIL" in prompt:
        base, dif = FRASE_CURTA, "Facil"
    else:
        base, dif = FRASE_LONGA, "Media"
    letras = ["A", "B", "C", "D", "E"]
    subtipos = [f"subtipo-{i:02d}" for i in range(1, 31)]
    out = []
    for n in range(inicio, fim + 1):
        # gabarito equilibrado: gira as letras
        gab = letras[(n - 1) % 5]
        out.append(_questao(n, subtipos[(n - 1) % len(subtipos)], gab,
                            base, dif))
    return "\n".join(out)


def _palavras_texto_base(bloco):
    m = re.search(r"(?im)^TEXTO BASE:\s*(.*?)(?=^PERGUNTA:)",
                  bloco["texto"], re.S)
    return len(m.group(1).split()) if m else 0


def _gerar(modo_kwargs):
    client = FakeClient(_fake_por_modo)
    blocos, contagem, subtipos, info = app._gerar_blocos_com_retentativas(
        client, "Língua Portuguesa", "3º Ano - Ensino Médio",
        "Machado de Assis", 10, False, on_progress=None, **modo_kwargs)
    return blocos, contagem


def teste_prompt_enem():
    p = app._montar_prompt("Língua Portuguesa", "ENEM", "Machado de Assis",
                           1, 10, False, 123, total_questoes=45)
    for trecho in ("MODO ENEM", "150 a 250 palavras", "NENHUMA FACIL",
                   "ANTI-RESPOSTA-EXPLICITA", "DOIS\ntextos"):
        assert trecho.replace("\n", " ") in p.replace("\n", " ") or trecho in p, trecho
    print("OK prompt ENEM: texto 150-250 palavras, 7 dificeis/3 medias, "
          "nenhuma facil, anti-resposta-explicita, 2 textos")


def teste_prompt_dificuldades():
    p_f = app._montar_prompt("Língua Portuguesa", "3º Ano - Ensino Médio",
                             "Machado de Assis", 1, 10, False, 123,
                             dificuldade="facil")
    assert "MODO FACIL" in p_f and "40 a 70 palavras" in p_f
    assert "TODAS as questoes deste lote sao FACEIS" in p_f
    p_d = app._montar_prompt("Língua Portuguesa", "3º Ano - Ensino Médio",
                             "Machado de Assis", 1, 10, False, 123,
                             dificuldade="dificil")
    assert "MODO DIFICIL" in p_d and "180 a 280" in p_d
    assert "Machado de Assis" in p_d
    assert "TODAS as questoes deste lote sao DIFICEIS" in p_d
    p_m = app._montar_prompt("Língua Portuguesa", "3º Ano - Ensino Médio",
                             "Machado de Assis", 1, 10, False, 123)
    assert "3 FACEIS, 4 MEDIAS e 3 DIFICEIS" in p_m  # sem escolha: mistura
    print("OK prompts Facil/Media/Dificil/Mista: tamanhos e rotulos certos")


def teste_enem_10_questoes():
    blocos, contagem = _gerar({"dificuldade": "enem"})
    assert len(blocos) == 10, len(blocos)
    palavras = [_palavras_texto_base(b) for b in blocos]
    mediana = statistics.median(palavras)
    assert mediana >= 150, palavras
    assert all(not app._resposta_explicita_no_texto(b["texto"])
               for b in blocos), "resposta explicita no texto!"
    assert all(b["dificuldade"] == "Dificil" for b in blocos)
    # contagem vem como string "A:2 B:2 C:2 D:2 E:2"
    vals = sorted(int(v) for _, v in
                  (item.split(":") for item in str(contagem).split()))
    assert vals == [2, 2, 2, 2, 2], contagem
    letras = [b["gabarito"] for b in blocos]
    assert not any(letras[i - 2] == letras[i - 1] == letras[i]
                   for i in range(2, len(letras)))
    print(f"OK ENEM 10q simulado: mediana do texto base {mediana:.0f} "
          f"palavras (real ENEM: mediana 100, Linguagens 152), "
          f"gabarito {contagem}, sem resposta explicita")


def teste_professor_dificil_e_facil():
    blocos, _ = _gerar({"dificuldade": "dificil"})
    palavras = [_palavras_texto_base(b) for b in blocos]
    assert statistics.median(palavras) >= 180, palavras
    assert all(b["dificuldade"] == "Dificil" for b in blocos)
    blocos_f, _ = _gerar({"dificuldade": "facil"})
    palavras_f = [_palavras_texto_base(b) for b in blocos_f]
    assert statistics.median(palavras_f) <= 70, palavras_f
    assert all(b["dificuldade"] == "Facil" for b in blocos_f)
    print(f"OK Professor Dificil: mediana {statistics.median(palavras):.0f} "
          f"palavras; Facil: mediana {statistics.median(palavras_f):.0f} "
          f"palavras (curta e pratica, como pedido)")


def teste_checar_resposta_explicita():
    ruim = (
        "QUESTAO 1\nSUBTIPO: ironia\nDIFICULDADE: Dificil\n"
        "TEXTO BASE: A ironia revela o interesse por tras das aparencias "
        "e mostra a vaidade dos personagens em cada cena do romance.\n"
        "PERGUNTA: O que a ironia revela?\n"
        "A) a ironia revela o interesse por tras das aparencias\n"
        "B) outra coisa\nC) outra coisa\nD) outra coisa\nE) outra coisa\n"
        "GABARITO: A\n")
    assert app._resposta_explicita_no_texto(ruim) is True
    bom = _questao(1, "ironia", "A", FRASE_LONGA, "Dificil")
    assert app._resposta_explicita_no_texto(bom) is False
    print("OK checagem anti-resposta-explicita: detecta a copiada, "
          "libera a que exige interpretacao")


if __name__ == "__main__":
    teste_prompt_enem()
    teste_prompt_dificuldades()
    teste_enem_10_questoes()
    teste_professor_dificil_e_facil()
    teste_checar_resposta_explicita()
    print("\nTODOS OS TESTES DE NIVEL PASSARAM (IA simulada, sem chave real).")
