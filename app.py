"""Banco de Provas Brasil - app principal (FastAPI).

Versao v4 (dez/2026) - prova interativa no site:
- ALUNO e CONCURSO respondem no site (A-E clicavel) e so veem o
  gabarito/resultado DEPOIS de clicar em "Entregar prova". O
  gabarito fica guardado no servidor (sessoes em memoria), nunca
  no HTML visivel antes da entrega.
- ENEM COMPLETO, sem separar por area: 1o dia (90 + Redacao),
  2o dia (90) e 2 dias (180 + Redacao). Cada prova gera um tema
  de redacao DIFERENTE, atual e importante para a sociedade.
- PROFESSOR: questoes mais dificeis, de interpretacao/aplicacao
  (a resposta NAO esta copiada do texto base), formatos variados
  (texto, tabela, grafico descrito, situacao-problema) e campo
  opcional CONTEXTO VISUAL para Matematica/Quimica/Biologia etc.
- Geracao de imagem real por IA e banco de questoes reais do
  ENEM/concurso ficam para a proxima fase (ver LEIA-ME-V4.md).
- ATUALIZACAO da v4 (08/12/2026, SEM criar v5): a Base Curricular
  foi RETIRADA do site - ficam so 3 plataformas (Aluno, Professor
  e Concurso). A plataforma de Universidade NAO foi criada: e um
  projeto muito amplo, para pensar depois. Redacao continua SO
  como proposta de tema, SEM correcao automatica.
- CONCURSO POR BANCA (atualizacao da v4): as questoes oficiais das
  bancas nao estao disponiveis para copiar, entao o prompt gera
  questoes NOVAS no estilo e na dificuldade da banca escolhida
  (PERFIS_BANCA), sem reproduzir nenhuma prova inteira.
- PROFESSOR (atualizacao da v4): dificuldade MODULADA - cada prova
  mistura questoes faceis, medias e dificeis, com linha
  DIFICULDADE: em cada questao - e mais variedade de tipos e
  formatos, para a prova nao ficar travada num so estilo.

Versao v3 (dez/2026) - modo ENEM correto (45 por area, 90 por dia):
- 1o dia: 45 Linguagens + 45 Humanas + Redacao (proposta, nao redacao pronta).
- 2o dia: 45 Matematica + 45 Natureza.
- Cada area e gerada em lotes de 10, com gabarito equilibrado e
  cobertura de subtipos proprios da area, e conferencia por area.
- Prova completa de 90 questoes leva varios minutos (9 lotes) e
  gasta mais creditos da OpenAI: a tela mostra o progresso por lote.

Versao v2 (dez/2026) - corrige o bug de cobertura e gabarito:
- Limite de 60 questoes em todas as plataformas, geradas em lotes de 10.
- Validacao da quantidade: nunca entrega prova parcial em silencio.
- COBERTURA DO TEMA (v2): cada questao trata de UM subtipo DIFERENTE
  do tema. Ex.: Figuras de Linguagem nao pode ser so comparacao,
  personificacao e metafora - tem de cobrir ironia, antitese, zeugma,
  hiperbole, eufemismo, paradoxo, sinestesia, metonimia, etc.
  A IA e obrigada a escrever uma linha "SUBTIPO: ..." em cada questao,
  o codigo confere os subtipos, tenta substituir as repetidas por
  subtipos que faltam e, se ainda assim nao cobrir o suficiente,
  devolve ERRO em vez de uma prova repetitiva.
- GABARITO DIVERSO E EQUILIBRADO (v2): distribuicao equilibrada entre
  A-E (em 10 questoes, 2 de cada; em 12, 2-3 de cada; em 60, ~12 de
  cada), NUNCA 3 seguidas iguais, NUNCA sequencia A,A,A,B,B,B.
  O codigo reembaralha as alternativas (a correta continua correta,
  so muda de letra) ate a distribuicao ficar equilibrada.
- CONFERENCIA VISIVEL (v2): a prova devolvida traz, no topo e no
  JSON (gabarito_contagem, subtipos), a contagem do gabarito e a
  lista de subtipos cobertos, para o professor conferir na hora.
- Questoes restritas a materia e ao tema digitado.
- Rota /logo.png (a logo existe no projeto, mas nao era servida).
- Pagina 404 em HTML, com link para a inicial.
- Chave da OpenAI SOMENTE por variavel de ambiente (OPENAI_API_KEY).
  Nunca escreva a chave neste arquivo.
"""
import os
import re
import random
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import (
    FileResponse,
    HTMLResponse,
    PlainTextResponse,
    StreamingResponse,
)
import json
import queue
import threading
import time
import uuid

from pydantic import BaseModel
from openai import OpenAI

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=True)
load_dotenv(override=True)

MAX_QUESTOES = 60
TAMANHO_LOTE = 10
LETRAS = ["A", "B", "C", "D", "E"]

# Subtipos conhecidos para os temas mais pedidos. A IA recebe esta lista
# no prompt e o codigo usa a mesma lista para conferir a cobertura.
FIGURAS_DE_LINGUAGEM = [
    "comparação", "metáfora", "personificação", "ironia", "antítese",
    "zeugma", "hipérbole", "eufemismo", "paradoxo", "sinestesia",
    "metonímia", "aliteração", "anáfora", "pleonasmo", "hipérbato",
    "gradação", "onomatopeia", "apóstrofe", "elipse", "silepse",
    "assíndeto", "polissíndeto",
]
# Apelidos que significam o mesmo subtipo (para nao contar 2x).
ALIAS_SUBTIPO = {
    "prosopopeia": "personificação",
    "prosopopéia": "personificação",
    "metafora": "metáfora",
    "comparacao": "comparação",
    "antitese": "antítese",
    "hiperbole": "hipérbole",
    "metonimia": "metonímia",
}

SUBTIPOS_POR_TEMA = {
    "figuras de linguagem": FIGURAS_DE_LINGUAGEM,
    "figura de linguagem": FIGURAS_DE_LINGUAGEM,
    "figuras de linguagens": FIGURAS_DE_LINGUAGEM,
}

# ------------------------------------------------------------------ ENEM (v3)
# Estrutura real do ENEM (Inep):
#   1o dia: 45 Linguagens e Codigos + 45 Ciencias Humanas + Redacao
#   2o dia: 45 Matematica + 45 Ciencias da Natureza
#   Total: 180 questoes + Redacao.
# Cada area tem 45 questoes. Para cobrir 45 questoes com no maximo
# 2 repeticoes por subtipo, cada area precisa de pelo menos 23
# subtipos diferentes - por isso as listas abaixo tem 25 itens.
SUBTIPOS_LINGUAGENS = [
    "interpretação de texto", "gramática", "figuras de linguagem",
    "variação linguística", "gêneros textuais", "coesão e coerência",
    "sintaxe", "semântica", "literatura brasileira", "literatura portuguesa",
    "poesia", "prosa e romance", "teatro e dramaturgia", "inglês - interpretação",
    "espanhol - interpretação", "artes visuais", "música",
    "cinema e fotografia", "educação física e esporte",
    "linguagem verbal e não verbal", "funções da linguagem",
    "morfologia", "ortografia e acentuação", "análise do discurso",
    "intertextualidade",
]
SUBTIPOS_HUMANAS = [
    "história do Brasil - colônia", "história do Brasil - império",
    "história do Brasil - república", "história geral - antiguidade",
    "história geral - idade média", "história geral - idade moderna",
    "história contemporânea", "segunda guerra mundial",
    "geografia física - clima e relevo", "geografia humana - população",
    "geografia econômica", "geopolítica", "meio ambiente",
    "urbanização", "globalização", "filosofia antiga",
    "filosofia moderna", "filosofia contemporânea", "ética e cidadania",
    "sociologia clássica", "sociologia contemporânea",
    "movimentos sociais", "cultura e identidade", "economia brasileira",
    "demografia",
]
SUBTIPOS_MATEMATICA = [
    "funções", "geometria plana", "geometria espacial",
    "geometria analítica", "trigonometria", "probabilidade",
    "estatística", "álgebra", "matemática financeira",
    "análise combinatória", "razão e proporção", "porcentagem",
    "equações", "inequações", "logaritmos", "progressões",
    "matrizes e determinantes", "números complexos",
    "cálculo de áreas e volumes", "gráficos e tabelas",
    "regra de três", "grandezas e medidas", "juros simples e compostos",
    "sistemas lineares", "lógica matemática",
]
SUBTIPOS_NATUREZA = [
    "mecânica - cinemática", "mecânica - dinâmica", "termologia",
    "eletricidade", "magnetismo", "óptica", "ondas", "hidrostática",
    "química orgânica", "química inorgânica", "físico-química",
    "estequiometria", "eletroquímica", "citologia", "genética",
    "ecologia", "evolução", "fisiologia humana", "botânica",
    "zoologia", "microbiologia", "bioquímica", "energia e meio ambiente",
    "astronomia", "física moderna",
]

