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

@app.get("/gerador")
def pagina_gerador(): return FileResponse("professor.html")

@app.get("/professor")
def pagina_professor(): return FileResponse("professor.html")

@app.get("/aluno")
def pagina_aluno(): return FileResponse("aluno.html")

@app.get("/concurso")
def pagina_concurso(): return FileResponse("concurso.html")

@app.get("/basecurricular")
def pagina_base(): return FileResponse("basecurricular.html")

@app.get("/robots.txt")
def robots():
    return PlainTextResponse("User-agent: *\nAllow: /\nSitemap: https://www.bancodeprovasbrasil.com.br/sitemap.xml")

@app.get("/sitemap.xml")
def sitemap():
    xml = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
<url><loc>https://www.bancodeprovasbrasil.com.br/</loc><priority>1.0</priority></url>
<url><loc>https://www.bancodeprovasbrasil.com.br/gerador</loc><priority>0.9</priority></url>
<url><loc>https://www.bancodeprovasbrasil.com.br/professor</loc><priority>0.9</priority></url>
<url><loc>https://www.bancodeprovasbrasil.com.br/aluno</loc><priority>0.8</priority></url>
<url><loc>https://www.bancodeprovasbrasil.com.br/concurso</loc><priority>0.8</priority></url>
</urlset>"""
    return PlainTextResponse(xml, media_type="application/xml")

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
            instrucao = "MODO PROVA ADAPTADA / LEVE: TEXTO CURTO 3-4 linhas, 40-60 palavras, frases curtas."
        else:
            instrucao = "MODO PROVA NORMAL: TEXTO GRANDE 8-10 linhas, 100-130 palavras, rico para interpretação."

        prompt = f"""
        Professor Rede Estadual Paraíba - BNCC.
        Crie {quantidade} questões INÉDITAS.
        TURMA: {nivel} - MATÉRIA: {materia} - TEMA: {tema} - SEED: {seed}
        {instrucao}
        FORMATO: ESCOLA, ALUNO, TURMA, QUESTÃO 1 com TEXTO BASE, PERGUNTA, A) B) C) D) E), GABARITO NO FINAL.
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