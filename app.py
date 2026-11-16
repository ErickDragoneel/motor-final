from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from openai import OpenAI
import os, random
from dotenv import load_dotenv

load_dotenv(override=True)
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
app = FastAPI(title="Banco de Provas - Estadual")

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.get("/")
def home(): return FileResponse("index.html")

# TODAS AS PÁGINAS DO SITE APONTAM PRO FRONTEND
@app.get("/gerador")
def pagina_gerador(): return FileResponse("index.html")

@app.get("/professor")
def pagina_professor(): return FileResponse("professor.html")

@app.get("/aluno")
def pagina_aluno(): return FileResponse("aluno.html")

@app.get("/concurso")
def pagina_concurso(): return FileResponse("concurso.html")

@app.get("/download_prova")
def download_prova():
    if os.path.exists("prova_final.txt"):
        return FileResponse("prova_final.txt", filename="PROVA_PRONTA_EDITAR.txt")
    return PlainTextResponse("Gere uma prova primeiro!")

@app.get("/gerar_prova")
def gerar_prova(materia: str, nivel: str = "Médio", tema: str = "", quantidade: int = 5, adaptada: str = "nao"):
    try:
        if quantidade < 1: quantidade = 1
        if quantidade > 10: quantidade = 10
        seed = random.randint(1000, 999999)
        eh_adaptada = adaptada.lower() in ["sim", "s", "true", "1", "leve"]

        if eh_adaptada:
            instrucao = """
            MODO PROVA ADAPTADA / LEVE (INCLUSÃO - TDAH, AUTISMO):
            - TEXTO BASE: CURTO, 3 a 4 linhas, 40 a 60 palavras, frases curtas, palavras simples.
            - PERGUNTA: Curta e objetiva.
            - ALTERNATIVAS: Curtas e claras.
            """
        else:
            instrucao = """
            MODO PROVA NORMAL / COMPLETA:
            - TEXTO BASE: GRANDE, 8 a 10 linhas, 100 a 130 palavras, rico para interpretação.
            - PERGUNTA: Exige interpretação.
            - ALTERNATIVAS: Elaboradas.
            """

        prompt = f"""
        Professor Rede Estadual Paraíba - BNCC.
        Crie {quantidade} questões INÉDITAS.
        TURMA: {nivel}
        MATÉRIA: {materia}
        TEMA: {tema}
        SEED: {seed}
        {instrucao}
        FORMATO:
        ESCOLA: ___________________________________  ALUNO(A): ___________________________________
        TURMA: {nivel}  DATA: ___/___/___  MATÉRIA: {materia}  TEMA: {tema}

        QUESTÃO 1
        TEXTO BASE: ...
        PERGUNTA: ...
        A) ...
        B) ...
        C) ...
        D) ...
        E) ...

        ... até QUESTÃO {quantidade}

        GABARITO PARA O PROFESSOR - NÃO ENTREGAR AO ALUNO
        1 - X
        2 - X
        """

        r = client.chat.completions.create(model="gpt-4o-mini", messages=[{"role": "user", "content": prompt}], temperature=0.9, max_tokens=4000)
        prova_final = r.choices[0].message.content

        with open("prova_final.txt", "w", encoding="utf-8") as f:
            f.write(prova_final)

        return {"prova": prova_final}

    except Exception as e:
        return {"erro": str(e), "prova": ""}

@app.get("/gerar_aluno")
def gerar_aluno(materia: str, quantidade: int = 10, nivel: str = "Médio"):
    if quantidade > 60: quantidade = 60
    return gerar_prova(materia=materia, nivel=nivel, tema="", quantidade=quantidade)

@app.get("/gerar_concurso")
def gerar_concurso(materia: str, quantidade: int = 20, banca: str = "CESPE"):
    if quantidade > 60: quantidade = 60
    return gerar_prova(materia=materia, nivel="Concurso", tema=banca, quantidade=quantidade)