ENEM_AREAS = {
    "linguagens": {
        "titulo": "Linguagens e Códigos",
        "materia": "Linguagens e Códigos",
        "tema": "Linguagens e Códigos (Português, Literatura, Inglês, Artes, Educação Física)",
        "subtipos": SUBTIPOS_LINGUAGENS,
    },
    "humanas": {
        "titulo": "Ciências Humanas",
        "materia": "Ciências Humanas",
        "tema": "Ciências Humanas (História, Geografia, Filosofia, Sociologia)",
        "subtipos": SUBTIPOS_HUMANAS,
    },
    "matematica": {
        "titulo": "Matemática",
        "materia": "Matemática",
        "tema": "Matemática (Álgebra, Geometria, Probabilidade, Estatística)",
        "subtipos": SUBTIPOS_MATEMATICA,
    },
    "natureza": {
        "titulo": "Ciências da Natureza",
        "materia": "Ciências da Natureza",
        "tema": "Ciências da Natureza (Física, Química, Biologia)",
        "subtipos": SUBTIPOS_NATUREZA,
    },
}

# modo -> (areas em ordem, incluir redacao, titulo)
ENEM_MODOS = {
    "dia1": (["linguagens", "humanas"], True, "ENEM — 1º Dia Completo"),
    "dia2": (["matematica", "natureza"], False, "ENEM — 2º Dia Completo"),
    "linguagens": (["linguagens"], False, "ENEM — Linguagens"),
    "humanas": (["humanas"], False, "ENEM — Ciências Humanas"),
    "matematica": (["matematica"], False, "ENEM — Matemática"),
    "natureza": (["natureza"], False, "ENEM — Ciências da Natureza"),
    "redacao": ([], True, "ENEM — Redação"),
    "completo": (["linguagens", "humanas", "matematica", "natureza"], True, "ENEM — Completo (2 Dias)"),
}
ENEM_QUESTOES_POR_AREA = 45

# --- PERFIS DAS BANCAS (atualizacao da v4) --------------------------
# As questoes oficiais das bancas NAO estao disponiveis para copiar
# (bancas privadas, sem API/banco aberto). Por isso o prompt gera
# questoes NOVAS, INEDITAS, no ESTILO e na DIFICULDADE da banca
# escolhida - sem reproduzir nenhuma prova inteira e sem copiar
# questoes oficiais. Dificuldade de concurso: nivel de concurso
# publico de verdade, nunca questao basica de escola.
PERFIS_BANCA = {
    "CESPE": (
        "CESPE / Cebraspe: questoes de JULGAMENTO, no estilo "
        "certo/errado adaptado para multipla escolha - cada alternativa "
        "e uma afirmacao que precisa ser julgada com rigor. Texto base "
        "longo e denso, com pegadinhas de interpretacao, excecoes da "
        "lei e detalhes que mudam o sentido. Dificuldade ALTA: cobre "
        "a letra da lei, a jurisprudencia e os detalhes que o candidato "
        "costuma errar. Distratores muito plausiveis."
    ),
    "FGV": (
        "FGV: texto base LONGO e denso (lei, edital, caso pratico ou "
        "texto de jornal), com interpretacao profunda e aplicacao a "
        "casos concretos. Questoes que exigem relacionar o texto com "
        "a norma e com a realidade. Dificuldade ALTA, com linguagem "
        "formal e alternativas longas e parecidas entre si."
    ),
    "FCC": (
        "FCC: questoes DIRETAS e objetivas, cobrando doutrina e a "
        "letra da lei, com enunciado claro e alternativas curtas. "
        "Dificuldade MEDIA a ALTA: cobra o detalhe da norma e a "
        "diferenca entre institutos parecidos, sem texto longo."
    ),
    "VUNESP": (
        "VUNESP: questoes DIRETAS e objetivas, com enunciado claro e "
        "linguagem simples, cobrando o conteudo essencial da materia. "
        "Dificuldade MEDIA: cobra o conceito central e a aplicacao "
        "direta, com distratores que testam a atencao ao detalhe."
    ),
    "AOCP": (
        "AOCP: questoes no estilo de concurso estadual/municipal, com "
        "texto base e interpretacao, cobrando a norma e o conteudo "
        "essencial. Dificuldade MEDIA a ALTA, com alternativas que "
        "misturam o certo com o quase certo."
    ),
    "CESGRANRIO": (
        "Cesgranrio: questoes com texto base e grafico/tabela, cobrando "
        "interpretacao de dados e aplicacao pratica, no estilo de "
        "concursos de empresas publicas. Dificuldade MEDIA a ALTA."
    ),
    "IBFC": (
        "IBFC: questoes diretas, com enunciado objetivo e alternativas "
        "curtas, cobrando o conteudo essencial e a letra da lei. "
        "Dificuldade MEDIA."
    ),
    "QUADRIX": (
        "Quadrix: questoes com texto base e interpretacao, cobrando "
        "conhecimentos especificos do cargo e a norma aplicada. "
        "Dificuldade MEDIA a ALTA."
    ),
    "IDECAN": (
        "IDECAN: questoes com texto base, cobrando interpretacao e o "
        "conteudo essencial da materia, no estilo de concursos "
        "municipais e estaduais. Dificuldade MEDIA."
    ),
}
PERFIL_BANCA_PADRAO = (
    "Banca de concurso publico: questoes no estilo e na dificuldade "
    "de concurso de verdade - texto base, interpretacao e aplicacao "
    "da norma, com distratores plausiveis. Dificuldade MEDIA a ALTA, "
    "nunca questao basica de escola."
)


def _perfil_banca(banca):
    # Descricao do estilo/dificuldade da banca, ou o perfil padrao.
    if not banca:
        return PERFIL_BANCA_PADRAO
    texto = str(banca).upper()
    for chave, perfil in PERFIS_BANCA.items():
        if chave in texto:
            return perfil
    return PERFIL_BANCA_PADRAO

# --- TEMAS DE REDACAO (v4) -------------------------------------------
# Temas atuais e importantes para a sociedade. Cada prova do ENEM
# (1o dia ou completo) sorteia UM tema desta lista, e o codigo nao
# repete um tema ja usado enquanto houver outro disponivel - assim
# cada prova tem um tema de redacao diferente.
TEMAS_REDACAO_ATUAIS = [
    "Diversidade cultural no Brasil",
    "Diversidade sexual e identidade de genero",
    "Protecao ambiental e mudancas climaticas",
    "Minerais raros e a transicao energetica",
    "Inteligencia artificial e desinformacao",
    "Saude mental dos jovens",
    "Desigualdade social e acesso a educacao",
    "Violencia contra a mulher",
    "O futuro do trabalho e a automacao",
    "Acesso a internet e inclusao digital",
    "Preservacao da Amazonia e dos povos indigenas",
    "Envelhecimento da populacao brasileira",
    "Seguranca alimentar e fome no Brasil",
    "Mobilidade urbana nas grandes cidades",
    "Fake news e democracia",
    "Consumo consciente e descarte de residuos",
]
_TEMAS_REDACAO_USADOS = []


