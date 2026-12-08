"""Gerador auxiliar de perguntas (nao e usado pelo app.py principal).

ATENCAO: a chave da OpenAI NAO pode ficar escrita neste arquivo.
Use a variavel de ambiente OPENAI_API_KEY (no Render ou num .env local).
A chave antiga, que estava escrita aqui, precisa ser REVOGADA no painel
da OpenAI, porque ela ja circulou em codigo.
"""
import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(override=True)


def _get_client():
    chave = os.getenv("OPENAI_API_KEY")
    if not chave:
        raise RuntimeError("OPENAI_API_KEY nao configurada.")
    return OpenAI(api_key=chave)


def gerar_perguntas_ia(materia, nivel, tema, dificuldade, quantidade):
    try:
        if quantidade < 1:
            quantidade = 1
        if quantidade > 60:
            quantidade = 60
        prompt = f"""
Crie {quantidade} questoes de {materia} para nivel {nivel}.

Tema: {tema if tema else "o mais cobrado da BNCC para essa materia e turma"}
Dificuldade: {dificuldade}

REGRAS OBRIGATORIAS:
- Todas as questoes sao SOMENTE da materia e do tema acima.
- Cada questao tem EXATAMENTE 5 alternativas A) B) C) D) E), com 1 correta.
- Gabarito variado e equilibrado entre A, B, C, D e E: no maximo
  2 respostas seguidas com a mesma letra, nunca 3 seguidas iguais.

Formato:
1. Pergunta
A) ...
B) ...
C) ...
D) ...
E) ...

Resposta correta: A/B/C/D/E
"""

        client = _get_client()
        resposta = client.responses.create(
            model="gpt-4o-mini",
            input=f"Voce e um professor especialista.\n{prompt}",
            temperature=0.7,
        )

        texto = resposta.output[0].content[0].text

        linhas = texto.split("\n")
        gabarito = []
        perguntas = []

        for linha in linhas:
            if "Resposta correta" in linha:
                letra = linha.split(":")[-1].strip()
                gabarito.append(letra)
            else:
                perguntas.append(linha)

        return "\n".join(perguntas), gabarito

    except Exception as e:
        return f"Erro: {str(e)}", []
