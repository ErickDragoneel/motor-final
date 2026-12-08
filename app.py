"""Banco de Provas Brasil - app principal (FastAPI).

Versao atualizada (dez/2026):
- Limite de 60 questoes em todas as plataformas, geradas em lotes de 10.
- Validacao da quantidade: nunca entrega prova parcial em silencio.
- Gabarito variado e equilibrado, no maximo 2 respostas seguidas iguais.
- Questoes restritas a materia e ao tema digitado.
- Rota /logo.png (a logo existe no projeto, mas nao era servida).
- Pagina 404 em HTML, com link para a inicial.
- Chave da OpenAI SOMENTE por variavel de ambiente (OPENAI_API_KEY).
  Nunca escreva a chave neste arquivo.
"""
import os
import re
import random
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse
from openai import OpenAI

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=True)
load_dotenv(override=True)

MAX_QUESTOES = 60
TAMANHO_LOTE = 10
LETRAS = ["A", "B", "C", "D", "E"]

app = FastAPI(title="Banco de Provas Brasil")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _get_client():
    """Cria o cliente OpenAI so quando for gerar (a inicial abre sem chave)."""
    chave = os.getenv("OPENAI_API_KEY")
    if not chave:
        raise RuntimeError(
            "OPENAI_API_KEY nao configurada. "
            "Defina a variavel de ambiente OPENAI_API_KEY no Render "
            "(ou num arquivo .env local, que nunca deve ir para o Git)."
        )
    return OpenAI(api_key=chave)


# ---------------------------------------------------------------- rotas de paginas
@app.get("/")
def home():
    return FileResponse(BASE_DIR / "index.html")


@app.get("/gerador")
def pagina_gerador():
    return FileResponse(BASE_DIR / "professor.html")


@app.get("/professor")
def pagina_professor():
    return FileResponse(BASE_DIR / "professor.html")


@app.get("/aluno")
def pagina_aluno():
    return FileResponse(BASE_DIR / "aluno.html")


@app.get("/concurso")
def pagina_concurso():
    return FileResponse(BASE_DIR / "concurso.html")


@app.get("/basecurricular")
def pagina_base():
    return FileResponse(BASE_DIR / "basecurricular.html")


@app.get("/logo.png")
def logo():
    # O arquivo se chama logo.png, mas o conteudo e JPEG (1600x1600).
    # Servir com o tipo certo faz a logo aparecer no topo da inicial.
    return FileResponse(BASE_DIR / "logo.png", media_type="image/jpeg")


@app.get("/favicon.ico")
def favicon():
    return FileResponse(BASE_DIR / "logo.png", media_type="image/jpeg")


@app.get("/robots.txt")
def robots():
    return PlainTextResponse(
        "User-agent: *\nAllow: /\n"
        "Sitemap: https://www.bancodeprovasbrasil.com.br/sitemap.xml"
    )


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


@app.exception_handler(404)
async def pagina_nao_encontrada(request: Request, exc):
    html = """<!DOCTYPE html><html lang="pt-BR"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Pagina nao encontrada - Banco de Provas Brasil</title>
<style>body{font-family:Arial,sans-serif;background:#f6f7f9;color:#222;text-align:center;padding:60px 20px}
h1{font-size:64px;color:#2563eb} p{color:#555;margin:12px 0 24px}
a{display:inline-block;background:#2563eb;color:#fff;text-decoration:none;font-weight:bold;padding:14px 28px;border-radius:10px}</style>
</head><body><h1>404</h1><h2>Pagina nao encontrada</h2>
<p>Essa pagina nao existe ou foi movida. Volte para a inicial e gere sua prova por la.</p>
<a href="/">Voltar para a inicial</a></body></html>"""
    return HTMLResponse(content=html, status_code=404)


@app.get("/download_prova")
def download_prova():
    caminho = BASE_DIR / "prova_final.txt"
    if caminho.exists():
        return FileResponse(caminho, filename="PROVA_PRONTA_EDITAR.txt")
    return PlainTextResponse("Gere uma prova primeiro!")