def _escolher_tema_redacao():
    """Sorteia um tema de redacao ainda nao usado (reinicia a lista
    quando todos ja foram usados)."""
    global _TEMAS_REDACAO_USADOS
    disponiveis = [t for t in TEMAS_REDACAO_ATUAIS
                   if t not in _TEMAS_REDACAO_USADOS]
    if not disponiveis:
        _TEMAS_REDACAO_USADOS = []
        disponiveis = list(TEMAS_REDACAO_ATUAIS)
    tema = random.choice(disponiveis)
    _TEMAS_REDACAO_USADOS.append(tema)
    return tema


def _subtipos_conhecidos_para_tema(tema):
    """Devolve a lista de subtipos conhecidos do tema, ou None."""
    if not tema:
        return None
    t = tema.strip().lower()
    for chave, lista in SUBTIPOS_POR_TEMA.items():
        if chave in t:
            return lista
    return None


def _normalizar_subtipo(nome):
    if not nome:
        return None
    s = nome.strip().lower()
    s = re.sub(r"[*_#\-:;.,()]+$", "", s).strip()
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"\s*\(.*?\)\s*$", "", s).strip()
    if s in ALIAS_SUBTIPO:
        return ALIAS_SUBTIPO[s]
    return s or None


def _extrair_subtipo(bloco):
    m = re.search(r"(?im)^\s*\*?\*?SUBTIPO\s*:\s*(.+?)\s*$", bloco)
    if m:
        return _normalizar_subtipo(m.group(1))
    return None


def _detectar_subtipo(bloco, tema, subtipos_lista=None):
    """Subtipo da questao: linha SUBTIPO: se existir, senao palavra-chave."""
    subtipo = _extrair_subtipo(bloco)
    if subtipo:
        return subtipo
    conhecidos = subtipos_lista or _subtipos_conhecidos_para_tema(tema)
    if conhecidos:
        texto = bloco.lower()
        for nome in conhecidos:
            if re.search(r"\b" + re.escape(nome) + r"\b", texto):
                return nome
    return None


def _extrair_dificuldade(bloco):
    m = re.search(r"(?im)^\s*\*?\*?DIFICULDADE\s*:\s*(.+?)\s*$", bloco)
    if not m:
        return None
    s = m.group(1).strip().lower()
    s = re.sub(r"[*_#\-]*$", "", s).strip()
    if "dif" in s:
        return "Dificil"
    if "m" in s and ("dia" in s or "dio" in s):
        return "Media"
    if "f" in s:
        return "Facil"
    return None


def _resumo_dificuldade(blocos):
    contagem = Counter(
        b.get("dificuldade") for b in blocos if b.get("dificuldade"))
    if not contagem:
        return ""
    return " ".join(
        f"{n}:{contagem.get(n, 0)}" for n in ["Facil", "Media", "Dificil"])


