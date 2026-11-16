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
    """

    prompt_usuario = f"""
    Crie {qtd_textos} textos base para prova de {materia} sobre {tema}, nível {nivel}.
    TIPO: {tipo}
    FORMATO:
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