# ------------------------------------------------------- geracao (lotes de 10)
def _montar_prompt(materia, nivel, tema, inicio, fim, adaptada, seed):
    quantidade = fim - inicio + 1
    if adaptada:
        instrucao = (
            "MODO PROVA ADAPTADA / LEVE: TEXTO CURTO de 3-4 linhas, "
            "40-60 palavras, frases curtas e simples."
        )
    else:
        instrucao = (
            "MODO PROVA NORMAL: TEXTO BASE de 8-10 linhas, "
            "100-130 palavras, rico para interpretacao."
        )
    if tema and tema.strip():
        regra_tema = (
            f"TEMA OBRIGATORIO: {tema.strip()}. "
            "TODAS as questoes devem ser SOMENTE sobre esse tema, dentro "
            f"da materia {materia}. Nao inclua questao de outra materia "
            "nem de outro tema (por exemplo, numa prova de Matematica "
            "nao pode aparecer questao de Fisica ou Quimica)."
        )
    else:
        regra_tema = (
            "SEM TEMA INFORMADO: use o tema mais cobrado da BNCC para "
            f"essa materia ({materia}) e essa turma ({nivel})."
        )
    return f"""
Voce e um professor especialista brasileiro, mestre em elaboracao
de provas, com portugues do Brasil e acentuacao perfeita.

Crie EXATAMENTE {quantidade} questoes INEDITAS, numeradas de {inicio} a {fim}.
TURMA: {nivel} - MATERIA: {materia} - SEED: {seed}
{regra_tema}
{instrucao}

REGRAS OBRIGATORIAS - nao quebre nenhuma:
1. Cada questao tem: TEXTO BASE, PERGUNTA, e EXATAMENTE 5 alternativas
   A) B) C) D) E), uma por linha, com apenas 1 correta.
2. Logo apos as alternativas de cada questao, escreva uma linha
   exatamente assim: GABARITO: <letra>
3. GABARITO VARIADO E EQUILIBRADO entre A, B, C, D e E. Nunca deixe
   3 respostas seguidas com a mesma letra: no maximo 2 seguidas iguais.
   Distribua as letras certas por todo o lote.
4. Todas as questoes sao SOMENTE da materia e do tema acima.
5. Nao escreva "GABARITO GERAL" nem gabarito no meio da prova:
   o gabarito de cada questao vai na linha GABARITO: logo apos ela.
6. Escreva no formato exato abaixo, sem texto antes da QUESTAO {inicio}:

QUESTAO {inicio}
TEXTO BASE: ...
PERGUNTA: ...
A) ...
B) ...
C) ...
D) ...
E) ...
GABARITO: ...
"""


def _extrair_blocos(texto):
    """Divide a resposta da IA em blocos, um por questao."""
    partes = re.split(r"(?im)^\s*\*?\*?QUEST[ÃA]O\s+(\d+)\*?\*?\s*$", texto)
    # re.split com grupo devolve: [antes, num, bloco, num, bloco, ...]
    blocos = []
    for i in range(1, len(partes) - 1, 2):
        try:
            numero = int(partes[i])
        except ValueError:
            continue
        blocos.append({"numero_original": numero, "texto": partes[i + 1].strip()})
    return blocos


def _gabarito_do_bloco(bloco):
    letras = re.findall(r"(?im)GABARITO\s*:\s*([A-E])\b", bloco)
    return letras[-1].upper() if letras else None


def _tem_alternativas_validas(bloco):
    encontradas = re.findall(r"(?im)^\s*([A-E])\)\s+\S", bloco)
    return sorted(set(encontradas)) == ["A", "B", "C", "D", "E"]


def _trocar_gabarito(bloco, letra_antiga, letra_nova):
    """Troca a alternativa correta de uma questao (embaralha A-E).

    Troca o conteudo das opcoes letra_antiga e letra_nova e atualiza
    a linha GABARITO:. A questao continua correta, so muda a letra.
    """
    linhas = bloco.split("\n")
    conteudo = {}
    for idx, linha in enumerate(linhas):
        m = re.match(r"^(\s*)([A-E])\)\s*(.*)$", linha)
        if m:
            conteudo[m.group(2)] = (idx, m.group(1), m.group(3))
    if letra_antiga not in conteudo or letra_nova not in conteudo:
        return None
    idx_a, esp_a, txt_a = conteudo[letra_antiga]
    idx_b, esp_b, txt_b = conteudo[letra_nova]
    linhas[idx_a] = f"{esp_a}{letra_antiga}) {txt_b}"
    linhas[idx_b] = f"{esp_b}{letra_nova}) {txt_a}"
    texto = "\n".join(linhas)
    texto = re.sub(
        r"(?im)GABARITO\s*:\s*[A-E]\b",
        f"GABARITO: {letra_nova}",
        texto,
        count=1,
    )
    return texto


def _corrigir_sequencias(blocos):
    """Garante no maximo 2 respostas seguidas com a mesma letra."""
    for i in range(2, len(blocos)):
        a, b, c = blocos[i - 2]["gabarito"], blocos[i - 1]["gabarito"], blocos[i]["gabarito"]
        if a == b == c:
            # Troca a correta da questao atual por outra letra (nao igual a anterior).
            for nova in LETRAS:
                if nova != b:
                    novo = _trocar_gabarito(blocos[i]["texto"], c, nova)
                    if novo is not None:
                        blocos[i]["texto"] = novo
                        blocos[i]["gabarito"] = nova
                        break
    return blocos