def _remover_linha_subtipo(texto):
    texto = re.sub(r"(?im)^\s*\*?\*?SUBTIPO\s*:.*$\n?", "", texto)
    texto = re.sub(r"(?im)^\s*\*?\*?DIFICULDADE\s*:.*$\n?", "", texto)
    return texto.strip()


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
def _montar_prompt(materia, nivel, tema, inicio, fim, adaptada, seed,
                   subtipos_exigidos=None, subtipos_usados=None,
                   subtipos_lista=None, perfil_banca=None):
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

    # --- COBERTURA DOS SUBTIPOS (v2): o ponto do bug corrigido ---
    # Antes o prompt so dizia "crie N questoes sobre o tema" e a IA
    # repetia o subtipo mais facil (comparacao, personificacao, metafora)
    # em todas as questoes. Agora cada questao tem UM subtipo diferente.
    conhecidos = _subtipos_conhecidos_para_tema(tema)
    if conhecidos:
        lista = ", ".join(conhecidos)
        regra_cobertura = (
            "COBERTURA OBRIGATORIA DOS SUBTIPOS: este tema tem varios "
            f"subtipos: {lista}. "
            "Cada questao DEVE tratar de UM subtipo DIFERENTE. "
            "Em provas de ate 12 questoes, NUNCA repita o mesmo subtipo. "
            "Em provas maiores, no maximo 2 questoes com o mesmo subtipo. "
            "Nao faca a prova inteira so com os 2 ou 3 subtipos mais "
            "faceis: distribua as questoes por TODA a lista acima, "
            "incluindo os subtipos menos obvios. Cada questao com um "
            "TEXTO BASE diferente, sobre o subtipo dela."
        )
    else:
        regra_cobertura = (
            "COBERTURA OBRIGATORIA DOS SUBTIPOS: antes de escrever, "
            "planeje subtipos/subtopicos DIFERENTES dentro do tema, um "
            "para cada questao. Em provas de ate 12 questoes, NUNCA "
            "repita o mesmo subtipo/subtopico. Em provas maiores, no "
            "maximo 2 questoes com o mesmo subtipo. Nao faca a prova "
            "inteira sobre um unico subtipo do tema."
        )
    if subtipos_exigidos:
        regra_cobertura += (
            "\nNESTE LOTE, use SOMENTE estes subtipos, um por questao: "
            + ", ".join(subtipos_exigidos) + "."
        )
    if subtipos_usados:
        regra_cobertura += (
            "\nSUBTIPOS JA USADOS NOS LOTES ANTERIORES (NAO repita nenhum "
            "deles neste lote): " + ", ".join(subtipos_usados) + "."
        )

    # --- PERFIL DA BANCA (atualizacao da v4, so no Concurso) ---
    # Gera questoes NOVAS no estilo/dificuldade da banca - nunca copia
    # questoes oficiais e nunca reproduz uma prova inteira.
    regra_banca = ""
    if perfil_banca:
        regra_banca = (
            "ESTILO E DIFICULDADE DA BANCA - OBRIGATORIO: gere questoes "
            "NOVAS e INEDITAS, no estilo e na dificuldade desta banca, "
            "sem copiar nenhuma questao oficial e sem reproduzir nenhuma "
            "prova inteira: " + perfil_banca + " "
            "A dificuldade e de CONCURSO PUBLICO de verdade, nunca "
            "questao basica de escola."
        )

    # --- DIFICULDADE MODULADA E DIVERSIDADE (v4, atualizacao) ---
    # Antes as provas do professor saiam todas no mesmo estilo e na
    # mesma dificuldade (faceis demais, resposta copiada do texto).
    # Agora cada prova MISTURA os niveis e os tipos de questao.
    if adaptada:
        regra_dificuldade = (
            "DIFICULDADE ADAPTADA: perguntas simples e diretas, com "
            "frases curtas, mas a resposta nao pode ser uma copia "
            "literal do texto base - o aluno precisa entender, nao "
            "so copiar. Varie o formato mesmo na prova adaptada."
        )
    else:
        regra_dificuldade = (
            "DIFICULDADE MODULADA E DIVERSIDADE DE FORMATOS - OBRIGATORIO: "
            "em cada lote de 10 questoes, misture a dificuldade: cerca "
            "de 3 FACEIS, 4 MEDIAS e 3 DIFICEIS (em lotes menores, "
            "mantenha a proporcao). Ajuste a dificuldade ao nivel da "
            "turma: Fundamental I e mais simples, Ensino Medio e "
            "EJA sao mais exigentes. Escreva em cada questao, logo "
            "apos a linha SUBTIPO:, uma linha exatamente assim: "
            "DIFICULDADE: Facil ou DIFICULDADE: Media ou "
            "DIFICULDADE: Dificil. "
            "Varie tambem o TIPO de questao neste lote: interpretacao "
            "de texto, aplicacao do conceito, analise/comparacao, "
            "calculo ou raciocinio, e questao conceitual direta. "
            "NUNCA faca todas as questoes do mesmo tipo nem no mesmo "
            "estilo. As questoes devem exigir INTERPRETACAO, APLICACAO "
            "e ANALISE, nao so localizar informacao no texto. A "
            "resposta correta NAO pode estar escrita de forma literal "
            "no texto base: o aluno tem de pensar, relacionar ideias, "
            "calcular ou aplicar o conceito. Distratores (alternativas "
            "erradas) devem ser plausiveis, nao absurdos obvios. "
            "VARIE O FORMATO das questoes neste lote: misture texto "
            "base interpretativo, tabela, grafico descrito em texto, "
            "situacao-problema do dia a dia e questao conceitual. "
            "Em Matematica, Quimica, Fisica, Biologia e Geografia, "
            "quando o tema pedir, inclua uma linha CONTEXTO VISUAL: "
            "descrevendo em texto uma figura, tabela ou grafico com "
            "dados que o aluno precisa interpretar para responder "
            "(ex.: tabela em Markdown com valores, grafico de barras "
            "descrito). O contexto visual faz parte da questao, nao "
            "e enfeite: a pergunta deve depender dele."
        )
    base = quantidade // 5
    resto = quantidade % 5
    alvo = (
        f"em {quantidade} questoes, cada letra (A, B, C, D, E) deve ser "
        f"a correta cerca de {base} vez(es)"
        + (f", e {resto} letra(s) aparecem {base + 1} vez(es)" if resto else "")
        + "."
    )
    return f"""
Voce e um professor especialista brasileiro, mestre em elaboracao
de provas, com portugues do Brasil e acentuacao perfeita.

Crie EXATAMENTE {quantidade} questoes INEDITAS, numeradas de {inicio} a {fim}.
TURMA: {nivel} - MATERIA: {materia} - SEED: {seed}
{regra_tema}
{regra_cobertura}
{regra_dificuldade}
{regra_banca}
{instrucao}

REGRAS OBRIGATORIAS - nao quebre nenhuma:
1. Cada questao tem: SUBTIPO, DIFICULDADE, TEXTO BASE, PERGUNTA, e
   EXATAMENTE 5 alternativas A) B) C) D) E), uma por linha, com
   apenas 1 correta.
2. Logo apos o numero da questao, escreva duas linhas exatamente assim:
   SUBTIPO: <nome do subtipo desta questao, ex.: ironia>
   DIFICULDADE: <Facil, Media ou Dificil - seguindo a mistura do lote>
3. Logo apos as alternativas de cada questao, escreva uma linha
   exatamente assim: GABARITO: <letra>
4. GABARITO VARIADO E EQUILIBRADO entre A, B, C, D e E: {alvo}
   NUNCA 3 respostas seguidas com a mesma letra (no maximo 2 seguidas).
   NUNCA uma sequencia como A, A, A, B, B, B. Distribua as letras
   certas por todo o lote, sem deixar nenhuma letra com 0 acertos
   e sem deixar nenhuma letra dominando a prova.
5. Todas as questoes sao SOMENTE da materia e do tema acima, cada
   uma de um subtipo diferente, como na regra de cobertura.
6. Nao escreva "GABARITO GERAL" nem gabarito no meio da prova:
   o gabarito de cada questao vai na linha GABARITO: logo apos ela.
8. Se a questao tiver figura, tabela ou grafico, escreva uma linha
   CONTEXTO VISUAL: <descricao em texto da figura/tabela/grafico,
   com os dados em formato de tabela Markdown quando houver numeros>,
   logo apos a linha SUBTIPO:. A pergunta deve depender desse
   contexto visual. Se a questao nao precisar de figura, omita a linha.
7. Escreva no formato exato abaixo, sem texto antes da QUESTAO {inicio}:

QUESTAO {inicio}
SUBTIPO: ...
DIFICULDADE: ...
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


def _cria_tripla(gabaritos, idx, letra):
    """True se colocar `letra` na posicao idx cria 3 seguidas iguais."""
    n = len(gabaritos)
    for inicio in (idx - 2, idx - 1, idx):
        if inicio < 0 or inicio + 2 >= n:
            continue
        janela = gabaritos[inicio:inicio + 3]
        janela[idx - inicio] = letra
        if janela[0] == janela[1] == janela[2]:
            return True
    return False


def _alvos_gabarito(quantidade):
    """Contagem ideal por letra: o mais equilibrada possivel.

    10 questoes -> 2 de cada; 12 -> 2 de cada + 1 extra em 2 letras
    (2-3 de cada); 60 -> 12 de cada.
    """
    base = quantidade // 5
    resto = quantidade % 5
    alvos = {letra: base for letra in LETRAS}
    extras = random.sample(LETRAS, resto) if resto else []
    for letra in extras:
        alvos[letra] += 1
    return alvos


def _equilibrar_gabarito(blocos):
    """Deixa o gabarito equilibrado (A-E) e sem 3 seguidas iguais.

    v1 so corrigia 3 seguidas, trocando a 3a questao por qualquer letra
    - por isso uma prova podia vir A,A,A,B,B,B e sair "corrigida" como
    A,A,C,B,B,D, ainda sem D/E e sem equilibrio. v2 mira a contagem
    ideal por letra e so aceita a troca se nao criar outra tripla.
    """
    if not blocos:
        return blocos
    alvos = _alvos_gabarito(len(blocos))
    for _ in range(300):
        gabaritos = [b["gabarito"] for b in blocos]
        contagem = Counter(gabaritos)
        tripla = None
        for i in range(2, len(gabaritos)):
            if gabaritos[i - 2] == gabaritos[i - 1] == gabaritos[i]:
                tripla = i
                break
        if tripla is not None:
            i = tripla
            atual = gabaritos[i]
            candidatas = sorted(
                LETRAS,
                key=lambda l: (contagem.get(l, 0), l == gabaritos[i - 1]),
            )
            trocou = False
            for nova in candidatas:
                if nova == atual or nova == gabaritos[i - 1]:
                    continue
                if _cria_tripla(gabaritos, i, nova):
                    continue
                novo = _trocar_gabarito(blocos[i]["texto"], atual, nova)
                if novo is not None:
                    blocos[i]["texto"] = novo
                    blocos[i]["gabarito"] = nova
                    trocou = True
                    break
            if not trocou:
                break
            continue
        acima = [l for l in LETRAS if contagem.get(l, 0) > alvos[l]]
        abaixo = [l for l in LETRAS if contagem.get(l, 0) < alvos[l]]
        if not acima or not abaixo:
            break
        trocou = False
        for i, letra_atual in enumerate(gabaritos):
            if letra_atual not in acima:
                continue
            for nova in abaixo:
                if _cria_tripla(gabaritos, i, nova):
                    continue
                novo = _trocar_gabarito(blocos[i]["texto"], letra_atual, nova)
                if novo is not None:
                    blocos[i]["texto"] = novo
                    blocos[i]["gabarito"] = nova
                    trocou = True
                    break
            if trocou:
                break
        if not trocou:
            break
    return blocos


def _corrigir_sequencias(blocos):
    """Compatibilidade com a v1: agora chama o equilibrador completo."""
    return _equilibrar_gabarito(blocos)


def _contagem_gabarito(blocos):
    contagem = Counter(b["gabarito"] for b in blocos)
    return " ".join(f"{letra}:{contagem.get(letra, 0)}" for letra in LETRAS)


def _avaliar_cobertura(blocos, quantidade, tema):
    """Quantos subtipos diferentes a prova cobre e quantas repeticoes."""
    subtipos = [b.get("subtipo") for b in blocos if b.get("subtipo")]
    contagem = Counter(subtipos)
    unicos = []
    for s in subtipos:
        if s not in unicos:
            unicos.append(s)
    max_rep = max(contagem.values()) if contagem else 0
    return len(unicos), max_rep, unicos


def _gerar_lote(client, materia, nivel, tema, inicio, fim, adaptada,
                subtipos_exigidos=None, subtipos_usados=None,
                subtipos_lista=None, perfil_banca=None):
    seed = random.randint(1000, 999999)
    prompt = _montar_prompt(
        materia, nivel, tema, inicio, fim, adaptada, seed,
        subtipos_exigidos=subtipos_exigidos,
        subtipos_usados=subtipos_usados,
        subtipos_lista=subtipos_lista,
        perfil_banca=perfil_banca,
    )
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
            validos.append({
                "texto": bloco["texto"],
                "gabarito": gabarito,
                "subtipo": _detectar_subtipo(bloco["texto"], tema, subtipos_lista),
                "dificuldade": _extrair_dificuldade(bloco["texto"]),
            })
    return validos


def _gerar_blocos(client, materia, nivel, tema, quantidade, adaptada,
                  subtipos_lista=None, on_progress=None, perfil_banca=None):
    """Gera os blocos de questoes em lotes de 10 e valida tudo.

    Devolve (blocos, contagem_gabarito, subtipos_unicos). Nunca devolve
    prova parcial nem repetitiva em silencio: se faltar questao ou
    subtipo, tenta completar/substituir; se ainda assim nao cobrir o
    suficiente, levanta RuntimeError claro. `on_progress(feitas, total, mensagem)`
    e chamado apos cada lote, para a tela mostrar o progresso.
    """
    coletados = []
    subtipos_usados = []
    inicio = 1
    while inicio <= quantidade:
        fim = min(inicio + TAMANHO_LOTE - 1, quantidade)
        lote = _gerar_lote(
            client, materia, nivel, tema, inicio, fim, adaptada,
            subtipos_usados=subtipos_usados or None,
            subtipos_lista=subtipos_lista,
            perfil_banca=perfil_banca,
        )
        if not lote:
            lote = _gerar_lote(
                client, materia, nivel, tema, inicio, fim, adaptada,
                subtipos_usados=subtipos_usados or None,
                subtipos_lista=subtipos_lista,
                perfil_banca=perfil_banca,
            )
        coletados.extend(lote)
        for item in lote:
            if item.get("subtipo") and item["subtipo"] not in subtipos_usados:
                subtipos_usados.append(item["subtipo"])
        if on_progress:
            on_progress(len(coletados), quantidade,
                        f"Geradas {len(coletados)} de {quantidade} questoes")
        inicio = fim + 1

    if len(coletados) < quantidade:
        faltam = quantidade - len(coletados)
        inicio = len(coletados) + 1
        fim = inicio + faltam - 1
        lote = _gerar_lote(
            client, materia, nivel, tema, inicio, fim, adaptada,
            subtipos_usados=subtipos_usados or None,
            subtipos_lista=subtipos_lista,
            perfil_banca=perfil_banca,
        )
        coletados.extend(lote)
        for item in lote:
            if item.get("subtipo") and item["subtipo"] not in subtipos_usados:
                subtipos_usados.append(item["subtipo"])
        if on_progress:
            on_progress(len(coletados), quantidade,
                        f"Geradas {len(coletados)} de {quantidade} questoes")

    if len(coletados) < quantidade:
        raise RuntimeError(
            f"A IA gerou apenas {len(coletados)} de {quantidade} questoes "
            f"de {materia}. Nenhuma prova parcial foi entregue. "
            "Tente novamente, com um tema mais especifico ou menos questoes."
        )
    coletados = coletados[:quantidade]

    # --- Substituir questoes repetidas por subtipos que faltam (v2) ---
    max_rep = 1 if quantidade <= 12 else 2
    conhecidos = subtipos_lista or _subtipos_conhecidos_para_tema(tema)
    distintos, rep, unicos = _avaliar_cobertura(coletados, quantidade, tema)
    if rep > max_rep:
        vistos = {}
        for idx, item in enumerate(coletados):
            sub = item.get("subtipo")
            if not sub:
                continue
            vistos[sub] = vistos.get(sub, 0) + 1
            if vistos[sub] > max_rep:
                faltantes = (
                    [s for s in conhecidos if s not in unicos]
                    if conhecidos else None
                )
                reposicao = _gerar_lote(
                    client, materia, nivel, tema, idx + 1, idx + 1, adaptada,
                    subtipos_exigidos=faltantes[:1] if faltantes else None,
                    subtipos_usados=unicos,
                    subtipos_lista=subtipos_lista,
                    perfil_banca=perfil_banca,
                )
                if reposicao:
                    novo = reposicao[0]
                    if novo.get("subtipo") and novo["subtipo"] not in unicos:
                        coletados[idx] = novo
                        unicos.append(novo["subtipo"])
                        if novo["subtipo"] not in subtipos_usados:
                            subtipos_usados.append(novo["subtipo"])
        distintos, rep, unicos = _avaliar_cobertura(coletados, quantidade, tema)

    # --- Cobertura minima: se nao cobrir, erro claro, nao prova repetida ---
    if conhecidos:
        distintos_min = quantidade if quantidade <= 12 else (quantidade + 1) // 2
    else:
        distintos_min = max(1, (quantidade * 4 + 4) // 5)
    if distintos < distintos_min or rep > max_rep:
        raise RuntimeError(
            f"A IA nao conseguiu cobrir o tema com variedade suficiente: "
            f"foram {distintos} subtipo(s) diferente(s) em {quantidade} "
            f"questoes de {materia} ({tema or 'sem tema'}), "
            f"com ate {rep} questao(oes) do mesmo subtipo. "
            f"Subtipos que apareceram: {', '.join(unicos) if unicos else 'nenhum identificado'}. "
            "Nenhuma prova repetitiva foi entregue. Tente novamente - "
            "a IA gera subtipos diferentes a cada tentativa."
        )

    coletados = _equilibrar_gabarito(coletados)
    contagem = _contagem_gabarito(coletados)
    _distintos, _rep, subtipos_unicos = _avaliar_cobertura(
        coletados, quantidade, tema
    )
    return coletados, contagem, subtipos_unicos


def _formatar_blocos(blocos, inicio_numero=1):
    """Formata blocos em (prova_do_aluno, gabarito), numerando a partir
    de `inicio_numero` (no ENEM a 2a area continua a numeracao)."""
    partes_aluno = []
    gabarito_final = []
    for i, item in enumerate(blocos, start=inicio_numero):
        texto = _remover_linha_subtipo(item["texto"])
        sem_gabarito = re.sub(
            r"(?im)^\s*GABARITO\s*:\s*[A-E]\b.*$", "", texto
        ).strip()
        partes_aluno.append(f"QUESTAO {i}\n{sem_gabarito}")
        gabarito_final.append(f"{i} - {item['gabarito']}")
    return "\n\n".join(partes_aluno), "\n".join(gabarito_final)


def _gerar_prova_completa(materia, nivel, tema, quantidade, adaptada,
                          subtipos_lista=None, perfil_banca=None):
    """Gera em lotes de 10, valida quantidade, cobertura e gabarito.

    Nunca devolve prova parcial nem repetitiva em silencio: se faltar
    questao ou subtipo, tenta completar/substituir; se ainda assim
    nao cobrir o suficiente, levanta erro claro.
    """
    client = _get_client()
    coletados, contagem, subtipos_unicos = _gerar_blocos(
        client, materia, nivel, tema, quantidade, adaptada,
        subtipos_lista=subtipos_lista, perfil_banca=perfil_banca,
    )
    prova_aluno, gabarito_texto = _formatar_blocos(coletados, 1)
    resumo_dif = _resumo_dificuldade(coletados)
    conferencia = (
        "CONFERENCIA DO PROFESSOR\n"
        f"Gabarito: {contagem}\n"
        + (f"Dificuldade (Facil:Media:Dificil): {resumo_dif}\n" if resumo_dif else "")
        + f"Subtipos cobertos ({len(subtipos_unicos)}): "
        f"{', '.join(subtipos_unicos)}\n"
        "----------------------------------------\n\n"
    )
    prova_completa = (
        f"{conferencia}{prova_aluno}\n\n"
        "GABARITO (SO PARA O PROFESSOR)\n"
        f"{gabarito_texto}\n"
    )
    return prova_completa, gabarito_texto, contagem, subtipos_unicos


# ------------------------------------------------------------- ENEM (v3)
def _gerar_proposta_redacao(client, tema_escolhido=None):
    """Proposta de redacao estilo ENEM: TEMA + textos motivadores.

    Nao escreve a redacao pronta e nao inventa citacao ou dado com
    fonte falsa. A correcao por foto e do lancamento de fev/2027.
    """
    # A redacao e SO uma proposta de tema. Nao ha correcao automatica
    # nesta versao (decisao do Erick, 08/12/2026): a correcao por foto
    # fica para depois. Nunca escreva a redacao pronta aqui.
    tema_fixo = ""
    if tema_escolhido:
        tema_fixo = (
            "O tema desta proposta e OBRIGATORIAMENTE este: "
            f"{tema_escolhido}. Use exatamente este tema, nao invente "
            "outro.\n\n"
        )
    prompt = (
        "Crie UMA proposta de redacao no padrao ENEM, com tema inedito "
        "e atual, adequado a um aluno de Ensino Medio.\n\n"
        + tema_fixo
        + "Formato exato:\n"
        "TEMA: <uma frase, o tema da redacao>\n\n"
        "TEXTO MOTIVADOR I: <texto curto, 4 a 6 linhas, generico, sem "
        "numeros nem citacao com fonte inventada>\n\n"
        "TEXTO MOTIVADOR II: <texto curto, 4 a 6 linhas, outro angulo "
        "do tema, sem numeros nem citacao com fonte inventada>\n\n"
        "TEXTO MOTIVADOR III: <texto curto, 4 a 6 linhas, outro angulo "
        "do tema, sem numeros nem citacao com fonte inventada>\n\n"
        "INSTRUCOES AO CANDIDATO: <2 a 3 linhas: dissertacao-argumentativa, "
        "maximo 30 linhas, proposta de intervencao>\n\n"
        "Nao escreva a redacao pronta. Nao invente dados, pesquisas "
        "ou citacoes com autor e ano."
    )
    try:
        r = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=1800,
        )
        texto = (r.choices[0].message.content or "").strip()
        if len(texto) > 100 and "TEMA" in texto.upper():
            return texto
    except Exception:
        pass
    # Reserva, caso a IA falhe: tema generico, sem dado inventado.
    return (
        "TEMA: Os desafios da inclusao digital no Brasil\n\n"
        "TEXTO MOTIVADOR I: A internet passou a ser parte da vida "
        "escolar, do trabalho e do acesso a servicos publicos. Quem "
        "nao tem conexao ou equipamento fica para tras em oportunidades "
        "que hoje dependem do mundo digital.\n\n"
        "TEXTO MOTIVADOR II: Em muitas regioes do pais, a conexao e "
        "instavel ou cara, e nem todas as escolas tem computadores "
        "suficientes para os alunos. A desigualdade de acesso se soma "
        "a outras desigualdades ja existentes.\n\n"
        "TEXTO MOTIVADOR III: Saber usar a tecnologia com senso critico "
        "tambem faz parte da inclusao: nao basta ter acesso, e preciso "
        "saber buscar informacao confiavel, proteger dados pessoais e "
        "participar da vida publica pela internet.\n\n"
        "INSTRUCOES AO CANDIDATO: Escreva uma dissertacao-argumentativa "
        "de ate 30 linhas, defendendo um ponto de vista e apresentando "
        "uma proposta de intervencao que respeite os direitos humanos."
    )


def _gerar_enem_completo(modo, on_progress=None):
    """Gera o ENEM por area (45 questoes por area, lotes de 10).

    Devolve dict com prova, gabarito, contagens e subtipos por area.
    Se uma area falhar, levanta RuntimeError dizendo QUAL area falhou
    e nenhuma prova incompleta e entregue como completa.
    """
    if modo not in ENEM_MODOS:
        raise RuntimeError(
            f"Modo ENEM invalido: {modo}. Use dia1, dia2, linguagens, "
            "humanas, matematica, natureza ou redacao."
        )
    areas, com_redacao, titulo = ENEM_MODOS[modo]
    client = _get_client()
    total_geral = len(areas) * ENEM_QUESTOES_POR_AREA
    feitas_geral = 0

    secoes = []
    gabaritos_por_area = {}
    contagens = {}
    subtipos_por_area = {}
    numero_atual = 1

    for chave_area in areas:
        area = ENEM_AREAS[chave_area]
        qtd = ENEM_QUESTOES_POR_AREA

        def progresso_area(feitas, total, mensagem, _chave=chave_area,
                           _area=area):
            nonlocal feitas_geral
            if on_progress:
                on_progress(
                    _chave, _area["titulo"], feitas, total,
                    feitas_geral + feitas, total_geral,
                    f"Gerando {_area['titulo']}: {feitas}/{total} questoes",
                )

        try:
            blocos, contagem, subtipos = _gerar_blocos(
                client, area["materia"], "ENEM", area["tema"], qtd, False,
                subtipos_lista=area["subtipos"],
                on_progress=progresso_area,
            )
        except Exception as e:
            raise RuntimeError(
                f"Falha na area {area['titulo']} do ENEM: {e}. "
                "Nenhuma prova incompleta foi entregue - tente gerar "
                "novamente essa area sozinha."
            ) from e

        feitas_geral += qtd
        prova_area, gabarito_area = _formatar_blocos(blocos, numero_atual)
        inicio = numero_atual
        fim = numero_atual + qtd - 1
        numero_atual = fim + 1
        secoes.append(
            "=" * 40 + "\n"
            f"AREA: {area['titulo']} - Questoes {inicio} a {fim}\n"
            f"Gabarito da area: {contagem}\n"
            f"Subtipos cobertos ({len(subtipos)}): {', '.join(subtipos)}\n"
            + "=" * 40 + "\n\n"
            + prova_area
        )
        gabaritos_por_area[area["titulo"]] = gabarito_area
        contagens[area["titulo"]] = contagem
        subtipos_por_area[area["titulo"]] = subtipos

    redacao_texto = ""
    if com_redacao:
        if on_progress:
            on_progress("redacao", "Redação", 0, 1, feitas_geral,
                        total_geral, "Criando a proposta de redação...")
        tema_redacao = _escolher_tema_redacao()
        redacao_texto = _gerar_proposta_redacao(client, tema_redacao)
        if on_progress:
            on_progress("redacao", "Redação", 1, 1, feitas_geral,
                        total_geral, "Proposta de redação pronta.")

    cabecalho = (
        f"{titulo.upper()}\n"
        f"Total: {total_geral} questoes"
        + (" + Redação" if com_redacao else "")
        + "\n"
        + ("1o dia: 45 de Linguagens e Códigos + 45 de Ciências Humanas + Redação\n"
           if modo == "dia1" else "")
        + ("2o dia: 45 de Matemática + 45 de Ciências da Natureza\n"
           if modo == "dia2" else "")
        + ("ENEM COMPLETO (2 dias): 1o dia 45 Linguagens + 45 Humanas + Redacao; "
           "2o dia 45 Matematica + 45 Natureza\n"
           if modo == "completo" else "")
        + "----------------------------------------\n\n"
    )
    prova = cabecalho + "\n\n".join(secoes)
    if com_redacao:
        prova += (
            "\n\n" + "=" * 40 + "\n"
            "REDACAO - PROPOSTA (nao e redacao pronta)\n"
            + "=" * 40 + "\n\n"
            + redacao_texto + "\n\n"
            "A correcao da redacao por foto (nota ENEM de 0 a 1000) "
            "chega no lancamento de fevereiro/2027."
        )
    gabarito_geral = "\n\n".join(
        f"{nome}:\n{texto}" for nome, texto in gabaritos_por_area.items()
    )
    prova += "\n\nGABARITO GERAL (SO PARA O PROFESSOR)\n" + gabarito_geral + "\n"
    return {
        "prova": prova,
        "gabarito": gabarito_geral,
        "gabarito_contagem": contagens,
        "subtipos": subtipos_por_area,
        "total_questoes": total_geral,
        "modo": modo,
        "titulo": titulo,
        "com_redacao": com_redacao,
        "tema_redacao": tema_redacao if com_redacao else None,
    }


def _responder_enem(modo):
    resultado = _gerar_enem_completo(modo)
    with open(BASE_DIR / "prova_final.txt", "w", encoding="utf-8") as f:
        f.write(resultado["prova"])
    return resultado


def _responder_geracao(materia, nivel, tema, quantidade, adaptada,
                       perfil_banca=None):
    prova_final, gabarito, contagem, subtipos = _gerar_prova_completa(
        materia, nivel, tema, quantidade, adaptada,
        perfil_banca=perfil_banca,
    )
    with open(BASE_DIR / "prova_final.txt", "w", encoding="utf-8") as f:
        f.write(prova_final)
    return {
        "prova": prova_final,
        "gabarito": gabarito,
        "gabarito_contagem": contagem,
        "subtipos": subtipos,
    }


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
        return _responder_geracao(materia, nivel, tema, quantidade, eh_adaptada)
    except Exception as e:
        return {"erro": str(e), "prova": ""}


@app.get("/gerar_aluno")
def gerar_aluno(materia: str, quantidade: int = 10, nivel: str = "Médio"):
    try:
        if quantidade < 1:
            quantidade = 1
        if quantidade > MAX_QUESTOES:
            quantidade = MAX_QUESTOES
        return _responder_geracao(materia, nivel, "", quantidade, False)
    except Exception as e:
        return {"erro": str(e), "prova": ""}


@app.get("/gerar_concurso")
def gerar_concurso(materia: str, quantidade: int = 20, banca: str = "CESPE"):
    try:
        if quantidade < 1:
            quantidade = 1
        if quantidade > MAX_QUESTOES:
            quantidade = MAX_QUESTOES
        return _responder_geracao(
            materia, f"Concurso - {banca}", tema, quantidade, False,
            perfil_banca=_perfil_banca(banca))
    except Exception as e:
        return {"erro": str(e), "prova": ""}

# ------------------------------------------------------------- ENEM (v3)
@app.get("/gerar_enem")
def gerar_enem(modo: str = "dia1"):
    """ENEM sincrono: dia1, dia2, linguagens, humanas, matematica,
    natureza ou redacao. Uma prova de 90 questoes leva varios minutos
    (9 lotes de 10) - prefira /gerar_enem_stream, que mostra progresso.
    """
    try:
        return _responder_enem(modo)
    except Exception as e:
        return {"erro": str(e), "prova": ""}


@app.get("/gerar_enem_stream")
def gerar_enem_stream(modo: str = "dia1"):
    """ENEM com progresso (SSE): a cada lote a tela recebe
    {"tipo": "progresso", ...} e, no fim, {"tipo": "concluido",
    "prova": ...} ou {"tipo": "erro", "erro": ...}.

    A geracao roda numa thread separada e o progresso vai para uma
    fila, para a tela nao travar sem feedback durante os varios
    minutos de uma prova de 90 questoes.
    """
    fila = queue.Queue()

    def progresso(chave, titulo_area, feitas, total_area, feitas_geral,
                  total_geral, mensagem):
        fila.put({
            "tipo": "progresso",
            "area": chave,
            "titulo_area": titulo_area,
            "feitas_area": feitas,
            "total_area": total_area,
            "feitas_geral": feitas_geral,
            "total_geral": total_geral,
            "mensagem": mensagem,
        })

    def rodar():
        try:
            resultado = _gerar_enem_completo(modo, on_progress=progresso)
            with open(BASE_DIR / "prova_final.txt", "w",
                      encoding="utf-8") as f:
                f.write(resultado["prova"])
            fila.put({"tipo": "concluido", **resultado})
        except Exception as e:  # noqa: BLE001 - erro vai para a tela
            fila.put({"tipo": "erro", "erro": str(e)})

    threading.Thread(target=rodar, daemon=True).start()

    def eventos():
        while True:
            try:
                item = fila.get(timeout=120)
            except queue.Empty:
                yield "data: " + json.dumps(
                    {"tipo": "progresso",
                     "mensagem": "Ainda gerando... aguarde."},
                    ensure_ascii=False) + "\n\n"
                continue
            yield "data: " + json.dumps(item, ensure_ascii=False) + "\n\n"
            if item.get("tipo") in ("concluido", "erro"):
                break

    return StreamingResponse(eventos(), media_type="text/event-stream")


# ------------------------------------------------- PROVA INTERATIVA (v4)
# O aluno/concurseiro responde no site e so ve o resultado DEPOIS
# de clicar em "Entregar prova". O gabarito fica guardado aqui, no
# servidor, numa sessao em memoria (PROVAS_ATIVAS) - ele NUNCA vai
# para o HTML antes da entrega. Sem login ainda (fev/2027), a sessao
# e identificada por um prova_id aleatorio e some quando o servidor
# reinicia: e suficiente para o simulado, e nao guarda dado pessoal.
PROVAS_ATIVAS = {}


class EntregaProva(BaseModel):
    prova_id: str
    respostas: dict = {}


def _extrair_campos(bloco):
    """TEXTO BASE / PERGUNTA / CONTEXTO VISUAL de um bloco de questao."""
    campos = {"texto_base": "", "pergunta": "", "contexto_visual": ""}
    mapa = {"TEXTO BASE": "texto_base", "PERGUNTA": "pergunta",
            "CONTEXTO VISUAL": "contexto_visual"}
    atual = None
    for linha in bloco.split("\n"):
        m = re.match(
            r"^\s*\*?\*?(TEXTO BASE|PERGUNTA|CONTEXTO VISUAL|FIGURA|TABELA|GR[ÁA]FICO)\s*:\s*(.*)$",
            linha, re.I)
        if m:
            nome = m.group(1).upper().replace("Á", "A")
            nome = {"FIGURA": "CONTEXTO VISUAL", "TABELA": "CONTEXTO VISUAL",
                    "GRAFICO": "CONTEXTO VISUAL"}.get(nome, nome)
            atual = mapa[nome]
            campos[atual] = m.group(2).strip()
            continue
        if (re.match(r"^\s*[A-E]\)", linha)
                or re.match(r"(?i)^\s*GABARITO\s*:", linha)
                or re.match(r"(?i)^\s*SUBTIPO\s*:", linha)):
            atual = None
            continue
        if atual and linha.strip():
            campos[atual] += (" " if campos[atual] else "") + linha.strip()
    return campos


def _estruturar_bloco(item, numero, area=None):
    """Um bloco gerado pela IA -> questao estruturada (sem gabarito
    no dicionario devolvido ao navegador; o gabarito fica so na
    sessao do servidor)."""
    campos = _extrair_campos(item["texto"])
    alternativas = {}
    for letra, texto in re.findall(r"(?im)^\s*([A-E])\)\s*(.+?)\s*$",
                                   item["texto"]):
        alternativas[letra.upper()] = texto.strip()
    questao = {
        "numero": numero,
        "subtipo": item.get("subtipo"),
        "dificuldade": item.get("dificuldade"),
        "texto_base": campos["texto_base"],
        "contexto_visual": campos["contexto_visual"],
        "pergunta": campos["pergunta"] or item["texto"][:200],
        "alternativas": alternativas,
    }
    if area:
        questao["area"] = area
    return questao


def _estruturar_blocos(blocos, inicio=1, area=None):
    return [_estruturar_bloco(b, i, area)
            for i, b in enumerate(blocos, start=inicio)]


def _guardar_prova(titulo, blocos, redacao=None, modo=None):
    """Guarda o gabarito no servidor e devolve o id da prova."""
    prova_id = uuid.uuid4().hex[:12]
    PROVAS_ATIVAS[prova_id] = {
        "titulo": titulo,
        "gabaritos": [b["gabarito"] for b in blocos],
        "total": len(blocos),
        "redacao": redacao,
        "modo": modo,
    }
    return prova_id


def _sem_gabarito(prova_id, titulo, questoes, total, redacao=None,
                  tema_redacao=None, com_redacao=False):
    """Resposta enviada ao navegador: questoes SEM gabarito."""
    return {
        "prova_id": prova_id,
        "titulo": titulo,
        "total_questoes": total,
        "questoes": questoes,
        "com_redacao": com_redacao,
        "tema_redacao": tema_redacao,
        "redacao": redacao,
    }


@app.get("/gerar_prova_interativa")
def gerar_prova_interativa(
    materia: str,
    nivel: str = "Médio",
    tema: str = "",
    quantidade: int = 10,
    adaptada: str = "nao",
):
    """Simulado do Aluno (e base do Concurso): devolve as questoes
    para responder no site. O gabarito NAO vem nesta resposta."""
    try:
        if quantidade < 1:
            quantidade = 1
        if quantidade > MAX_QUESTOES:
            quantidade = MAX_QUESTOES
        eh_adaptada = adaptada.lower() in ["sim", "s", "true", "1", "leve"]
        client = _get_client()
        blocos, _contagem, _subtipos = _gerar_blocos(
            client, materia, nivel, tema, quantidade, eh_adaptada)
        questoes = _estruturar_blocos(blocos, 1)
        prova_id = _guardar_prova(
            f"Simulado - {materia} ({nivel})", blocos)
        return _sem_gabarito(prova_id, f"Simulado - {materia} ({nivel})",
                             questoes, len(questoes))
    except Exception as e:
        return {"erro": str(e), "prova_id": None, "questoes": []}


@app.get("/gerar_concurso_interativo")
def gerar_concurso_interativo(
    materia: str,
    quantidade: int = 20,
    banca: str = "CESPE",
    tema: str = "",
):
    """Simulado do Concurso por banca, para responder no site."""
    try:
        if quantidade < 1:
            quantidade = 1
        if quantidade > MAX_QUESTOES:
            quantidade = MAX_QUESTOES
        client = _get_client()
        cobra_redacao = "redaç" in banca.lower()
        blocos, _contagem, _subtipos = _gerar_blocos(
            client, materia, f"Concurso - {banca}", tema, quantidade, False,
            perfil_banca=_perfil_banca(banca))
        questoes = _estruturar_blocos(blocos, 1)
        redacao = None
        tema_redacao = None
        if cobra_redacao:
            tema_redacao = _escolher_tema_redacao()
            redacao = _gerar_proposta_redacao(client, tema_redacao)
        prova_id = _guardar_prova(
            f"Concurso - {banca} - {materia}", blocos,
            redacao=redacao, modo="concurso")
        return _sem_gabarito(
            prova_id, f"Concurso - {banca} - {materia}", questoes,
            len(questoes), redacao=redacao, tema_redacao=tema_redacao,
            com_redacao=cobra_redacao)
    except Exception as e:
        return {"erro": str(e), "prova_id": None, "questoes": []}


def _gerar_enem_estruturado(modo, on_progress=None):
    """ENEM estruturado (questoes clicaveis), por area, sem gabarito
    na resposta. Modos: dia1, dia2 e completo (2 dias, 180 questoes).
    Os modos antigos por area continuam funcionando no backend, mas
    a tela do Aluno nao os oferece mais (v4: ENEM e uma prova so)."""
    if modo not in ENEM_MODOS:
        raise RuntimeError(f"Modo ENEM invalido: {modo}.")
    areas, com_redacao, titulo = ENEM_MODOS[modo]
    client = _get_client()
    total_geral = len(areas) * ENEM_QUESTOES_POR_AREA
    feitas_geral = 0
    questoes = []
    blocos_todos = []
    numero_atual = 1
    for chave_area in areas:
        area = ENEM_AREAS[chave_area]
        qtd = ENEM_QUESTOES_POR_AREA

        def progresso_area(feitas, total, mensagem, _chave=chave_area,
                           _area=area):
            nonlocal feitas_geral
            if on_progress:
                on_progress(
                    _chave, _area["titulo"], feitas, total,
                    feitas_geral + feitas, total_geral,
                    f"Gerando {_area['titulo']}: {feitas}/{total} questoes",
                )

        try:
            blocos, _contagem, _subtipos = _gerar_blocos(
                client, area["materia"], "ENEM", area["tema"], qtd, False,
                subtipos_lista=area["subtipos"],
                on_progress=progresso_area,
            )
        except Exception as e:
            raise RuntimeError(
                f"Falha na area {area['titulo']} do ENEM: {e}. "
                "Nenhuma prova incompleta foi entregue."
            ) from e
        feitas_geral += qtd
        questoes.extend(_estruturar_blocos(blocos, numero_atual,
                                            area=area["titulo"]))
        blocos_todos.extend(blocos)
        numero_atual += qtd
    redacao = None
    tema_redacao = None
    if com_redacao:
        tema_redacao = _escolher_tema_redacao()
        redacao = _gerar_proposta_redacao(client, tema_redacao)
    prova_id = _guardar_prova(titulo, blocos_todos, redacao=redacao,
                              modo=f"enem-{modo}")
    return _sem_gabarito(prova_id, titulo, questoes, len(questoes),
                         redacao=redacao, tema_redacao=tema_redacao,
                         com_redacao=com_redacao)


@app.get("/gerar_enem_interativo")
def gerar_enem_interativo(modo: str = "dia1"):
    """ENEM completo para responder no site: dia1 (90 + Redacao),
    dia2 (90) ou completo (180 + Redacao). Pode levar varios minutos."""
    try:
        if modo not in ("dia1", "dia2", "completo"):
            modo = "dia1"
        return _gerar_enem_estruturado(modo)
    except Exception as e:
        return {"erro": str(e), "prova_id": None, "questoes": []}


@app.get("/gerar_enem_interativo_stream")
def gerar_enem_interativo_stream(modo: str = "dia1"):
    """ENEM interativo com progresso (SSE): emite progresso por lote
    e, no fim, {"tipo": "concluido", ...questoes sem gabarito...}."""
    if modo not in ("dia1", "dia2", "completo"):
        modo = "dia1"
    fila = queue.Queue()

    def progresso(chave, titulo_area, feitas, total_area, feitas_geral,
                  total_geral, mensagem):
        fila.put({
            "tipo": "progresso", "area": chave, "titulo_area": titulo_area,
            "feitas_area": feitas, "total_area": total_area,
            "feitas_geral": feitas_geral, "total_geral": total_geral,
            "mensagem": mensagem,
        })

    def rodar():
        try:
            resultado = _gerar_enem_estruturado(modo, on_progress=progresso)
            fila.put({"tipo": "concluido", **resultado})
        except Exception as e:  # noqa: BLE001 - erro vai para a tela
            fila.put({"tipo": "erro", "erro": str(e)})

    threading.Thread(target=rodar, daemon=True).start()

    def eventos():
        while True:
            try:
                item = fila.get(timeout=120)
            except queue.Empty:
                yield "data: " + json.dumps(
                    {"tipo": "progresso",
                     "mensagem": "Ainda gerando... aguarde."},
                    ensure_ascii=False) + "\n\n"
                continue
            yield "data: " + json.dumps(item, ensure_ascii=False) + "\n\n"
            if item.get("tipo") in ("concluido", "erro"):
                break

    return StreamingResponse(eventos(), media_type="text/event-stream")


@app.post("/entregar_prova")
def entregar_prova(entrega: EntregaProva):
    """Corrige a prova respondida no site. So aqui o gabarito e
    revelado: devolve acertos, erros, nota (0 a 1000) e, questao por
    questao, a resposta do aluno e a correta."""
    prova = PROVAS_ATIVAS.get(entrega.prova_id)
    if not prova:
        return {"erro": "Prova nao encontrada ou expirada (o servidor "
                        "foi reiniciado). Gere a prova novamente."}
    gabaritos = prova["gabaritos"]
    total = len(gabaritos)
    respostas = {}
    for chave, valor in (entrega.respostas or {}).items():
        try:
            respostas[int(chave)] = str(valor).strip().upper()
        except (ValueError, TypeError):
            continue
    detalhes = []
    acertos = 0
    for i, correta in enumerate(gabaritos, start=1):
        sua = respostas.get(i, "")
        acertou = sua == correta
        if acertou:
            acertos += 1
        detalhes.append({
            "numero": i,
            "sua_resposta": sua or None,
            "resposta_correta": correta,
            "acertou": acertou,
        })
    nota = round(acertos / total * 1000) if total else 0
    return {
        "prova_id": entrega.prova_id,
        "titulo": prova["titulo"],
        "total": total,
        "respondidas": len(respostas),
        "acertos": acertos,
        "erros": total - acertos,
        "nota": nota,
        "detalhes": detalhes,
        "redacao": prova.get("redacao"),
    }
