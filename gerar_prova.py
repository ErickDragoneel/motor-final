import os
import re
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def gerar_prova(materia, tema, nivel="médio", tipo="Prova Normal (texto grande)", qtd_textos=1):
    prompt_sistema = """
    Você é um professor especialista brasileiro, mestre em elaboração de provas.
    REGRA: PORTUGUÊS DO BRASIL com ACENTUAÇÃO PERFEITA, sempre.
    REGRAS DE GABARITO: 5 alternativas A-E por questão, gabarito
    EQUILIBRADO entre A, B, C, D e E (em 10 questões, 2 de cada; em 12,
    2-3 de cada; em 60, cerca de 12 de cada), no máximo 2 respostas
    seguidas com a mesma letra, nunca 3 seguidas iguais, nunca A,A,A,B,B,B.
    REGRA DE COBERTURA: cada questão de UM subtipo DIFERENTE do tema.
    Em provas de até 12 questões, NUNCA repita o mesmo subtipo; em
    provas maiores, no máximo 2 com o mesmo subtipo. Para Figuras de
    Linguagem, cubra comparação, metáfora, personificação, ironia,
    antítese, zeugma, hipérbole, eufemismo, paradoxo, sinestesia,
    metonímia, aliteração, anáfora, pleonasmo, etc.
    Escreva em cada questão uma linha "SUBTIPO: <nome>".
    REGRA DE TEMA: todas as questões são SOMENTE da matéria e do tema
    pedidos. Não inclua questão de outra matéria nem de outro tema.
    """

    prompt_usuario = f"""
    Crie {qtd_textos} textos base para prova de {materia} sobre {tema}, nível {nivel}.
    TIPO: {tipo}
    FORMATO:
    SUBTIPO: [um subtipo diferente por questão]
    TEXTO BASE X: [texto 8 a 12 linhas]
    QUESTÃO X: [pergunta]
    A) ...
    B) ...
    C) ...
    D) ...
    E) ...
    GABARITO: [letra]
    No final, GABARITO GERAL: 1-C, 2-A...
    REGRAS: SEMPRE 5 alternativas A-E, ACENTUAÇÃO PERFEITA.
    DIFICULDADE MODULADA: misture questoes faceis, medias e dificeis (cerca de 3 faceis, 4 medias e 3 dificeis a cada 10), com linha DIFICULDADE: Facil/Media/Dificil em cada questao. Questoes de interpretacao/aplicacao, nao so de localizar informacao no texto; a resposta NAO pode estar copiada do texto base. Varie os formatos e os tipos de questao (texto, tabela, grafico descrito em texto, situacao-problema). Gabarito equilibrado A-E, no maximo 2 seguidas iguais.
    Todas as questões são SOMENTE de {materia} e SOMENTE do tema {tema}.
    Gabarito equilibrado: em 10 questões, 2 de cada letra; em 12, 2-3 de cada; nunca 3 seguidas iguais, nunca A,A,A,B,B,B.
    Cobertura: cada questão de um subtipo DIFERENTE; até 12 questões, nunca repita o mesmo subtipo.
    """

    print(f"Testando IA - {tipo}...")
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": prompt_sistema},
            {"role": "user", "content": prompt_usuario}
        ],
        temperature=0.6,
        max_tokens=6000
    )

    conteudo = response.choices[0].message.content

    # PEGA GABARITO MESMO COM ** - CORRIGIDO
    gabaritos_encontrados = re.findall(r'\*?\*?GABARITO:?\*?\*?\s*([A-E])', conteudo, re.IGNORECASE)

    # Aviso (não corrige sozinho aqui): 3+ respostas seguidas iguais.
    for i in range(2, len(gabaritos_encontrados)):
        a, b, c = gabaritos_encontrados[i-2:i+1]
        if a.upper() == b.upper() == c.upper():
            print(f"AVISO: gabarito com 3 seguidas iguais na questão {i+1} ({a}). Revise antes de usar.")
            break

    prova_texto = conteudo
    if "GABARITO GERAL" in conteudo.upper():
        partes = re.split(r'GABARITO GERAL', conteudo, flags=re.IGNORECASE)
        prova_texto = partes[0]

    if gabaritos_encontrados:
        gabarito_texto = "\n".join([f"{i+1} - {g.upper()}" for i, g in enumerate(gabaritos_encontrados)])
    else:
        gabarito_texto = "Gabarito não encontrado"

    # REMOVE GABARITO DA PROVA DO ALUNO - AGORA PEGA **GABARITO:** TAMBÉM
    prova_para_aluno = re.sub(r'\*?\*?GABARITO:?\*?\*?\s*[A-E]', '', prova_texto, flags=re.IGNORECASE)
    prova_para_aluno = re.sub(r'\*?\*?GABARITO GERAL\*?\*?.*', '', prova_para_aluno, flags=re.IGNORECASE | re.DOTALL)
    prova_final_aluno = prova_para_aluno.strip()

    return prova_final_aluno, gabarito_texto, conteudo

if __name__ == "__main__":
    prova, gabarito, completo = gerar_prova("Português", "acentuação gráfica", "médio", "Prova Normal (texto grande)", 2)
    print("\n--- PROVA DO ALUNO (SEM GABARITO) ---\n")
    print(prova)
    print("\n--- GABARITO DO PROFESSOR (SÓ NO FINAL) ---\n")
    print(gabarito)