def _gerar_lote(client, materia, nivel, tema, inicio, fim, adaptada):
    seed = random.randint(1000, 999999)
    prompt = _montar_prompt(materia, nivel, tema, inicio, fim, adaptada, seed)
    r = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=4000,
    )
    texto = r.choices[0].message.content or ""
    validos = []
    for bloco in _extrair_blocos(texto):
        gabarito = _gabarito_do_bloco(bloco["texto"])
        if gabarito and _tem_alternativas_validas(bloco["texto"]):
            validos.append({"texto": bloco["texto"], "gabarito": gabarito})
    return validos


def _gerar_prova_completa(materia, nivel, tema, quantidade, adaptada):
    """Gera em lotes de 10 e valida a contagem. Nunca devolve parcial em silencio."""
    client = _get_client()
    coletados = []
    inicio = 1
    while inicio <= quantidade:
        fim = min(inicio + TAMANHO_LOTE - 1, quantidade)
        lote = _gerar_lote(client, materia, nivel, tema, inicio, fim, adaptada)
        if not lote:
            # Uma segunda tentativa para o mesmo lote, com outro seed.
            lote = _gerar_lote(client, materia, nivel, tema, inicio, fim, adaptada)
        coletados.extend(lote)
        inicio = fim + 1

    # Tentativa de completar o que faltou (uma vez, so o restante).
    if len(coletados) < quantidade:
        faltam = quantidade - len(coletados)
        inicio = len(coletados) + 1
        fim = inicio + faltam - 1
        lote = _gerar_lote(client, materia, nivel, tema, inicio, fim, adaptada)
        coletados.extend(lote)

    if len(coletados) < quantidade:
        raise RuntimeError(
            f"A IA gerou apenas {len(coletados)} de {quantidade} questoes "
            f"de {materia}. Nenhuma prova parcial foi entregue. "
            "Tente novamente, com um tema mais especifico ou menos questoes."
        )
    coletados = coletados[:quantidade]
    coletados = _corrigir_sequencias(coletados)

    partes_aluno = []
    gabarito_final = []
    for i, item in enumerate(coletados, start=1):
        texto = item["texto"]
        # Prova do aluno: sem a linha GABARITO: de cada questao.
        sem_gabarito = re.sub(
            r"(?im)^\s*GABARITO\s*:\s*[A-E]\b.*$", "", texto
        ).strip()
        partes_aluno.append(f"QUESTAO {i}\n{sem_gabarito}")
        gabarito_final.append(f"{i} - {item['gabarito']}")

    prova_aluno = "\n\n".join(partes_aluno)
    gabarito_texto = "\n".join(gabarito_final)
    prova_completa = (
        f"{prova_aluno}\n\n"
        "GABARITO (SO PARA O PROFESSOR)\n"
        f"{gabarito_texto}\n"
    )
    return prova_completa, gabarito_texto


@app.get("/gerar_prova")
def gerar_prova(
    materia: str,
    nivel: str = "Médio",
    tema: str = "",
    quantidade: int = 5,
    adaptada: str = "nao",
):
    try:
        if quantidade < 1:
            quantidade = 1
        if quantidade > MAX_QUESTOES:
            quantidade = MAX_QUESTOES
        eh_adaptada = adaptada.lower() in ["sim", "s", "true", "1", "leve"]
        prova_final, _gabarito = _gerar_prova_completa(
            materia, nivel, tema, quantidade, eh_adaptada
        )
        with open(BASE_DIR / "prova_final.txt", "w", encoding="utf-8") as f:
            f.write(prova_final)
        return {"prova": prova_final}
    except Exception as e:
        return {"erro": str(e), "prova": ""}


@app.get("/gerar_aluno")
def gerar_aluno(materia: str, quantidade: int = 10, nivel: str = "Médio"):
    try:
        if quantidade < 1:
            quantidade = 1
        if quantidade > MAX_QUESTOES:
            quantidade = MAX_QUESTOES
        prova_final, _gabarito = _gerar_prova_completa(
            materia, nivel, "", quantidade, False
        )
        with open(BASE_DIR / "prova_final.txt", "w", encoding="utf-8") as f:
            f.write(prova_final)
        return {"prova": prova_final}
    except Exception as e:
        return {"erro": str(e), "prova": ""}


@app.get("/gerar_concurso")
def gerar_concurso(materia: str, quantidade: int = 20, banca: str = "CESPE"):
    try:
        if quantidade < 1:
            quantidade = 1
        if quantidade > MAX_QUESTOES:
            quantidade = MAX_QUESTOES
        prova_final, _gabarito = _gerar_prova_completa(
            materia, "Concurso", banca, quantidade, False
        )
        with open(BASE_DIR / "prova_final.txt", "w", encoding="utf-8") as f:
            f.write(prova_final)
        return {"prova": prova_final}
    except Exception as e:
        return {"erro": str(e), "prova": ""}
