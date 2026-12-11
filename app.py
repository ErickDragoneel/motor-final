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
- ATUALIZACAO da v4 (08/12/2026, SEM criar v5) - inspirada no
  estuda.com: RAIO-X de desempenho por area/tema apos a entrega,
  BANCO DE QUESTOES REAIS DO ENEM (importar_enem.py, API enem.dev),
  CORRECAO DE REDACAO ENEM 0-1000 POR FOTO (GPT-5 com visao, 2 passos:
  transcricao literal mostrada antes, depois correcao por competencia
  em JSON). Videoaula e cronograma NAO entram (fora do escopo).
- ATUALIZACAO da v4 (08/12/2026, SEM criar v5) - CORRECAO DE PROVA
  POR FOTO PARA O PROFESSOR: o professor logado fotografa o
  cartao-resposta/folha de respostas do aluno, a IA com visao le as
  letras marcadas (A-E), compara com o gabarito guardado da prova
  gerada no site (ou digitado) e devolve nota 0-1000, acertos/erros
  e, questao por questao, onde o aluno errou. Resultados salvos por
  turma/prova em correcoes_prova.json (JSON local, como o historico),
  com media da turma e comparacao do 1o ao 4o bimestre. Se a foto
  estiver ilegivel ou alguma resposta nao puder ser lida, a questao
  vai para "nao_lidas", NAO entra na nota e o professor recebe o
  pedido de enviar a foto de novo - a IA NUNCA inventa nota.
- PAGAMENTO POR PIX COM MERCADO PAGO (atualizacao da v4,
  08/12/2026, SEM criar v5): o usuario logado escolhe um plano
  (Aluno R$ 14,90, Professor R$ 29,90, Concurseiro R$ 39,90) e o
  site gera o Pix (QR Code + copia e cola). So Pix, sem cartao;
  nenhum dado financeiro fica no site. O webhook do Mercado Pago
  confirma o pagamento e libera o plano por 30 dias; enquanto nao
  for confirmado, o acesso continua bloqueado. A chave vem so de
  MERCADO_PAGO_ACCESS_TOKEN no ambiente. O Erick vende como pessoa
  fisica (CPF), sem CNPJ por enquanto.
- BLOQUEIO POS-BETA (atualizacao da v4, 08/12/2026, SEM criar v5):
  beta gratuita ate 16/12/2026 (DATA_FIM_BETA). A partir de
  17/12/2026, gerar prova, responder no site e corrigir por foto
  exigem LOGIN + ASSINATURA ATIVA (plano pago via Pix). A inicial,
  /login, /cadastro e /planos continuam livres. Admins (Erick e
  Bita) nao precisam pagar. O endpoint /api/acesso diz a tela se
  a beta ainda esta ativa e para onde redirecionar.
- CORRECAO da v4 (08/12/2026, SEM criar v5): a regra de cobertura
  da v2 exigia 1 subtipo diferente por questao e no maximo 2
  repeticoes, o que e impossivel numa area de 45 questoes do ENEM
  (Linguagens tem poucos subtipos de verdade - 23 subtipos em 45
  questoes ja e boa variedade). Agora provas grandes aceitam ate 6
  repeticoes do mesmo subtipo e no minimo 15 subtipos em 45
  questoes (30 no total de 90), e o codigo tenta de novo os lotes
  repetidos antes de desistir.
- CODIGO POR ESCOLA/CURSO (atualizacao da v4, 10/12/2026, SEM criar
  v5): o Erick cria um codigo por escola no painel (/admin), com
  pacote (Pequeno/Medio/Grande), prazo (3, 6 ou 12 meses) e
  limites (max. professores, max. alunos, max. turmas, redacoes/
  mes) ja preenchidos do pacote. Ele cola a lista de e-mails
  liberados (um por linha, com o tipo: professor ou aluno) e cada
  professor/aluno cria a PROPRIA conta no /cadastro, com a PROPRIA
  senha, digitando o codigo - a conta so e criada se o e-mail
  estiver na lista daquele codigo e houver vaga no limite. O
  portao pos-beta libera quem entrou pelo codigo enquanto o
  pacote estiver dentro do prazo e o e-mail continuar na lista
  (ver auth.py, secao escolas, e LEIA-ME-ESCOLAS.md). O Erick
  NUNCA cria senha para ninguem e NUNCA ve senha no painel.

Versao v3 (dez/2026) - modo ENEM correto (45 por area, 90 por dia):
- 1o dia: 45 Linguagens + 45 Humanas + Redacao (proposta, nao redacao pronta).
- 2o dia: 45 Matematica + 45 Natureza.
- Cada area e gerada em lotes de 10, com gabarito equilibrado e
  cobertura de subtipos proprios da area, e conferencia por area.
- Prova completa de 90 questoes leva varios minutos (9 lotes):
  a tela mostra o progresso por lote.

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
import base64
from datetime import date as _date
import os
import re
import random
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, Request, UploadFile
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

# Login/cadastro/admin (v4, 08/12/2026): modulo separado auth.py, para
# nao tocar no codigo de geracao de provas. Sessoes por token HMAC,
# senhas com hash PBKDF2, usuarios em usuarios.json.
import auth as auth_mod

# Pagamento por Pix com Mercado Pago (v4, 08/12/2026): modulo
# separado pagamento.py. So Pix, sem cartao; a chave do Mercado
# Pago vem so de MERCADO_PAGO_ACCESS_TOKEN no ambiente.
import pagamento as pag_mod

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=True)
load_dotenv(override=True)

MAX_QUESTOES = 60
TAMANHO_LOTE = 10

# --- BLOQUEIO POS-BETA (v4, 08/12/2026) ---
# Beta gratuita ate 16/12/2026 INCLUSIVE. A partir de 17/12/2026,
# gerar prova (Professor, Aluno e Concurso, incluindo ENEM completo
# e simulado com questoes reais), responder no site, corrigir
# redacao por foto e corrigir prova por foto exigem LOGIN +
# ASSINATURA ATIVA (plano pago via Pix, em assinaturas.json).
# A inicial, /login, /cadastro e /planos continuam livres.
# Para mudar o prazo, mude so esta constante. Admins (Erick e
# Bita), a familia cadastrada pelo Erick no painel (familia.json),
# os testadores beta/parceiros com a validade vigente
# (testadores.json) e quem entrou por codigo de escola/cursinho
# valido (escolas.json) nao precisam de assinatura (ver
# _acesso_liberado).
DATA_FIM_BETA = _date(2026, 12, 16)


def _data_de_hoje():
    """Data de hoje. So para TESTE: BETA_HOJE=AAAA-MM-DD simula
    outra data (ex.: BETA_HOJE=2026-12-17 testa o bloqueio sem
    esperar o dia 16). Sem essa variavel, vale a data de verdade."""
    teste = os.getenv("BETA_HOJE", "").strip()
    if teste:
        try:
            return _date.fromisoformat(teste)
        except ValueError:
            pass
    return _date.today()


def _beta_ativa(hoje=None):
    """True enquanto a beta gratuita esta valendo (ate 16/12/2026)."""
    return (_data_de_hoje() if hoje is None else hoje) <= DATA_FIM_BETA


def _acesso_liberado(usuario):
    """True quando o usuario nao precisa pagar: admin (Erick e
    Bita), familia cadastrada pelo Erick no painel (/admin, lista
    em familia.json, sem prazo), testador beta/parceiro com a
    validade vigente (/admin, lista em testadores.json), codigo
    de escola/cursinho valido e dentro do prazo (lista em
    escolas.json) ou assinatura ativa (plano pago via Pix).
    Usado por todos os portoes pos-beta, para nao repetir a regra
    em cada rota."""
    if not usuario:
        return False
    if auth_mod.tem_acesso_gratuito(usuario):
        return True
    if auth_mod.eh_testador(usuario.get("email", "")):
        return True
    if auth_mod.acesso_escola_ativo(usuario):
        return True
    return pag_mod.assinatura_ativa(usuario["id"])


def _aviso_assinatura(usuario):
    """Mensagem para quem esta sem acesso pago, quando ha algo
    especifico a dizer. Testador com o periodo terminado: convite
    para assinar (nunca uma tela de bloqueio). Testador cujo
    periodo ainda nao comecou: avisa a data de inicio. Qualquer
    outro usuario sem assinatura: None (vale a mensagem padrao)."""
    if not usuario:
        return None
    registro = auth_mod.buscar_testador(usuario.get("email", ""))
    if not registro:
        return None
    if auth_mod.testador_expirado(usuario.get("email", "")):
        return (f"Seu período gratuito terminou em "
                f"{registro.get('valido_ate', '')} — faça a "
                f"assinatura para continuar usando o Banco de "
                f"Provas.")
    if auth_mod.testador_ainda_nao_comecou(usuario.get("email", "")):
        return (f"Seu período gratuito começa em "
                f"{registro.get('inicio', '')} — faça a assinatura "
                f"para usar agora, ou aguarde o início do período.")
    return None


def _erro_assinatura(usuario, acao="gerar provas"):
    """Erro padrao do portao pos-beta para quem esta logado mas sem
    acesso liberado: exige_assinatura com redirect /planos, ou
    seja, um CONVITE para assinar, nao uma tela de bloqueio. Para
    testador com o periodo terminado, a mensagem diz isso com a
    data do fim (e o campo 'motivo' marca o caso)."""
    aviso = _aviso_assinatura(usuario)
    if aviso and auth_mod.testador_expirado(
            (usuario or {}).get("email", "")):
        motivo = "periodo_gratuito_terminou"
    elif aviso:
        motivo = "periodo_gratuito_nao_comecou"
    else:
        motivo = "sem_assinatura"
    return {
        "erro": (aviso or ("Sua assinatura nao esta ativa. Assine "
                           f"um plano para continuar {acao}.")),
        "aviso_assinatura": aviso,
        "motivo": motivo,
        "exige_assinatura": True,
        "redirect": "/planos",
        "fim_beta": "2026-12-16",
    }


def _verificar_acesso_pago(request, token_extra=""):
    """Portao pos-beta. Devolve (usuario, erro). Erro e None quando
    pode entrar. Na beta, entra todo mundo (com ou sem login). Depois
    da beta: sem login -> erro com exige_login e redirect /login;
    logado sem assinatura ativa e sem acesso gratuito (admin ou
    familia) -> erro com exige_assinatura e redirect /planos.
    Admins e familia passam sem assinatura. Testador com o
    periodo gratuito terminado usa o MESMO fluxo (exige_assinatura
    -> /planos), com a mensagem "Seu período gratuito terminou
    — faça a assinatura para continuar"."""
    usuario = _usuario_do_token(request)
    if not usuario and token_extra:
        usuario = auth_mod.verificar_token(token_extra.strip())
    if _beta_ativa():
        return usuario, None
    if not usuario:
        return None, {
            "erro": ("A beta gratuita terminou em 16/12/2026. "
                     "Faca login para continuar usando o Banco de Provas."),
            "exige_login": True,
            "redirect": "/login",
            "fim_beta": "2026-12-16",
        }
    if _acesso_liberado(usuario):
        return usuario, None
    return usuario, _erro_assinatura(usuario, "gerando provas")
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
# Cada area tem 45 questoes. Uma area de 45 questoes NAO pode ter
# 1 subtipo diferente por questao: Linguagens, por exemplo, tem
# poucos subtipos de verdade (interpretacao de texto vai se repetir
# - e o coracao do ENEM). Por isso a regra de cobertura e por
# tamanho (ver _regras_cobertura): em 45 questoes bastam 15 subtipos
# diferentes, com no maximo 6 questoes do mesmo subtipo. As listas
# abaixo tem 25 itens para dar variedade, nao para serem unicas.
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

# --- PERFIS DAS BANCAS (atualizacao da v4, ampliada em 10/12/2026) ---
# As questoes oficiais das bancas NAO estao disponiveis para copiar
# (bancas privadas, sem API/banco aberto). Por isso o prompt gera
# questoes NOVAS, INEDITAS, no ESTILO e na DIFICULDADE da banca
# escolhida - sem reproduzir nenhuma prova inteira e sem copiar
# questoes oficiais de nenhum ano (2015, 2020, 2024 ou outro).
# Provas anteriores servem SO como referencia de estilo: o site
# estuda o PADRAO da banca (formato, distrator, nivel, redacao)
# e gera questoes novas seguindo esse padrao. Dificuldade de
# concurso: nivel de concurso publico de verdade, nunca questao
# basica de escola. Cada perfil diz o FORMATO, o tipo de
# DISTRATOR, o NIVEL e se a banca COBRA REDACAO.
PERFIS_BANCA = {
    "CESPE": (
        "CESPE / Cebraspe: formato de JULGAMENTO certo/errado - cada "
        "alternativa e uma afirmacao que precisa ser julgada com rigor "
        "(no site, adaptado para multipla escolha A-E). Texto base "
        "longo e denso, com pegadinhas de interpretacao, excecoes da "
        "lei e detalhes que mudam o sentido. Distratores muito "
        "plausiveis, quase certos. Dificuldade ALTA: cobra a letra da "
        "lei, a jurisprudencia e os detalhes que o candidato costuma "
        "errar. COBRA REDACAO / prova discursiva."
    ),
    "FGV": (
        "FGV: texto base LONGO e denso (lei, edital, caso pratico ou "
        "texto de jornal), com interpretacao profunda e aplicacao a "
        "casos concretos. Questoes que exigem relacionar o texto com "
        "a norma e com a realidade. Distratores longos e parecidos "
        "entre si, que so se separam lendo o texto com atencao. "
        "Dificuldade ALTA, linguagem formal. COBRA REDACAO."
    ),
    "FCC": (
        "FCC: questoes DIRETAS e objetivas, cobrando doutrina e a "
        "LETRA DA LEI, com enunciado claro e alternativas curtas. "
        "Distratores que trocam um detalhe da norma (um prazo, um "
        "orgao, uma excecao). Dificuldade MEDIA a ALTA: cobra o "
        "detalhe da norma e a diferenca entre institutos parecidos, "
        "sem texto longo. COBRA REDACAO."
    ),
    "VUNESP": (
        "VUNESP: questoes DIRETAS e objetivas, com enunciado claro e "
        "linguagem simples, cobrando o conteudo essencial da materia. "
        "Distratores que testam a atencao ao detalhe e a leitura do "
        "enunciado. Dificuldade MEDIA: cobra o conceito central e a "
        "aplicacao direta. COBRA REDACAO."
    ),
    "AOCP": (
        "AOCP: questoes no estilo de concurso estadual/municipal, com "
        "texto base e interpretacao, cobrando a norma e o conteudo "
        "essencial. Distratores que misturam o certo com o quase "
        "certo. Dificuldade MEDIA a ALTA. COBRA REDACAO em muitos "
        "concursos (prova discursiva)."
    ),
    "CESGRANRIO": (
        "Cesgranrio: questoes com texto base e GRAFICO/TABELA, cobrando "
        "interpretacao de dados, calculo e aplicacao pratica, no "
        "estilo de concursos de empresas publicas (Petrobras, Banco "
        "do Brasil, Caixa). Distratores com numeros proximos e "
        "interpretacao errada do grafico. Dificuldade MEDIA a ALTA. "
        "COBRA REDACAO em muitos concursos."
    ),
    "IBFC": (
        "IBFC: questoes diretas, com enunciado objetivo e alternativas "
        "curtas, cobrando o conteudo essencial e a letra da lei. "
        "Distratores simples, que trocam um conceito pelo outro. "
        "Dificuldade MEDIA. Redacao so quando o edital pede."
    ),
    "QUADRIX": (
        "Quadrix: questoes com texto base e interpretacao, cobrando "
        "conhecimentos especificos do cargo e a norma aplicada. "
        "Distratores que confundem conceitos parecidos da area. "
        "Dificuldade MEDIA a ALTA. Redacao so quando o edital pede."
    ),
    "IDECAN": (
        "IDECAN: questoes com texto base, cobrando interpretacao e o "
        "conteudo essencial da materia, no estilo de concursos "
        "municipais e estaduais. Distratores que testam a leitura "
        "atenta do texto. Dificuldade MEDIA. Redacao so quando o "
        "edital pede."
    ),
    "CONSULPLAN": (
        "Consulplan: questoes DIRETAS, muito cobradas em concursos "
        "municipais e estaduais, com enunciado objetivo e alternativas "
        "curtas, cobrando a LETRA DA LEI e o conteudo essencial. "
        "Distratores que trocam prazos, competencias e excecoes da "
        "norma. Dificuldade MEDIA a ALTA. COBRA REDACAO / prova "
        "discursiva em muitos concursos."
    ),
    "IADES": (
        "IADES: questoes diretas e objetivas, muito cobradas no "
        "Distrito Federal, com enunciado claro e alternativas curtas, "
        "cobrando a letra da lei e o conteudo essencial. Distratores "
        "que testam o detalhe da norma. Dificuldade MEDIA a ALTA. "
        "COBRA REDACAO / prova discursiva em muitos concursos."
    ),
    "FUNDATEC": (
        "Fundatec: questoes diretas, muito cobradas no Rio Grande do "
        "Sul, com texto base curto, tabela ou grafico, cobrando o "
        "conteudo tecnico do cargo e a norma aplicada. Distratores "
        "com dados proximos e conceitos parecidos. Dificuldade MEDIA "
        "a ALTA. COBRA REDACAO em muitos concursos."
    ),
    "FUMARC": (
        "FUMARC: questoes diretas e objetivas, muito cobradas em Minas "
        "Gerais, com enunciado claro, cobrando a letra da lei, "
        "Portugues e o conteudo essencial. Distratores que trocam um "
        "detalhe da norma ou da gramatica. Dificuldade MEDIA a ALTA. "
        "Redacao so quando o edital pede."
    ),
    "FUNDEP": (
        "FUNDEP: questoes diretas e objetivas, muito cobradas em Minas "
        "Gerais, com texto base e interpretacao, cobrando o conteudo "
        "essencial e a norma. Distratores que misturam o certo com o "
        "quase certo. Dificuldade MEDIA. Redacao so quando o edital "
        "pede."
    ),
    "IBAM": (
        "IBAM: questoes diretas e objetivas, muito cobradas em "
        "concursos municipais, com enunciado claro e alternativas "
        "curtas, cobrando a letra da lei e o conteudo essencial, "
        "sobretudo Direito Administrativo e Municipal. Distratores "
        "simples, que trocam um conceito pelo outro. Dificuldade "
        "MEDIA. Redacao so quando o edital pede."
    ),
    "FEPESE": (
        "FEPESE: questoes diretas e objetivas, muito cobradas em Santa "
        "Catarina, com texto base curto, cobrando o conteudo "
        "especifico do cargo e a norma aplicada. Distratores que "
        "testam a atencao ao detalhe. Dificuldade MEDIA. Redacao so "
        "quando o edital pede."
    ),
    "LEGALLE": (
        "Legalle: questoes diretas e objetivas, muito cobradas no Sul, "
        "com enunciado claro e alternativas curtas, cobrando a LETRA "
        "DA LEI e o conteudo essencial. Distratores que trocam prazos "
        "e excecoes da norma. Dificuldade MEDIA. Redacao so quando o "
        "edital pede."
    ),
    "OBJETIVA": (
        "Objetiva: questoes diretas e objetivas, muito cobradas no Sul, "
        "com enunciado curto e alternativas curtas, cobrando o "
        "conteudo essencial da materia. Distratores simples, que "
        "trocam um conceito pelo outro. Dificuldade MEDIA. Redacao so "
        "quando o edital pede."
    ),
    "FAUEL": (
        "FAUEL: questoes diretas e objetivas, muito cobradas no Parana, "
        "com texto base curto e interpretacao, cobrando Portugues e o "
        "conteudo essencial do cargo. Distratores que testam a leitura "
        "atenta. Dificuldade MEDIA. Redacao so quando o edital pede."
    ),
}
# Apelidos que o usuario pode digitar e que caem no perfil certo.
APELIDOS_BANCA = {
    "CEBRASPE": "CESPE",
    "CESPE/CEBRASPE": "CESPE",
    "INSTITUTO AOCP": "AOCP",
    "INSTITUTO CONSULPLAN": "CONSULPLAN",
    "CONSULPLAN": "CONSULPLAN",
    "FUNDACAO CESGRANRIO": "CESGRANRIO",
}
# Bancas que cobram redacao / prova discursiva com frequencia.
# As demais so cobram quando o edital do concurso pede - nesse caso
# o usuario marca "esta banca cobra redacao" na tela do Concurso.
BANCAS_COM_REDACAO = {
    "CESPE", "FGV", "FCC", "VUNESP", "AOCP", "CESGRANRIO",
    "CONSULPLAN", "IADES", "FUNDATEC",
}
PERFIL_BANCA_PADRAO = (
    "Banca de concurso publico: questoes no estilo e na dificuldade "
    "de concurso de verdade - texto base, interpretacao e aplicacao "
    "da norma, com distratores plausiveis. Dificuldade MEDIA a ALTA, "
    "nunca questao basica de escola. Redacao so quando o edital pede."
)


def _chave_banca(banca):
    # Normaliza o nome digitado para a chave do perfil, se houver.
    if not banca:
        return None
    texto = str(banca).upper().strip()
    if texto in APELIDOS_BANCA:
        return APELIDOS_BANCA[texto]
    for chave in PERFIS_BANCA:
        if chave in texto:
            return chave
    return None


def _perfil_banca(banca):
    # Descricao do estilo/dificuldade da banca, ou o perfil padrao
    # (quando o usuario digita uma banca que nao esta na lista).
    chave = _chave_banca(banca)
    if chave:
        return PERFIS_BANCA[chave]
    return PERFIL_BANCA_PADRAO


def _cobra_redacao(banca):
    # True se a banca cobra redacao com frequencia. Banca fora da
    # lista: False - o usuario marca a caixa na tela, se o edital
    # do concurso dele pedir redacao.
    chave = _chave_banca(banca)
    return bool(chave and chave in BANCAS_COM_REDACAO)


def _lista_bancas():
    # Lista das bancas com perfil especifico, para a tela e a API.
    return [
        {"banca": chave, "redacao": chave in BANCAS_COM_REDACAO}
        for chave in PERFIS_BANCA
    ]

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


# --- CORRECAO DE REDACAO POR FOTO (atualizacao da v4, estuda.com) ---
# Modelo com visao (GPT-5, ~US$ 0,019/redacao no pipeline em 2 passos)
# e limite diario em memoria, sem login: o limite POR PLANO (Aluno 4,
# Professor 10, Concurseiro 4 redacoes/mes) so pode ser cobrado por
# usuario quando houver login (fev/2027). Sem login, vale o teto diario
# global abaixo, para o custo nao estourar. Nunca escreva chave aqui.
REDACAO_MODELO = os.getenv("REDACAO_MODEL", "gpt-5")
REDACAO_LIMITE_DIA = int(os.getenv("REDACAO_LIMITE_DIA", "20"))
REDACAO_CUSTO_USD = 0.019
REDACAO_LIMITE_MENSAL_PLANO = {"aluno": 4, "professor": 10, "concurseiro": 4}
REDACAO_TAMANHO_MAX_MB = 10
_REDACAO_CONTADOR = {"data": None, "total": 0}

app = FastAPI(title="Banco de Provas Brasil")

# Login (v4): cria as contas de admin do Erick e do Bita a partir do
# .env, se ADMIN_EMAIL_*/ADMIN_SENHA_* estiverem definidos. Nunca
# quebra a inicializacao: se o .env estiver errado, o site sobe
# mesmo assim, so sem as contas de admin.
try:
    auth_mod.bootstrap_admins()
except Exception:
    pass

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
<url><loc>https://www.bancodeprovasbrasil.com.br/corrigir-provas</loc><priority>0.8</priority></url>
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
def download_prova(request: Request, token: str = ""):
    _usuario, erro = _verificar_acesso_pago(request, token)
    if erro:
        return erro
    caminho = BASE_DIR / "prova_final.txt"
    if caminho.exists():
        return FileResponse(caminho, filename="PROVA_PRONTA_EDITAR.txt")
    return PlainTextResponse("Gere uma prova primeiro!")


# ------------------------------------------------------- geracao (lotes de 10)

# --- NIVEL DE DIFICULDADE (correcao v4, 11/12/2026, relato do Brian/Bita) ---
# O QUE ESTAVA ERRADO: o parametro `nivel` NAO era dificuldade - era a
# TURMA (1o ano, 2o ano, 3o ano...). Nao existia nenhuma escolha de
# dificuldade, e o prompt sempre misturava 3 faceis / 4 medias / 3
# dificeis, com TEXTO BASE de apenas 100-130 palavras. Na pratica a IA
# entregava questoes curtas, faceis, com a resposta copiada do texto.
# MEDICAO NO BANCO REAL (banco_enem.json, 2.538 questoes 2009-2023):
# enunciado+pergunta tem media 105 palavras / 684 caracteres, mediana
# 100 palavras / 645 caracteres; Linguagens: media 149 palavras /
# 938 caracteres (p90: 190 palavras / 1.195 caracteres); 441 questoes
# tem mais de 1.000 caracteres. Ou seja, o ENEM real e LONGO e pede
# interpretacao - e o prompt antigo pedia metade disso, no maximo.
# CORRECAO: `dificuldade` passa a ser um parametro real (Facil / Media /
# Dificil / Mista), escolhido pelo professor na tela, e o modo ENEM
# passa a ter regra propria de texto longo. Sem criar v5.
def _normalizar_dificuldade(valor):
    """Normaliza a dificuldade pedida: facil/media/dificil/mista/enem."""
    if not valor:
        return None
    v = str(valor).strip().lower()
    v = v.replace("á", "a").replace("é", "e").replace("í", "i")
    if v in ("facil", "fácil", "easy"):
        return "facil"
    if v in ("media", "média", "medio", "médio", "medium"):
        return "media"
    if v in ("dificil", "difícil", "dificil ", "hard"):
        return "dificil"
    if v in ("mista", "misturada", "mix"):
        return "mista"
    if v in ("enem",):
        return "enem"
    return None


def _palavras(texto):
    return len(str(texto or "").split())


def _resposta_explicita_no_texto(bloco_texto):
    """Checagem usada nos testes (nao bloqueia a geracao ao vivo):
    True se a alternativa correta parece copiada literalmente do
    texto base. Compara a alternativa do gabarito com o TEXTO BASE:
    se uma frase longa (>= 8 palavras) da alternativa aparece
    identica no texto base, a resposta estava explicita."""
    import re as _re
    texto = str(bloco_texto or "")
    m_base = _re.search(r"(?im)^TEXTO BASE:\s*(.*?)(?=^PERGUNTA:)", texto,
                        _re.S)
    m_gab = _re.search(r"(?im)^GABARITO:\s*([A-E])", texto)
    if not m_base or not m_gab:
        return False
    base = m_base.group(1).lower()
    letra = m_gab.group(1)
    m_alt = _re.search(r"(?im)^" + letra + r"\)\s*(.*)$", texto)
    if not m_alt:
        return False
    alt = m_alt.group(1).strip().lower()
    palavras = alt.split()
    if len(palavras) >= 8 and alt in base:
        return True
    # frase longa da alternativa dentro do texto base
    for i in range(len(palavras) - 7):
        frase = " ".join(palavras[i:i + 8])
        if frase and frase in base:
            return True
    return False


def _montar_prompt(materia, nivel, tema, inicio, fim, adaptada, seed,
                   subtipos_exigidos=None, subtipos_usados=None,
                   subtipos_lista=None, perfil_banca=None,
                   total_questoes=None, dificuldade=None):
    quantidade = fim - inicio + 1
    # total_questoes e o tamanho da prova inteira (ex.: 45 numa area
    # do ENEM). Sem ele, usa-se o tamanho deste lote.
    # Dificuldade efetiva: o que o professor escolheu, ou ENEM quando
    # a materia/nivel e ENEM. Sem escolha, mantem a mistura antiga.
    modo_dif = _normalizar_dificuldade(dificuldade)
    if not modo_dif and str(nivel).strip().upper() == "ENEM":
        modo_dif = "enem"
    if adaptada:
        instrucao = (
            "MODO PROVA ADAPTADA / LEVE: TEXTO CURTO de 3-4 linhas, "
            "40-60 palavras, frases curtas e simples."
        )
    elif modo_dif == "enem":
        # ENEM real (medido no banco 2009-2023): media 105 palavras,
        # Linguagens 149 palavras, p90 190 palavras. O prompt antigo
        # pedia 100-130 palavras e a IA entregava menos ainda.
        instrucao = (
            "MODO ENEM - TEXTO LONGO OBRIGATORIO: cada questao tem um "
            "TEXTO BASE de 150 a 250 palavras (Linguagens e Humanas: "
            "180 a 280 palavras; Matematica e Natureza: 120 a 200 "
            "palavras, com dados/tabela quando o tema pedir). O texto "
            "deve ser um trecho contextualizado - artigo, cronica, "
            "documento historico, texto cientifico ou literario, com "
            "autor e fonte indicados no fim - e a pergunta deve exigir "
            "interpretacao, inferencia ou analise desse texto. NUNCA "
            "questao curta de 2-3 linhas nem pergunta que se responde "
            "sem ler o texto. Pelo menos 1 em cada 3 questoes usa DOIS "
            "textos (TEXTO I e TEXTO II) para comparar."
        )
    elif modo_dif == "facil":
        instrucao = (
            "MODO FACIL: TEXTO BASE CURTO de 40 a 70 palavras, pergunta "
            "direta sobre o conceito central, alternativas curtas. "
            "Nivel de 2o ano do Ensino Medio no maximo: pratico, "
            "objetivo, sem interpretacao complexa."
        )
    elif modo_dif == "media":
        instrucao = (
            "MODO MEDIO: TEXTO BASE de 90 a 140 palavras, pergunta de "
            "interpretacao moderada: o aluno precisa entender o texto "
            "e aplicar o conceito, nao so localizar uma palavra."
        )
    elif modo_dif == "dificil":
        instrucao = (
            "MODO DIFICIL: TEXTO BASE LONGO E DENSO de 180 a 280 "
            "palavras, nivel Machado de Assis / ENEM dificil: texto "
            "literario classico, artigo denso ou documento complexo, "
            "com linguagem elaborada, ironia, subentendido ou dados "
            "para analisar. A pergunta exige analise, inferencia e "
            "comparacao - nunca localizacao de informacao."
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
    # A lista de subtipos pode vir do tema (ex.: Figuras de Linguagem)
    # ou da area do ENEM (subtipos_lista, ex.: os 25 de Linguagens).
    # Sem ela, o prompt nao dizia a IA quais subtipos existem.
    conhecidos = subtipos_lista or _subtipos_conhecidos_para_tema(tema)
    total = total_questoes or quantidade
    _, max_rep_prompt = _regras_cobertura(total)
    if conhecidos:
        lista = ", ".join(conhecidos)
        if total <= 12:
            regra_rep = (
                "Cada questao DEVE tratar de UM subtipo DIFERENTE. "
                "NUNCA repita o mesmo subtipo nesta prova."
            )
        elif total <= 30:
            regra_rep = (
                "Cada questao DEVE tratar de um subtipo, distribuindo "
                "as questoes por TODA a lista acima. No maximo 2 "
                "questoes com o mesmo subtipo."
            )
        else:
            # Provas grandes (45+): repetir e normal e necessario -
            # Linguagens tem poucos subtipos de verdade e interpretacao
            # de texto e o coracao do ENEM. O que nao pode e a prova
            # inteira ser so 2 ou 3 subtipos.
            regra_rep = (
                "Distribua as questoes por TODA a lista acima, "
                "incluindo os subtipos menos obvios. Pode repetir um "
                f"subtipo, no maximo {max_rep_prompt} questoes com o "
                "mesmo subtipo nesta prova (interpretacao de texto, "
                "por exemplo, vai se repetir - e normal). O que nao "
                "pode e a prova inteira ser so com os 2 ou 3 subtipos "
                "mais faceis."
            )
        regra_cobertura = (
            "COBERTURA OBRIGATORIA DOS SUBTIPOS: este tema tem varios "
            f"subtipos: {lista}. "
            + regra_rep + " "
            "Cada questao com um TEXTO BASE diferente, sobre o subtipo dela."
        )
    else:
        if total <= 12:
            regra_rep = (
                "planeje subtipos/subtopicos DIFERENTES dentro do tema, um "
                "para cada questao. NUNCA repita o mesmo subtipo/subtopico."
            )
        elif total <= 30:
            regra_rep = (
                "planeje subtipos/subtopicos DIFERENTES dentro do tema, um "
                "para cada questao. No maximo 2 questoes com o mesmo subtipo."
            )
        else:
            regra_rep = (
                "planeje subtipos/subtopicos DIFERENTES dentro do tema e "
                "distribua as questoes por eles. Pode repetir um subtipo, "
                f"no maximo {max_rep_prompt} vezes nesta prova. Nao faca "
                "a prova inteira sobre um unico subtipo do tema."
            )
        regra_cobertura = (
            "COBERTURA OBRIGATORIA DOS SUBTIPOS: antes de escrever, "
            + regra_rep
        )
    if subtipos_exigidos:
        regra_cobertura += (
            "\nNESTE LOTE, use SOMENTE estes subtipos, um por questao: "
            + ", ".join(subtipos_exigidos) + "."
        )
    if subtipos_usados:
        if total <= 12:
            regra_cobertura += (
                "\nSUBTIPOS JA USADOS NOS LOTES ANTERIORES (NAO repita nenhum "
                "deles neste lote): " + ", ".join(subtipos_usados) + "."
            )
        else:
            # Em provas grandes nao da para proibir a repeticao: a
            # lista tem 25 subtipos e a prova tem 45 questoes. So
            # pede para preferir os ainda nao usados.
            regra_cobertura += (
                "\nSUBTIPOS JA USADOS NOS LOTES ANTERIORES: "
                + ", ".join(subtipos_usados) + ". "
                "Prefira subtipos ainda nao usados neste lote, mas pode "
                "repetir um subtipo ja usado se for preciso para "
                "completar o lote, respeitando o maximo de repeticoes "
                "da regra acima."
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
    # REGRA ANTI-RESPOSTA-EXPLICITA (vale para todos os modos, menos
    # adaptada): era o defeito relatado pelo Brian - a resposta estava
    # dentro da propria questao. A correta nunca pode ser frase copiada
    # do texto base, nem a unica alternativa que repete a palavra-chave
    # do enunciado.
    regra_anti_resposta = (
        "REGRA ANTI-RESPOSTA-EXPLICITA - OBRIGATORIA: a alternativa "
        "correta NUNCA pode ser uma frase copiada do texto base, nem "
        "a unica alternativa que repete as palavras do enunciado. "
        "Quem ler SO a pergunta, sem o texto base, NAO pode acertar. "
        "Quem ler o texto correndo tambem nao: a resposta exige "
        "interpretar, inferir, relacionar duas ideias ou aplicar o "
        "conceito a um caso novo. Os distratores devem ser plausiveis: "
        "use ideias do proprio texto, mas invertendo, generalizando "
        "demais ou trocando a causa pelo efeito - nunca absurdos "
        "obvios que se eliminam sem pensar."
    )
    if adaptada:
        regra_dificuldade = (
            "DIFICULDADE ADAPTADA: perguntas simples e diretas, com "
            "frases curtas, mas a resposta nao pode ser uma copia "
            "literal do texto base - o aluno precisa entender, nao "
            "so copiar. Varie o formato mesmo na prova adaptada."
        )
    elif modo_dif == "enem":
        regra_dificuldade = (
            "DIFICULDADE ENEM - OBRIGATORIA: TODAS as questoes deste "
            "lote sao de nivel ENEM de verdade: em cada lote de 10, "
            "cerca de 7 DIFICEIS e 3 MEDIAS, NENHUMA FACIL. Escreva "
            "em cada questao, logo apos a linha SUBTIPO:, uma linha "
            "exatamente assim: DIFICULDADE: Media ou DIFICULDADE: "
            "Dificil. A pergunta e sempre de interpretacao, inferencia "
            "ou analise: 'o texto sugere', 'depreende-se', 'a funcao "
            "do trecho e', 'a relacao entre os textos e' - nunca "
            "'segundo o texto, qual e...'. " + regra_anti_resposta
        )
    elif modo_dif in ("facil", "media", "dificil"):
        rotulo = {"facil": "Facil", "media": "Media",
                  "dificil": "Dificil"}[modo_dif]
        plural = {"facil": "FACEIS", "media": "MEDIAS",
                  "dificil": "DIFICEIS"}[modo_dif]
        regra_dificuldade = (
            f"DIFICULDADE ESCOLHIDA PELO PROFESSOR - OBRIGATORIA: "
            f"TODAS as questoes deste lote sao {plural}, sem "
            f"misturar outros niveis. Escreva em cada questao, logo "
            f"apos a linha SUBTIPO:, uma linha exatamente assim: "
            f"DIFICULDADE: {rotulo}. "
            + regra_anti_resposta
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
            "e ANALISE, nao so localizar informacao no texto. "
            + regra_anti_resposta + " "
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
DIFICULDADE PEDIDA: {modo_dif or "mista (3 faceis / 4 medias / 3 dificeis)"}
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
   uma de um subtipo, seguindo a regra de cobertura acima.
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


def _regras_cobertura(quantidade):
    """Minimo de subtipos diferentes e maximo de repeticoes, por tamanho.

    A regra da v2 (1 subtipo por questao, no maximo 2 repeticoes)
    funciona ate 12 questoes, mas e impossivel numa area de 45 do
    ENEM: Linguagens tem poucos subtipos de verdade e interpretacao
    de texto vai se repetir - 23 subtipos em 45 questoes, com ate 6
    do mesmo subtipo, ja e uma boa variedade. Por isso:
    - ate 12 questoes: 1 subtipo por questao, sem repetir;
    - 13 a 30: metade dos subtipos tem de ser diferente, max. 2 rep.;
    - 31 a 60 (area do ENEM, 45): min. 15 subtipos (25 se 60), max. 6 rep.;
    - acima de 60: min. 30 subtipos, max. 6 repeticoes.
    Devolve (distintos_min, max_rep).
    """
    if quantidade <= 12:
        return quantidade, 1
    if quantidade <= 30:
        return (quantidade + 1) // 2, 2
    if quantidade <= 45:
        return 15, 6
    if quantidade <= 60:
        return 25, 6
    return 30, 6


def _regras_cobertura_relaxada(quantidade, tentativa):
    """Minimo de subtipos e maximo de repeticoes por tentativa.

    Correcao de 09/12/2026 (v4, sem criar v5): antes, a prova era
    recusada inteira na primeira vez que a IA repetia subtipos demais
    e o usuario tinha de clicar em "gerar" de novo. Agora o servidor
    tenta sozinho ate 3 vezes, afrouxando um pouco a cada tentativa:
    - tentativa 1: regra rigida de sempre (_regras_cobertura);
    - tentativa 2: minimo de subtipos cai (ex.: 10 questoes: de 10
      para 6 subtipos diferentes) e aceita 1 repeticao a mais;
    - tentativa 3: aceita o melhor resultado gerado, desde que passe
      no piso de seguranca (_piso_aceitacao_melhor) e o gabarito
      possa ser equilibrado. Nunca entrega prova fora do tema nem
      com o gabarito todo na mesma letra.
    """
    distintos_min, max_rep = _regras_cobertura(quantidade)
    if tentativa <= 1:
        return distintos_min, max_rep
    if tentativa == 2:
        if quantidade <= 12:
            distintos_min = max(3, (quantidade * 3) // 5)
        elif quantidade <= 30:
            distintos_min = max(3, (quantidade * 2) // 5)
        elif quantidade <= 45:
            distintos_min = 12
        elif quantidade <= 60:
            distintos_min = 20
        else:
            distintos_min = 24
        return distintos_min, max_rep + 1
    # Tentativa 3: o piso de aceitacao e decidido por
    # _piso_aceitacao_melhor; aqui devolve-se o mesmo minimo da
    # tentativa 2, para o _gerar_blocos nao desistir antes da hora.
    return _regras_cobertura_relaxada(quantidade, 2)


def _piso_aceitacao_melhor(quantidade):
    """Piso minimo para aceitar o melhor resultado na 3a tentativa.

    Devolve (distintos_min, max_rep). Abaixo disso a prova NAO e
    entregue nem na 3a tentativa: e pouco variada demais para vender.
    Ex.: 10 questoes precisam de pelo menos 3 subtipos diferentes
    e no maximo 4 questoes do mesmo subtipo; 45 questoes, pelo
    menos 11 subtipos e no maximo 8 do mesmo.
    """
    return max(3, quantidade // 4), _regras_cobertura(quantidade)[1] + 2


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
                subtipos_lista=None, perfil_banca=None,
                total_questoes=None, dificuldade=None):
    seed = random.randint(1000, 999999)
    prompt = _montar_prompt(
        materia, nivel, tema, inicio, fim, adaptada, seed,
        subtipos_exigidos=subtipos_exigidos,
        subtipos_usados=subtipos_usados,
        subtipos_lista=subtipos_lista,
        perfil_banca=perfil_banca,
        total_questoes=total_questoes,
        dificuldade=dificuldade,
    )
    # Textos longos (ENEM/Dificil: 150-280 palavras/questao) nao cabem
    # no limite antigo de 4000 tokens por lote de 10 - a IA cortava
    # as ultimas questoes ou encurtava o texto. Limite maior por modo.
    _modo = _normalizar_dificuldade(dificuldade)
    if not _modo and str(nivel).strip().upper() == "ENEM":
        _modo = "enem"
    _max_tokens = 12000 if _modo in ("enem", "dificil") else 8000
    r = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=_max_tokens,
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


# Ultima geracao aceita com a variedade relaxada da 3a tentativa?
# (ver _gerar_blocos: o retorno continua sendo a tupla de 3 valores
# de sempre, e este sinalizador diz a _gerar_prova_completa se deve
# avisar o professor na conferencia.)
_ULTIMA_GERACAO_RELAXADA = False


def _gerar_blocos(client, materia, nivel, tema, quantidade, adaptada,
                  subtipos_lista=None, on_progress=None, perfil_banca=None,
                  tentativa=1, dificuldade=None):
    """Gera os blocos de questoes em lotes de 10 e valida tudo.

    Devolve (blocos, contagem_gabarito, subtipos_unicos). Nunca devolve
    prova parcial nem repetitiva em silencio: se faltar questao ou
    subtipo, tenta completar/substituir; se ainda assim nao cobrir o
    suficiente, levanta RuntimeError claro. `on_progress(feitas, total, mensagem)`
    e chamado apos cada lote, para a tela mostrar o progresso.
    `tentativa` (1 a 3) afrouxa a regra de cobertura a cada vez
    (ver _regras_cobertura_relaxada). Quem chama esta funcao direto
    deve usar _gerar_blocos_com_retentativas, que tenta ate 3 vezes
    sozinho; esta funcao sozinha e UMA tentativa. Quando levanta
    RuntimeError por cobertura, a excecao carrega `melhor_blocos`
    com a melhor prova gerada ate ali, para o retentador decidir se
    aceita o melhor resultado na 3a tentativa.
    """
    if on_progress:
        on_progress(0, quantidade,
                    f"Gerando... tentativa {tentativa} de 3")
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
            total_questoes=quantidade,
            dificuldade=dificuldade,
        )
        if not lote:
            lote = _gerar_lote(
                client, materia, nivel, tema, inicio, fim, adaptada,
                subtipos_usados=subtipos_usados or None,
                subtipos_lista=subtipos_lista,
                perfil_banca=perfil_banca,
                total_questoes=quantidade,
                dificuldade=dificuldade,
            )
        coletados.extend(lote)
        for item in lote:
            if item.get("subtipo") and item["subtipo"] not in subtipos_usados:
                subtipos_usados.append(item["subtipo"])
        if on_progress:
            on_progress(len(coletados), quantidade,
                        f"Geradas {len(coletados)} de {quantidade} questoes")
        inicio = fim + 1

    # Se faltar questao, completa so o que falta (regeneracao
    # parcial, nao a prova inteira) — ate 2 tentativas de completar.
    for _completar in range(2):
        if len(coletados) >= quantidade:
            break
        faltam = quantidade - len(coletados)
        inicio = len(coletados) + 1
        fim = inicio + faltam - 1
        lote = _gerar_lote(
            client, materia, nivel, tema, inicio, fim, adaptada,
            subtipos_usados=subtipos_usados or None,
            subtipos_lista=subtipos_lista,
            perfil_banca=perfil_banca,
            total_questoes=quantidade,
            dificuldade=dificuldade,
        )
        coletados.extend(lote)
        for item in lote:
            if item.get("subtipo") and item["subtipo"] not in subtipos_usados:
                subtipos_usados.append(item["subtipo"])
        if on_progress:
            on_progress(len(coletados), quantidade,
                        f"Geradas {len(coletados)} de {quantidade} questoes")

    if len(coletados) < quantidade:
        erro = RuntimeError(
            f"A IA gerou apenas {len(coletados)} de {quantidade} questoes "
            f"de {materia}. Nenhuma prova parcial foi entregue. "
            f"(tentativa {tentativa} de 3)"
        )
        erro.melhor_blocos = list(coletados)
        raise erro
    coletados = coletados[:quantidade]

    # --- Cobertura por tamanho da prova (correcao da v4, 08/12/2026) ---
    # A regra da v2 (1 subtipo por questao, max. 2 repeticoes) e
    # impossivel numa area de 45 do ENEM: 23 subtipos em 45 questoes,
    # com ate 6 do mesmo subtipo, ja e boa variedade. Ver
    # _regras_cobertura: ate 12 questoes a regra antiga continua;
    # 45 questoes aceitam min. 15 subtipos e max. 6 repeticoes.
    conhecidos = subtipos_lista or _subtipos_conhecidos_para_tema(tema)
    if conhecidos:
        distintos_min, max_rep = _regras_cobertura_relaxada(
            quantidade, tentativa)
    else:
        # Sem lista de subtipos conhecidos, o minimo e proporcional
        # ao tamanho e tambem afrouxa a cada tentativa.
        base = max(1, (quantidade * 4 + 4) // 5)
        if tentativa == 2:
            base = max(1, (quantidade * 3) // 5)
        elif tentativa >= 3:
            base = max(1, (quantidade * 3) // 5)
        distintos_min = base
        _, max_rep = _regras_cobertura_relaxada(quantidade, tentativa)
    distintos, rep, unicos = _avaliar_cobertura(coletados, quantidade, tema)

    def _trocar_repetidas():
        """Gera de novo, uma por uma, as questoes que passaram do
        maximo de repeticoes, pedindo um subtipo que ainda falta.
        Cada chamada usa seed diferente (o _gerar_lote sorteia um
        seed novo), entao a IA varia a cada tentativa. Devolve True
        se trocou ao menos uma questao."""
        trocou = False
        _d, _r, _u = _avaliar_cobertura(coletados, quantidade, tema)
        vistos = {}
        for idx, item in enumerate(coletados):
            sub = item.get("subtipo")
            if not sub:
                continue
            vistos[sub] = vistos.get(sub, 0) + 1
            # Troca a questao se ela passou do maximo de repeticoes
            # OU se a prova ainda tem poucos subtipos diferentes e
            # esta questao e uma copia de um subtipo ja usado
            # (regeneracao parcial: so as que faltam, nao a prova
            # inteira). E isso que faltava antes: quando a IA vinha
            # com 5 subtipos em 10 questoes, cada um 2 vezes, nenhuma
            # questao passava do maximo e nada era trocado — a prova
            # era recusada inteira sem tentar completar a variedade.
            precisa_trocar = vistos[sub] > max_rep or (
                _d < distintos_min and vistos[sub] > 1
            )
            if precisa_trocar:
                faltantes = (
                    [s for s in conhecidos if s not in _u]
                    if conhecidos else None
                )
                reposicao = _gerar_lote(
                    client, materia, nivel, tema, idx + 1, idx + 1, adaptada,
                    subtipos_exigidos=faltantes[:1] if faltantes else None,
                    subtipos_usados=_u,
                    subtipos_lista=subtipos_lista,
                    perfil_banca=perfil_banca,
                    total_questoes=quantidade,
                )
                if reposicao:
                    novo = reposicao[0]
                    # Quando o que falta e VARIEDADE (poucos subtipos
                    # diferentes), so aceita a troca se ela trouxer um
                    # subtipo NOVO — trocar um repetido por outro
                    # subtipo ja usado nao aumenta a variedade e era
                    # o que fazia a reposicao girar em falso. Quando
                    # o problema e so repeticao demais, aceita tambem
                    # um subtipo ja usado, desde que seja diferente
                    # do que esta sendo trocado (baixa a repeticao).
                    if _d < distintos_min:
                        aceita = bool(
                            novo.get("subtipo")
                            and novo["subtipo"] not in _u)
                    else:
                        aceita = bool(novo.get("subtipo") and (
                            novo["subtipo"] not in _u
                            or novo["subtipo"] != sub
                        ))
                    if aceita:
                        coletados[idx] = novo
                        trocou = True
                        if novo["subtipo"] not in _u:
                            _u.append(novo["subtipo"])
                        if novo["subtipo"] not in subtipos_usados:
                            subtipos_usados.append(novo["subtipo"])
        return trocou

    # Tentativa inicial + ate 2 tentativas extras, so nas questoes
    # que repetiram demais (nao gera a prova inteira de novo).
    for _tentativa in range(3):
        distintos, rep, unicos = _avaliar_cobertura(
            coletados, quantidade, tema
        )
        if distintos >= distintos_min and rep <= max_rep:
            break
        if not _trocar_repetidas():
            break
        if on_progress:
            on_progress(
                len(coletados), quantidade,
                f"Ajustando a variedade da prova "
                f"(tentativa {_tentativa + 1} de 3)",
            )
    distintos, rep, unicos = _avaliar_cobertura(coletados, quantidade, tema)

    # --- Cobertura minima: so desiste depois das 3 tentativas ---
    # Antes, a prova era recusada aqui, na primeira falha, e o
    # usuario tinha de clicar em "gerar" de novo. Agora quem chama
    # e _gerar_blocos_com_retentativas (3 tentativas sozinho); esta
    # funcao so levanta o erro, com a melhor prova ate ali anexada
    # (erro.melhor_blocos), para o retentador decidir.
    # Na 3a tentativa, aceita-se o melhor resultado, desde que passe
    # no piso de seguranca: variedade minima e gabarito equilibrado
    # (o _equilibrar_gabarito, logo abaixo, garante no maximo 2
    # respostas seguidas com a mesma letra). Nunca se entrega prova
    # fora do tema — as questoes geradas aqui ja passaram pelo
    # filtro de tema do prompt — nem com o gabarito todo igual.
    variedade_relaxada = False
    if distintos < distintos_min or rep > max_rep:
        piso_distintos, piso_rep = _piso_aceitacao_melhor(quantidade)
        if (tentativa >= 3 and len(coletados) >= quantidade
                and distintos >= piso_distintos and rep <= piso_rep):
            variedade_relaxada = True
        else:
            erro = RuntimeError(
                f"A IA nao conseguiu cobrir o tema com variedade suficiente "
                f"na tentativa {tentativa} de 3: "
                f"foram {distintos} subtipo(s) diferente(s) em {quantidade} "
                f"questoes de {materia} ({tema or 'sem tema'}), "
                f"com ate {rep} questao(oes) do mesmo subtipo. "
                f"Para uma prova de {quantidade} questoes, o minimo nesta "
                f"tentativa era {distintos_min} subtipo(s) diferente(s) "
                f"e no maximo {max_rep} questao(oes) do mesmo subtipo. "
                f"Subtipos que apareceram: {', '.join(unicos) if unicos else 'nenhum identificado'}. "
                "Nenhuma prova repetitiva foi entregue."
            )
            erro.melhor_blocos = list(coletados)
            raise erro

    coletados = _equilibrar_gabarito(coletados)
    # O gabarito equilibrado nunca pode ter 3 seguidas iguais: se,
    # mesmo depois do equilibrador, houver tripla, nao entrega.
    _letras = [b["gabarito"] for b in coletados]
    if any(_letras[i - 2] == _letras[i - 1] == _letras[i]
           for i in range(2, len(_letras))):
        erro = RuntimeError(
            "A IA gerou uma prova cujo gabarito nao pode ser equilibrado "
            f"(tentativa {tentativa} de 3). Nenhuma prova foi entregue."
        )
        erro.melhor_blocos = list(coletados)
        raise erro
    contagem = _contagem_gabarito(coletados)
    _distintos, _rep, subtipos_unicos = _avaliar_cobertura(
        coletados, quantidade, tema
    )
    # Comunica ao retentador / a _gerar_prova_completa se a variedade
    # foi aceita com o piso relaxado da 3a tentativa (o retorno desta
    # funcao continua sendo a tupla de 3 valores de sempre).
    global _ULTIMA_GERACAO_RELAXADA
    _ULTIMA_GERACAO_RELAXADA = variedade_relaxada
    return coletados, contagem, subtipos_unicos


def _gerar_blocos_com_retentativas(client, materia, nivel, tema,
                                   quantidade, adaptada, subtipos_lista=None,
                                   on_progress=None, perfil_banca=None,
                                   dificuldade=None):
    """Tenta gerar a prova ate 3 vezes, SOZINHO, sem o usuario clicar
    de novo. Correcao de 09/12/2026 (v4, sem criar v5).

    - Tentativa 1: regra rigida de cobertura.
    - Tentativa 2: minimo de subtipos afrouxado (ex.: 10 questoes:
      de 10 para 6 subtipos diferentes).
    - Tentativa 3: aceita o melhor resultado gerado, desde que passe
      no piso de seguranca (pelo menos 3 subtipos em 10 questoes,
      gabarito equilibrado, no maximo 2 seguidas iguais, questoes
      no tema). A tela mostra "Gerando... tentativa 2 de 3" e
      "tentativa 3 de 3" enquanto isso, nunca um erro seco na
      primeira falha.
    Devolve (blocos, contagem_gabarito, subtipos_unicos, info), onde
    info = {"tentativas": N, "variedade_relaxada": bool}. So levanta
    RuntimeError depois das 3 tentativas falharem — e a mensagem diz
    isso, com o que a IA conseguiu e o que tentar (tema mais
    especifico ou menos questoes). Prova com menos questoes que o
    pedido nunca e entregue: quantidade incompleta e falha, nao
    entrega parcial.
    """
    melhor_blocos = None
    melhor_pontos = -1
    ultimo_erro = None
    for tentativa in (1, 2, 3):
        if on_progress:
            on_progress(0, quantidade,
                        f"Gerando... tentativa {tentativa} de 3")
        try:
            blocos, contagem, subtipos = _gerar_blocos(
                client, materia, nivel, tema, quantidade, adaptada,
                subtipos_lista=subtipos_lista, on_progress=on_progress,
                perfil_banca=perfil_banca, tentativa=tentativa,
                dificuldade=dificuldade,
            )
            return blocos, contagem, subtipos, {
                "tentativas": tentativa,
                "variedade_relaxada": bool(
                    globals().get("_ULTIMA_GERACAO_RELAXADA", False)),
            }
        except RuntimeError as e:
            ultimo_erro = e
            candidatos = getattr(e, "melhor_blocos", None) or []
            if len(candidatos) >= quantidade:
                distintos, rep, _u = _avaliar_cobertura(
                    candidatos, quantidade, tema)
                pontos = distintos * 10 - rep
                if pontos > melhor_pontos:
                    melhor_pontos = pontos
                    melhor_blocos = list(candidatos)
            if on_progress:
                on_progress(0, quantidade,
                            f"Gerando... tentativa {tentativa} de 3 "
                            "nao cobriu o tema — tentando de novo "
                            "sozinho, sem voce clicar em nada.")
    # As 3 tentativas falharam. Aceita o melhor resultado, se ele
    # passar no piso de seguranca (e o que a 3a tentativa faria);
    # senao, erro claro dizendo que foram 3 tentativas automaticas.
    if melhor_blocos is not None:
        distintos, rep, unicos = _avaliar_cobertura(
            melhor_blocos, quantidade, tema)
        piso_distintos, piso_rep = _piso_aceitacao_melhor(quantidade)
        if distintos >= piso_distintos and rep <= piso_rep:
            melhor_blocos = _equilibrar_gabarito(melhor_blocos)
            letras = [b["gabarito"] for b in melhor_blocos]
            sem_tripla = not any(
                letras[i - 2] == letras[i - 1] == letras[i]
                for i in range(2, len(letras)))
            if sem_tripla:
                contagem = _contagem_gabarito(melhor_blocos)
                _d, _r, subtipos = _avaliar_cobertura(
                    melhor_blocos, quantidade, tema)
                return melhor_blocos, contagem, subtipos, {
                    "tentativas": 3, "variedade_relaxada": True}
    raise RuntimeError(
        "A IA tentou gerar a prova 3 vezes sozinha e nao conseguiu "
        "cobrir o tema com variedade suficiente. "
        f"Na melhor tentativa foram {melhor_blocos and len(set(b.get('subtipo') for b in melhor_blocos if b.get('subtipo'))) or 0} "
        "subtipo(s) diferente(s). Nenhuma prova foi entregue. "
        "Tente um tema mais especifico ou menos questoes. "
        f"(Ultimo erro: {ultimo_erro})"
    )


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
                          subtipos_lista=None, perfil_banca=None,
                          on_progress=None, dificuldade=None):
    """Gera em lotes de 10, valida quantidade, cobertura e gabarito.

    Nunca devolve prova parcial nem repetitiva em silencio: se faltar
    questao ou subtipo, tenta completar/substituir; se ainda assim
    nao cobrir o suficiente, levanta erro claro. `on_progress` (v4,
    10/12/2026, barra de progresso) e repassado para
    _gerar_blocos_com_retentativas e chamado a cada lote, para a tela
    mostrar feitas/total e a tentativa atual.
    """
    client = _get_client()
    coletados, contagem, subtipos_unicos, info = \
        _gerar_blocos_com_retentativas(
            client, materia, nivel, tema, quantidade, adaptada,
            subtipos_lista=subtipos_lista, perfil_banca=perfil_banca,
            on_progress=on_progress, dificuldade=dificuldade,
        )
    prova_aluno, gabarito_texto = _formatar_blocos(coletados, 1)
    resumo_dif = _resumo_dificuldade(coletados)
    conferencia = (
        "CONFERENCIA DO PROFESSOR\n"
        f"Gabarito: {contagem}\n"
        + (f"Dificuldade (Facil:Media:Dificil): {resumo_dif}\n" if resumo_dif else "")
        + f"Subtipos cobertos ({len(subtipos_unicos)}): "
        f"{', '.join(subtipos_unicos)}\n"
        + (f"Tentativas automaticas: {info['tentativas']} de 3. "
           "A variedade de subtipos foi ajustada automaticamente "
           "para entregar a prova no tema, com o gabarito equilibrado.\n"
           if info.get("variedade_relaxada") else "")
        + "----------------------------------------\n\n"
    )
    prova_completa = (
        f"{conferencia}{prova_aluno}\n\n"
        "GABARITO (SO PARA O PROFESSOR)\n"
        f"{gabarito_texto}\n"
    )
    return prova_completa, gabarito_texto, contagem, subtipos_unicos


@app.get("/bancas")
def listar_bancas():
    """Lista as bancas com perfil especifico (estilo/dificuldade) e
    se cada uma cobra redacao com frequencia. Banca fora da lista
    usa o perfil padrao de concurso - o usuario pode digitar o nome
    dela na tela do Concurso."""
    return {"bancas": _lista_bancas(), "total": len(PERFIS_BANCA)}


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
                # Barra de progresso (v4, 10/12/2026): quando a
                # geracao tenta de novo sozinha, a mensagem da
                # retentativa ("tentativa 2 de 3") vai junto, para a
                # barra mostrar e continuar sem zerar.
                msg = (f"Gerando {_area['titulo']}: "
                       f"{feitas}/{total} questoes")
                if "tentativa" in mensagem:
                    msg += f" — {mensagem}"
                on_progress(
                    _chave, _area["titulo"], feitas, total,
                    feitas_geral + feitas, total_geral, msg,
                )

        try:
            blocos, contagem, subtipos, _info = \
                _gerar_blocos_com_retentativas(
                    client, area["materia"], "ENEM", area["tema"], qtd,
                    False,
                    subtipos_lista=area["subtipos"],
                    on_progress=progresso_area,
                    dificuldade="enem",
                )
        except Exception as e:
            raise RuntimeError(
                f"Falha na area {area['titulo']} do ENEM: {e}. "
                "O site ja tentou 3 vezes sozinho. "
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

    # Cobertura total do ENEM (correcao da v4, 08/12/2026, afrouxada
    # em 09/12/2026 junto com as retentativas automaticas): numa
    # prova de 90 questoes, aceitam-se pelo menos 24 subtipos
    # diferentes no total (48 numa de 180). Cada area ja foi gerada
    # com ate 3 tentativas automaticas, entao esta e so uma rede de
    # seguranca — nao um motivo novo para recusar a prova inteira.
    if total_geral >= 90:
        todos_subtipos = []
        for lista_area in subtipos_por_area.values():
            for sub in lista_area:
                if sub not in todos_subtipos:
                    todos_subtipos.append(sub)
        minimo_total = 24 if total_geral <= 90 else 48
        if len(todos_subtipos) < minimo_total:
            raise RuntimeError(
                f"A IA nao conseguiu cobrir o ENEM com variedade "
                f"suficiente: foram {len(todos_subtipos)} subtipo(s) "
                f"diferente(s) em {total_geral} questoes, e o minimo "
                f"para essa prova e {minimo_total}. Cada area ja foi "
                f"tentada 3 vezes sozinha. Nenhuma prova repetitiva "
                f"foi entregue."
            )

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
                       perfil_banca=None, origem="professor",
                       on_progress=None, dificuldade=None):
    prova_final, gabarito, contagem, subtipos = _gerar_prova_completa(
        materia, nivel, tema, quantidade, adaptada,
        perfil_banca=perfil_banca, on_progress=on_progress,
        dificuldade=dificuldade,
    )
    with open(BASE_DIR / "prova_final.txt", "w", encoding="utf-8") as f:
        f.write(prova_final)
    # Correcao por foto (v4): guarda o gabarito desta prova gerada
    # no site, para a IA comparar depois com as respostas lidas na
    # foto do cartao-resposta. Sem isso, o professor teria de digitar
    # o gabarito toda vez. Nunca quebra a geracao: se nao der para
    # guardar, a prova sai do mesmo jeito.
    try:
        letras = re.findall(r"(?m)^\d+\s*-\s*([A-E])\s*$", gabarito)
        if letras:
            _salvar_prova_professor(
                f"{materia} - {nivel}" + (f" - {tema}" if tema else ""),
                letras, materia=materia, nivel=nivel, tema=tema,
                origem=origem)
    except Exception:
        pass
    return {
        "prova": prova_final,
        "gabarito": gabarito,
        "gabarito_contagem": contagem,
        "subtipos": subtipos,
    }


@app.get("/gerar_prova")
def gerar_prova(
    request: Request,
    materia: str,
    nivel: str = "Médio",
    tema: str = "",
    quantidade: int = 5,
    adaptada: str = "nao",
    dificuldade: str = "",
    token: str = "",
):
    _usuario, erro = _verificar_acesso_pago(request, token)
    if erro:
        return erro
    try:
        if quantidade < 1:
            quantidade = 1
        if quantidade > MAX_QUESTOES:
            quantidade = MAX_QUESTOES
        eh_adaptada = adaptada.lower() in ["sim", "s", "true", "1", "leve"]
        return _responder_geracao(materia, nivel, tema, quantidade, eh_adaptada,
                                  dificuldade=dificuldade)
    except Exception as e:
        return {"erro": str(e), "prova": ""}


@app.get("/gerar_aluno")
def gerar_aluno(request: Request, materia: str, quantidade: int = 10,
                nivel: str = "Médio", token: str = ""):
    _usuario, erro = _verificar_acesso_pago(request, token)
    if erro:
        return erro
    try:
        if quantidade < 1:
            quantidade = 1
        if quantidade > MAX_QUESTOES:
            quantidade = MAX_QUESTOES
        return _responder_geracao(materia, nivel, "", quantidade, False,
                                  origem="aluno")
    except Exception as e:
        return {"erro": str(e), "prova": ""}


@app.get("/gerar_concurso")
def gerar_concurso(request: Request, materia: str, quantidade: int = 20,
                   banca: str = "CESPE", token: str = ""):
    _usuario, erro = _verificar_acesso_pago(request, token)
    if erro:
        return erro
    try:
        if quantidade < 1:
            quantidade = 1
        if quantidade > MAX_QUESTOES:
            quantidade = MAX_QUESTOES
        return _responder_geracao(
            materia, f"Concurso - {banca}", tema, quantidade, False,
            perfil_banca=_perfil_banca(banca), origem="concurso")
    except Exception as e:
        return {"erro": str(e), "prova": ""}


# ------------------------------------------- BARRA DE PROGRESSO (v4, 10/12/2026)
# O ENEM ja tinha progresso por SSE na v3 (/gerar_enem_stream), mas
# a prova comum (Professor, Aluno e Concurso) so mostrava uma tela
# parada ate a prova ficar pronta. Agora as tres tambem geram por
# SSE: a cada lote a tela recebe {"tipo": "progresso", "feitas": N,
# "total": M, "mensagem": ...} e desenha a barra (N/M, % e previsao
# de tempo). Se a geracao tentar de novo sozinha (ate 3 vezes), a
# mensagem traz "tentativa 2 de 3" e a barra continua sem zerar e
# sem mostrar erro. No fim vem {"tipo": "concluido", ...} com a
# prova, ou {"tipo": "erro", ...} so depois das 3 tentativas.
def _stream_com_progresso(rodar):
    """SSE generico com progresso: `rodar(progresso)` roda numa
    thread e chama progresso(feitas, total, mensagem) a cada lote.
    Mesmo padrao do /gerar_enem_stream da v3 (fila + thread +
    heartbeat de 120 s, para a tela nao travar sem feedback)."""
    fila = queue.Queue()

    def progresso(feitas, total, mensagem):
        fila.put({
            "tipo": "progresso",
            "feitas": feitas,
            "total": total,
            "mensagem": mensagem,
        })

    def _rodar():
        try:
            resultado = rodar(progresso)
            fila.put({"tipo": "concluido", **resultado})
        except Exception as e:  # noqa: BLE001 - erro vai para a tela
            fila.put({"tipo": "erro", "erro": str(e)})

    threading.Thread(target=_rodar, daemon=True).start()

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


@app.get("/gerar_prova_stream")
def gerar_prova_stream(
    request: Request,
    materia: str,
    nivel: str = "Médio",
    tema: str = "",
    quantidade: int = 5,
    adaptada: str = "nao",
    dificuldade: str = "",
    token: str = "",
):
    """Prova do Professor (texto) com barra de progresso (SSE)."""
    _usuario, erro = _verificar_acesso_pago(request, token)
    if erro:
        return erro
    if quantidade < 1:
        quantidade = 1
    if quantidade > MAX_QUESTOES:
        quantidade = MAX_QUESTOES
    eh_adaptada = adaptada.lower() in ["sim", "s", "true", "1", "leve"]
    return _stream_com_progresso(
        lambda progresso: _responder_geracao(
            materia, nivel, tema, quantidade, eh_adaptada,
            on_progress=progresso, dificuldade=dificuldade))


@app.get("/gerar_prova_interativa_stream")
def gerar_prova_interativa_stream(
    request: Request,
    materia: str,
    nivel: str = "Médio",
    tema: str = "",
    quantidade: int = 10,
    adaptada: str = "nao",
    dificuldade: str = "",
    token: str = "",
):
    """Simulado do Aluno para responder no site, com barra de
    progresso (SSE). O gabarito NAO vem nesta resposta."""
    _usuario, erro = _verificar_acesso_pago(request, token)
    if erro:
        return erro
    if quantidade < 1:
        quantidade = 1
    if quantidade > MAX_QUESTOES:
        quantidade = MAX_QUESTOES
    eh_adaptada = adaptada.lower() in ["sim", "s", "true", "1", "leve"]

    def rodar(progresso):
        client = _get_client()
        blocos, _contagem, _subtipos, _info = \
            _gerar_blocos_com_retentativas(
                client, materia, nivel, tema, quantidade, eh_adaptada,
                on_progress=progresso, dificuldade=dificuldade)
        questoes = _estruturar_blocos(blocos, 1)
        prova_id = _guardar_prova(
            f"Simulado - {materia} ({nivel})", blocos, questoes=questoes)
        return _sem_gabarito(
            prova_id, f"Simulado - {materia} ({nivel})",
            questoes, len(questoes))

    return _stream_com_progresso(rodar)


@app.get("/gerar_concurso_interativo_stream")
def gerar_concurso_interativo_stream(
    request: Request,
    materia: str,
    quantidade: int = 20,
    banca: str = "CESPE",
    tema: str = "",
    token: str = "",
    redacao: str = "",
):
    """Simulado do Concurso por banca, com barra de progresso (SSE)."""
    _usuario, erro = _verificar_acesso_pago(request, token)
    if erro:
        return erro
    if quantidade < 1:
        quantidade = 1
    if quantidade > MAX_QUESTOES:
        quantidade = MAX_QUESTOES

    def rodar(progresso):
        client = _get_client()
        cobra_redacao = _cobra_redacao(banca) or redacao in ("1", "true", "sim")
        blocos, _contagem, _subtipos, _info = \
            _gerar_blocos_com_retentativas(
                client, materia, f"Concurso - {banca}", tema, quantidade,
                False, perfil_banca=_perfil_banca(banca),
                on_progress=progresso)
        questoes = _estruturar_blocos(blocos, 1)
        redacao = None
        tema_redacao = None
        if cobra_redacao:
            progresso(len(questoes), quantidade,
                      "Criando a proposta de redação...")
            tema_redacao = _escolher_tema_redacao()
            redacao = _gerar_proposta_redacao(client, tema_redacao)
        prova_id = _guardar_prova(
            f"Concurso - {banca} - {materia}", blocos,
            redacao=redacao, modo="concurso", questoes=questoes)
        return _sem_gabarito(
            prova_id, f"Concurso - {banca} - {materia}", questoes,
            len(questoes), redacao=redacao, tema_redacao=tema_redacao,
            com_redacao=cobra_redacao)

    return _stream_com_progresso(rodar)


# ------------------------------------------------------------- ENEM (v3)
@app.get("/gerar_enem")
def gerar_enem(request: Request, modo: str = "dia1", token: str = ""):
    """ENEM sincrono: dia1, dia2, linguagens, humanas, matematica,
    natureza ou redacao. Uma prova de 90 questoes leva varios minutos
    (9 lotes de 10) - prefira /gerar_enem_stream, que mostra progresso.
    """
    _usuario, erro = _verificar_acesso_pago(request, token)
    if erro:
        return erro
    try:
        return _responder_enem(modo)
    except Exception as e:
        return {"erro": str(e), "prova": ""}


@app.get("/gerar_enem_stream")
def gerar_enem_stream(request: Request, modo: str = "dia1",
                      token: str = ""):
    _usuario, erro = _verificar_acesso_pago(request, token)
    if erro:
        return erro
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


# --------------------------------------- BANCO REAL DO ENEM (v4, estuda.com)
# Questoes REAIS do ENEM (2009-2023, API publica enem.dev, gabarito
# oficial do INEP), em vez de so gerar questoes novas com IA. O banco
# vive em banco_enem.json (gerado por importar_enem.py, que baixa da
# API e normaliza). Sem o arquivo, o endpoint explica como importar -
# nunca inventa questao "real". Imagens: o JSON guarda so a URL da
# imagem original (enem.dev/INEP); o site nao baixa nem hospeda imagem.
_BANCO_ENEM_CACHE = {"carregado": False, "questoes": []}
AREAS_ENEM_BANCO = {
    "linguagens": "Linguagens e Códigos",
    "humanas": "Ciências Humanas",
    "natureza": "Ciências da Natureza",
    "matematica": "Matemática",
}


def _carregar_banco_enem():
    """Carrega banco_enem.json uma vez (cache em memoria)."""
    if _BANCO_ENEM_CACHE["carregado"]:
        return _BANCO_ENEM_CACHE["questoes"]
    caminho = BASE_DIR / "banco_enem.json"
    questoes = []
    if caminho.exists():
        try:
            dados = json.loads(caminho.read_text(encoding="utf-8"))
            if isinstance(dados, list):
                questoes = [q for q in dados
                            if isinstance(q, dict)
                            and q.get("alternativas")
                            and q.get("gabarito") in LETRAS]
        except Exception:
            questoes = []
    _BANCO_ENEM_CACHE["questoes"] = questoes
    _BANCO_ENEM_CACHE["carregado"] = True
    return questoes


@app.get("/gerar_enem_real")
def gerar_enem_real(request: Request, quantidade: int = 10,
                    area: str = "todas", ano: int = 0,
                    dificuldade: str = "todas", token: str = ""):
    _usuario, erro = _verificar_acesso_pago(request, token)
    if erro:
        return erro
    """Simulado com QUESTOES REAIS do ENEM, sorteadas do banco.

    Monta a prova sorteando questoes reais (sem gerar com IA) e
    devolve para responder no site, como as outras: o gabarito
    oficial so aparece depois de Entregar prova."""
    banco = _carregar_banco_enem()
    if not banco:
        return {"erro": "Banco de questões reais do ENEM ainda não "
                        "importado. Rode no computador: "
                        "python importar_enem.py --anos 2009-2023 "
                        "(baixa da API pública enem.dev, grátis, e "
                        "cria o arquivo banco_enem.json). Depois suba "
                        "o banco_enem.json junto com o projeto.",
                "prova_id": None, "questoes": []}
    if quantidade < 1:
        quantidade = 1
    if quantidade > MAX_QUESTOES:
        quantidade = MAX_QUESTOES
    area_norm = (area or "todas").strip().lower()
    dif_norm = (dificuldade or "todas").strip().lower()
    filtradas = []
    for q in banco:
        q_area = str(q.get("area") or "").strip().lower()
        if area_norm not in ("todas", "todas as áreas", ""):
            alvo = AREAS_ENEM_BANCO.get(area_norm, area_norm)
            if q_area not in (area_norm, alvo.lower()):
                continue
        if ano and int(q.get("ano") or 0) != int(ano):
            continue
        if dif_norm not in ("todas", ""):
            if str(q.get("dificuldade") or "").strip().lower() != dif_norm:
                continue
        filtradas.append(q)
    if not filtradas:
        return {"erro": "Nenhuma questão real do ENEM encontrada com "
                        "esses filtros (área/ano/dificuldade). Tente "
                        "ampliar os filtros ou importar mais anos.",
                "prova_id": None, "questoes": []}
    if len(filtradas) < quantidade:
        return {"erro": f"O banco tem apenas {len(filtradas)} questão(ões) "
                        f"real(is) com esses filtros, e você pediu "
                        f"{quantidade}. Importe mais anos com "
                        f"importar_enem.py ou peça menos questões.",
                "prova_id": None, "questoes": []}
    sorteadas = random.sample(filtradas, quantidade)
    questoes = []
    blocos_falsos = []
    for i, q in enumerate(sorteadas, start=1):
        alternativas = {str(k).upper(): str(v)
                        for k, v in (q.get("alternativas") or {}).items()}
        texto_base = str(q.get("enunciado") or q.get("contexto") or "")
        pergunta = str(q.get("pergunta") or q.get("alternativesIntroduction")
                       or "Qual é a alternativa correta?")
        questoes.append({
            "numero": i,
            "area": q.get("area") or "ENEM",
            "subtipo": q.get("disciplina") or q.get("area"),
            "dificuldade": q.get("dificuldade") or "Não classificada",
            "texto_base": texto_base,
            "contexto_visual": "",
            "pergunta": pergunta,
            "alternativas": alternativas,
            "imagens": q.get("imagens") or [],
            "fonte": q.get("fonte") or "INEP / enem.dev",
            "ano": q.get("ano"),
        })
        blocos_falsos.append({
            "gabarito": str(q.get("gabarito")).strip().upper(),
            "subtipo": q.get("disciplina") or q.get("area"),
            "dificuldade": q.get("dificuldade"),
        })
    prova_id = _guardar_prova("Simulado com questões reais do ENEM",
                              blocos_falsos, modo="enem-real",
                              questoes=questoes)
    return _sem_gabarito(
        prova_id, "Simulado com questões reais do ENEM", questoes,
        len(questoes))


# --------------------------------- CORRECAO DE REDACAO POR FOTO (v4)
# ENEM 0-1000 por foto, com IA com visao (GPT-5, ~US$ 0,019/redacao).
# Pipeline em 2 passos, como na especificacao de 04/12/2026:
#   1. foto -> TRANSCRICAO literal (mostrada antes de corrigir);
#   2. transcricao -> CORRECAO por competencia, em JSON.
# Sem chave configurada, devolve erro claro (nao inventa nota).
def _chamar_visao(client, modelo, mensagens, max_tokens, usar_json=False):
    kwargs = {
        "model": modelo,
        "messages": mensagens,
        "temperature": 0,
        "max_tokens": max_tokens,
    }
    if usar_json:
        kwargs["response_format"] = {"type": "json_object"}
    return client.chat.completions.create(**kwargs)


@app.post("/corrigir_redacao")
async def corrigir_redacao(request: Request,
                           arquivo: UploadFile = File(...),
                           plano: str = Form("aluno"),
                           tema: str = Form(""),
                           token: str = Form("")):
    """Corrige uma redacao ENEM por foto (0-1000, por competencia).

    Recebe a foto (multipart, ate 10 MB), transcreve a letra a mao,
    mostra a transcricao e corrige por competencia. Limite: teto
    diario global (REDACAO_LIMITE_DIA, padrao 20/dia) enquanto nao
    ha login; o limite mensal por plano (Aluno 4, Professor 10,
    Concurseiro 4) passa a valer por usuario com o login."""
    global _REDACAO_CONTADOR
    try:
        _usuario, erro_acesso = _verificar_acesso_pago(request, token)
        if erro_acesso:
            return erro_acesso
        plano_norm = (plano or "aluno").strip().lower()
        limite_plano = REDACAO_LIMITE_MENSAL_PLANO.get(plano_norm, 4)
        hoje = time.strftime("%Y-%m-%d")
        if _REDACAO_CONTADOR["data"] != hoje:
            _REDACAO_CONTADOR = {"data": hoje, "total": 0}
        if _REDACAO_CONTADOR["total"] >= REDACAO_LIMITE_DIA:
            return {"erro": "Limite diario de correcoes de redacao "
                            f"atingido ({REDACAO_LIMITE_DIA}/dia). "
                            "Tente novamente amanha."}
        # Cota de redacoes do pacote da escola: quem entrou pelo
        # codigo usa a cota da escola (ex.: Cursinho Medio, 600
        # redacoes/mes para todo mundo do codigo). Quando acaba,
        # a correcao e recusada com mensagem clara, sem gastar IA.
        if _usuario:
            escola_usuario = auth_mod.escola_do_usuario(_usuario)
            if escola_usuario and auth_mod.acesso_escola_ativo(_usuario):
                usadas = auth_mod.contar_redacoes_escola_mes(
                    escola_usuario["codigo"])
                limite_escola = escola_usuario.get("redacoes_mes") or 0
                if limite_escola and usadas >= limite_escola:
                    return {"erro": (
                        f"A escola/cursinho {escola_usuario['nome']} "
                        f"ja usou as {limite_escola} redacoes "
                        "incluidas neste mes no pacote. Fale com a "
                        "coordenacao para ampliar o pacote.")}
        if not (arquivo.content_type or "").startswith("image/"):
            return {"erro": "Envie uma foto da redacao (imagem JPG ou PNG)."}
        dados = await arquivo.read()
        if len(dados) > REDACAO_TAMANHO_MAX_MB * 1024 * 1024:
            return {"erro": "A foto e muito grande (maximo "
                            f"{REDACAO_TAMANHO_MAX_MB} MB). Tire uma foto "
                            "menor ou reduza a imagem."}
        if len(dados) < 1000:
            return {"erro": "A foto parece vazia ou corrompida. "
                            "Tire outra foto da redacao."}
        client = _get_client()
        imagem_b64 = base64.b64encode(dados).decode("ascii")
        url_imagem = f"data:{arquivo.content_type};base64,{imagem_b64}"
        # Passo 1 - transcricao literal da letra a mao.
        r1 = _chamar_visao(client, REDACAO_MODELO, [{
            "role": "user",
            "content": [
                {"type": "text", "text": (
                    "Transcreva LITERALMENTE o texto desta redacao "
                    "escrita a mao, palavra por palavra, mantendo os "
                    "erros de ortografia e acentuacao como estao no "
                    "papel. Nao corrija nada, nao resuma, nao complete "
                    "o texto. Devolva SOMENTE a transcricao.")},
                {"type": "image_url",
                 "image_url": {"url": url_imagem}},
            ]}], max_tokens=1500)
        transcricao = (r1.choices[0].message.content or "").strip()
        if len(transcricao) < 20:
            return {"erro": "Nao consegui ler a letra da foto. Tire "
                            "outra foto, com boa luz e a folha inteira "
                            "visivel.",
                    "transcricao": transcricao}
        # Passo 2 - correcao por competencia (ENEM, 0-1000).
        prompt_correcao = (
            "Voce e um corretor oficial do ENEM. Corrija a redacao "
            "abaixo, seguindo as 5 competencias do ENEM, cada uma de "
            "0 a 200 pontos (0, 40, 80, 120, 160 ou 200). "
            "Competencia 1: dominio da norma culta. Competencia 2: "
            "compreensao do tema e do tipo dissertativo-argumentativo. "
            "Competencia 3: selecao e organizacao de argumentos. "
            "Competencia 4: coesao (conectivos, progressao). "
            "Competencia 5: proposta de intervencao com direitos "
            "humanos. Tema da redacao: "
            + (tema.strip() if tema and tema.strip() else "tema do ENEM")
            + ". Devolva SOMENTE JSON, exatamente neste formato: "
            '{"competencias": {"c1": 0, "c2": 0, "c3": 0, "c4": 0, '
            '"c5": 0}, "comentarios": {"c1": "...", "c2": "...", '
            '"c3": "...", "c4": "...", "c5": "..."}, '
            '"erros_principais": ["...", "..."], '
            '"elogios": ["...", "..."]}. '
            "Redacao transcrita:\n\n" + transcricao
        )
        r2 = _chamar_visao(client, REDACAO_MODELO, [{
            "role": "user",
            "content": [{"type": "text", "text": prompt_correcao}],
        }], max_tokens=2000, usar_json=True)
        try:
            correcao = json.loads(r2.choices[0].message.content or "{}")
        except Exception:
            return {"erro": "A IA nao devolveu a correcao em formato "
                            "valido. Tente enviar a foto novamente.",
                    "transcricao": transcricao}
        competencias = correcao.get("competencias") or {}
        notas = []
        for chave in ("c1", "c2", "c3", "c4", "c5"):
            try:
                valor = int(competencias.get(chave, 0))
            except (TypeError, ValueError):
                valor = 0
            notas.append(max(0, min(200, valor)))
        nota_total = sum(notas)
        _REDACAO_CONTADOR["total"] += 1
        # Registo persistente para o painel de admin contar quantas
        # redacoes a IA ja corrigiu neste mes (o contador em memoria
        # some quando o servidor reinicia; este arquivo nao). O id
        # do usuario vai junto, para a cota de redacoes/mes do
        # pacote da escola poder ser conferida (escolas.json).
        try:
            auth_mod.registrar_redacao_corrigida_pela_ia(
                _usuario["id"] if _usuario else None,
                tema, plano_norm, nota_total, REDACAO_MODELO)
        except Exception:
            pass
        return {
            "transcricao": transcricao,
            "nota": nota_total,
            "competencias": {
                "c1": notas[0], "c2": notas[1], "c3": notas[2],
                "c4": notas[3], "c5": notas[4],
            },
            "comentarios": correcao.get("comentarios") or {},
            "erros_principais": correcao.get("erros_principais") or [],
            "elogios": correcao.get("elogios") or [],
            "tema": tema.strip() if tema else None,
            "plano": plano_norm,
            "limite_mensal_plano": limite_plano,
            "custo_estimado_usd": REDACAO_CUSTO_USD,
            "modelo": REDACAO_MODELO,
        }
    except RuntimeError as e:
        return {"erro": str(e)}
    except Exception as e:
        return {"erro": f"Nao foi possivel corrigir a redacao: {e}"}


# --------------------------- CORRECAO DE PROVA POR FOTO (v4, professor)
# Nova na v4 (08/12/2026, SEM criar v5): o professor LOGADO fotografa
# o cartao-resposta ou a folha de respostas do aluno e a IA com visao
# (o mesmo modelo da correcao de redacao, GPT-5) le as letras marcadas
# (A-E), compara com o gabarito guardado da prova e devolve nota
# 0-1000, acertos/erros e, questao por questao, onde o aluno errou.
# Os resultados ficam salvos por turma/prova em correcoes_prova.json
# (JSON local, como o historico), para consultar depois e comparar
# do 1o ao 4o bimestre. O gabarito das provas geradas no site fica
# guardado em provas_professor.json (toda prova impressa gerada em
# /gerar_prova, /gerar_aluno ou /gerar_concurso e salva ali, com o
# gabarito); o professor tambem pode digitar o gabarito de uma prova
# feita fora do site.
# Regra de ouro: se a foto estiver ilegivel ou alguma resposta nao
# puder ser lida com certeza, a questao vai para "nao_lidas", NAO
# entra na nota e o professor recebe o pedido de enviar a foto de
# novo. A IA NUNCA inventa letra nem nota para questao nao lida, e
# uma correcao incompleta NAO e salva na lista da turma.
# Sem chave configurada, devolve erro claro (nao inventa nota).
# As fotos NAO sao guardadas no servidor (so o resultado da leitura).
# Teste sem chave real: CORRECAO_PROVA_SIMULADA=ok (le as respostas:
# as 3 primeiras certas e as demais erradas) ou =ilegivel (foto
# ilegivel, sem nota). So vale quando a variavel esta definida.
CORRECAO_PROVA_MODELO = os.getenv("CORRECAO_PROVA_MODEL", REDACAO_MODELO)
CORRECAO_PROVA_TAMANHO_MAX_MB = 10
ARQ_PROVAS_PROFESSOR = BASE_DIR / "provas_professor.json"
ARQ_CORRECOES_PROVA = BASE_DIR / "correcoes_prova.json"
BIMESTRES = ["1º bimestre", "2º bimestre", "3º bimestre", "4º bimestre"]


def _carregar_json_local(caminho, padrao):
    """Le um JSON local (lista ou dicionario) ou devolve o padrao."""
    try:
        if not caminho.exists():
            return padrao
        dados = json.loads(caminho.read_text(encoding="utf-8"))
        return dados if isinstance(dados, type(padrao)) else padrao
    except Exception:
        return padrao


def _salvar_json_local(caminho, dados):
    caminho.write_text(
        json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")


def _salvar_prova_professor(titulo, gabaritos, materia="", nivel="",
                            tema="", origem="professor"):
    """Guarda uma prova gerada no site com o gabarito, para a
    correcao por foto poder comparar depois. Devolve o registro."""
    provas = _carregar_json_local(ARQ_PROVAS_PROFESSOR, [])
    registro = {
        "id": uuid.uuid4().hex[:12],
        "titulo": titulo,
        "materia": materia,
        "nivel": nivel,
        "tema": tema,
        "origem": origem,
        "total": len(gabaritos),
        "gabaritos": [str(g).strip().upper() for g in gabaritos],
        "criado_em": time.strftime("%Y-%m-%d %H:%M"),
    }
    provas.append(registro)
    _salvar_json_local(ARQ_PROVAS_PROFESSOR, provas)
    return registro


def _buscar_prova_professor(prova_id):
    for prova in _carregar_json_local(ARQ_PROVAS_PROFESSOR, []):
        if prova.get("id") == prova_id:
            return prova
    return None


def _listar_provas_professor():
    """Provas guardadas, da mais recente para a mais antiga, SEM as
    letras do gabarito (o gabarito so e usado no servidor, na hora
    de corrigir)."""
    provas = _carregar_json_local(ARQ_PROVAS_PROFESSOR, [])
    return [{
        "id": p.get("id"),
        "titulo": p.get("titulo"),
        "materia": p.get("materia"),
        "nivel": p.get("nivel"),
        "tema": p.get("tema"),
        "origem": p.get("origem"),
        "total": p.get("total"),
        "criado_em": p.get("criado_em"),
    } for p in reversed(provas)]


def _parse_gabarito_manual(texto):
    """Le um gabarito digitado pelo professor. Aceita 'A B C D E',
    'ABCDE', '1-A 2-B' ou uma letra por linha. Devolve a lista de
    letras ou None se nao houver nenhuma letra valida."""
    if not texto:
        return None
    letras = re.findall(r"\b([A-E])\b", str(texto).upper())
    if not letras:
        letras = list(re.sub(r"[^A-E]", "", str(texto).upper()))
    return letras or None


def _ler_respostas_foto(client, imagem_b64, content_type, total):
    """IA com visao le as letras marcadas no cartao-resposta.

    Devolve {"legivel": bool, "motivo": str, "aluno_foto": str,
    "respostas": {"1": "A", ...}, "nao_lidas": [n...]}. So entra em
    "respostas" a letra CLARAMENTE marcada; duvida vai para
    "nao_lidas" e nunca e inventada. Foto ilegivel -> legivel False.
    """
    url_imagem = f"data:{content_type};base64,{imagem_b64}"
    prompt = (
        "Voce esta lendo um cartao-resposta ou folha de respostas de "
        "uma prova objetiva, com questoes numeradas de 1 a "
        f"{total}, cada uma com as alternativas A, B, C, D e E. "
        "Leia a letra MARCADA em cada questao (o X, o circulo "
        "preenchido ou a letra assinalada). Regras obrigatorias: "
        "1) So inclua uma questao em 'respostas' se a letra marcada "
        "estiver CLARAMENTE visivel; "
        "2) Se a marca estiver apagada, borrada, cortada, com duas "
        "letras marcadas ou voce nao tiver certeza, coloque o numero "
        "da questao em 'nao_lidas' e NAO invente nenhuma letra para "
        "ela; "
        "3) Se a foto estiver escura, tremida, desfocada ou cortada a "
        "ponto de nao dar para ler o cartao, devolva legivel=false e "
        "explique o motivo em 'motivo'; "
        "4) Se conseguir ler o nome do aluno escrito na folha, "
        "coloque em 'aluno_foto', senao deixe vazio. "
        "Devolva SOMENTE JSON, exatamente neste formato: "
        '{"legivel": true, "motivo": "", "aluno_foto": "", '
        '"respostas": {"1": "A", "2": "B"}, "nao_lidas": [], '
        '"observacao": ""}.'
    )
    r = _chamar_visao(client, CORRECAO_PROVA_MODELO, [{
        "role": "user",
        "content": [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": url_imagem}},
        ],
    }], max_tokens=2000, usar_json=True)
    try:
        return json.loads(r.choices[0].message.content or "{}")
    except Exception:
        return {
            "legivel": False,
            "motivo": ("A IA nao devolveu a leitura em formato valido. "
                       "Envie a foto novamente."),
            "respostas": {},
            "nao_lidas": list(range(1, total + 1)),
        }


def _ler_respostas_foto_simulada(gabaritos):
    """Leitura SIMULADA, sem chave real, so para teste.

    - CORRECAO_PROVA_SIMULADA=ok: le todas as respostas; as 3
      primeiras certas e as demais erradas (troca a letra).
    - CORRECAO_PROVA_SIMULADA=ilegivel: foto ilegivel, nada lido.
    A variavel e lida na hora da chamada, para o teste poder trocar
    o modo sem reiniciar o servidor."""
    total = len(gabaritos)
    if os.getenv("CORRECAO_PROVA_SIMULADA", "").strip().lower() == "ilegivel":
        return {
            "legivel": False,
            "motivo": ("Foto simulada ilegivel (teste): imagem escura e "
                       "desfocada, nao da para ler o cartao-resposta."),
            "aluno_foto": "",
            "respostas": {},
            "nao_lidas": list(range(1, total + 1)),
            "observacao": ("Simulacao de teste "
                           "(CORRECAO_PROVA_SIMULADA=ilegivel)."),
        }
    respostas = {}
    for i, correta in enumerate(gabaritos, start=1):
        if i <= 3:
            respostas[str(i)] = correta
        else:
            # Letra errada: a proxima do alfabeto (E vira A).
            respostas[str(i)] = LETRAS[
                (LETRAS.index(correta) + 1) % len(LETRAS)]
    return {
        "legivel": True,
        "motivo": "",
        "aluno_foto": "",
        "respostas": respostas,
        "nao_lidas": [],
        "observacao": ("Simulacao de teste (CORRECAO_PROVA_SIMULADA=ok): "
                       "3 primeiras certas, demais erradas."),
    }


def _salvar_correcao_prova(user_id, turma, prova, bimestre, aluno,
                           total, acertos, nota, detalhes):
    """Salva o resultado corrigido por turma/prova (JSON local)."""
    registro = {
        "id": uuid.uuid4().hex[:8],
        "user_id": user_id,
        "turma": turma,
        "prova_id": prova.get("id"),
        "prova_titulo": prova.get("titulo"),
        "bimestre": bimestre,
        "aluno": aluno,
        "total": total,
        "acertos": acertos,
        "erros": total - acertos,
        "nota": nota,
        "detalhes": detalhes,
        "data": time.strftime("%Y-%m-%d %H:%M"),
    }
    correcoes = _carregar_json_local(ARQ_CORRECOES_PROVA, [])
    correcoes.append(registro)
    _salvar_json_local(ARQ_CORRECOES_PROVA, correcoes)
    return registro


def _media_notas(notas):
    return round(sum(notas) / len(notas)) if notas else None


@app.post("/corrigir_prova_foto")
async def corrigir_prova_foto(
    request: Request,
    arquivo: UploadFile = File(...),
    turma: str = Form(""),
    prova_id: str = Form(""),
    gabarito: str = Form(""),
    aluno: str = Form(""),
    bimestre: str = Form("1º bimestre"),
    token: str = Form(""),
):
    """Corrige a prova objetiva de um aluno por foto do cartao-resposta.

    O professor (logado) escolhe a turma, a prova gerada no site
    (gabarito guardado) ou digita o gabarito, informa o aluno e o
    bimestre e envia a foto. A IA com visao le as letras marcadas,
    compara com o gabarito e devolve nota 0-1000, acertos/erros e o
    detalhe questao por questao. Se alguma resposta nao puder ser
    lida, NAO ha nota e o resultado NAO e salvo: a resposta pede
    para enviar a foto de novo, listando as questoes nao lidas.
    """
    try:
        usuario = _usuario_do_token(request)
        if not usuario and token:
            usuario = auth_mod.verificar_token(token.strip())
        if not usuario:
            return {"erro": ("Faca login como professor para corrigir "
                             "provas por foto. Sem login, o resultado nao "
                             "pode ser salvo por turma.")}
        if not _beta_ativa() and not _acesso_liberado(usuario):
            return _erro_assinatura(
                usuario, "corrigindo provas por foto")
        turma_norm = (turma or "").strip()
        aluno_norm = (aluno or "").strip()
        if not turma_norm:
            return {"erro": "Digite o nome da turma (ex.: 7º ano A)."}
        if not aluno_norm:
            return {"erro": ("Digite o nome do aluno (pode ser o nome "
                             "escrito na foto).")}
        bimestre_norm = (bimestre or "").strip() or "1º bimestre"
        if bimestre_norm not in BIMESTRES:
            return {"erro": (f"Bimestre invalido: {bimestre_norm}. "
                             "Escolha 1º, 2º, 3º ou 4º bimestre.")}
        gabaritos = None
        prova = None
        if prova_id and prova_id.strip():
            prova = _buscar_prova_professor(prova_id.strip())
            if not prova:
                return {"erro": ("Prova nao encontrada. Gere a prova no "
                                 "site primeiro, ou digite o gabarito "
                                 "manualmente.")}
            gabaritos = [str(g).strip().upper()
                         for g in (prova.get("gabaritos") or [])]
        elif gabarito and gabarito.strip():
            gabaritos = _parse_gabarito_manual(gabarito)
            if not gabaritos:
                return {"erro": ("Nao consegui ler o gabarito digitado. "
                                 "Digite as letras separadas por espaco, "
                                 "ex.: A B C D E.")}
            prova = {"id": None, "titulo": "Prova com gabarito digitado"}
        else:
            return {"erro": ("Escolha uma prova gerada no site ou digite "
                             "o gabarito (ex.: A B C D E).")}
        if not gabaritos or any(g not in LETRAS for g in gabaritos):
            return {"erro": ("O gabarito desta prova esta incompleto ou "
                             "invalido. Gere a prova novamente ou digite "
                             "o gabarito.")}
        total = len(gabaritos)
        if not (arquivo.content_type or "").startswith("image/"):
            return {"erro": "Envie uma foto do cartao-resposta "
                            "(imagem JPG ou PNG)."}
        dados = await arquivo.read()
        if len(dados) > CORRECAO_PROVA_TAMANHO_MAX_MB * 1024 * 1024:
            return {"erro": (f"A foto e muito grande (maximo "
                             f"{CORRECAO_PROVA_TAMANHO_MAX_MB} MB). Tire "
                             "uma foto menor ou reduza a imagem.")}
        if len(dados) < 1000:
            return {"erro": ("A foto parece vazia ou corrompida. Tire "
                             "outra foto do cartao-resposta.")}
        # Leitura das respostas: simulada (teste, sem chave) ou IA
        # com visao (GPT-5, mesma chave da redacao).
        modo_simulado = os.getenv(
            "CORRECAO_PROVA_SIMULADA", "").strip().lower()
        if modo_simulado in ("ok", "ilegivel"):
            leitura = _ler_respostas_foto_simulada(gabaritos)
        else:
            client = _get_client()
            imagem_b64 = base64.b64encode(dados).decode("ascii")
            leitura = _ler_respostas_foto(
                client, imagem_b64, arquivo.content_type, total)
        if not leitura.get("legivel", False):
            return {
                "erro": ("Nao consegui ler a foto. "
                         + (leitura.get("motivo")
                            or "Tire outra foto, com boa luz e o "
                               "cartao-resposta inteiro visivel.")),
                "legivel": False,
                "motivo": leitura.get("motivo") or "",
                "nao_lidas": (leitura.get("nao_lidas")
                              or list(range(1, total + 1))),
                "nota": None,
                "turma": turma_norm,
                "aluno": aluno_norm,
            }
        respostas_lidas = {}
        for chave, valor in (leitura.get("respostas") or {}).items():
            try:
                numero = int(chave)
                letra = str(valor).strip().upper()
            except (ValueError, TypeError):
                continue
            if 1 <= numero <= total and letra in LETRAS:
                respostas_lidas[numero] = letra
        nao_lidas = set()
        for numero in (leitura.get("nao_lidas") or []):
            try:
                nao_lidas.add(int(numero))
            except (ValueError, TypeError):
                continue
        for numero in range(1, total + 1):
            if numero not in respostas_lidas:
                nao_lidas.add(numero)
        nao_lidas = sorted(nao_lidas)
        if nao_lidas:
            # NAO ha nota e NAO salva: a IA nao inventa nota para
            # questao nao lida. Mostra so o que foi lido, para o
            # professor conferir antes de fotografar de novo.
            lidas = {str(n): respostas_lidas[n]
                     for n in sorted(respostas_lidas)}
            acertos_parciais = sum(
                1 for n, letra in respostas_lidas.items()
                if letra == gabaritos[n - 1])
            plural = len(nao_lidas) > 1
            return {
                "status": "incompleto",
                "erro": (
                    f"Nao consegui ler {len(nao_lidas)} "
                    f"questao(oes) da foto: "
                    f"{', '.join(str(n) for n in nao_lidas)}. Nenhuma "
                    "nota foi dada para "
                    + ("essas questoes" if plural else "essa questao")
                    + " e o resultado NAO foi salvo. Tire outra foto, "
                      "com boa luz e o cartao inteiro visivel, e envie "
                      "de novo."),
                "legivel": True,
                "nao_lidas": nao_lidas,
                "respostas_lidas": lidas,
                "acertos_parciais": acertos_parciais,
                "nota": None,
                "turma": turma_norm,
                "aluno": aluno_norm,
            }
        detalhes = []
        acertos = 0
        for i, correta in enumerate(gabaritos, start=1):
            marcada = respostas_lidas[i]
            acertou = marcada == correta
            if acertou:
                acertos += 1
            detalhes.append({
                "numero": i,
                "marcada": marcada,
                "correta": correta,
                "acertou": acertou,
            })
        nota = round(acertos / total * 1000) if total else 0
        registro = _salvar_correcao_prova(
            usuario["id"], turma_norm, prova, bimestre_norm, aluno_norm,
            total, acertos, nota, detalhes)
        return {
            "status": "corrigido",
            "correcao_id": registro["id"],
            "turma": turma_norm,
            "prova_titulo": prova.get("titulo"),
            "bimestre": bimestre_norm,
            "aluno": aluno_norm,
            "aluno_foto": leitura.get("aluno_foto") or "",
            "total": total,
            "acertos": acertos,
            "erros": total - acertos,
            "nota": nota,
            "detalhes": detalhes,
            "salvo": True,
        }
    except RuntimeError as e:
        return {"erro": str(e)}
    except Exception as e:
        return {"erro": f"Nao foi possivel corrigir a prova por foto: {e}"}


class ProvaProfessorManual(BaseModel):
    titulo: str = ""
    gabarito: str = ""


@app.get("/api/provas-professor")
def api_provas_professor(request: Request):
    """Provas geradas no site (com gabarito guardado), para o
    professor escolher qual prova a foto corresponde."""
    usuario = _usuario_do_token(request)
    if not usuario:
        return {"erro": "Faca login para ver as provas.", "provas": []}
    if not _beta_ativa() and not _acesso_liberado(usuario):
        return {**_erro_assinatura(usuario, "ver suas provas"),
                "provas": []}
    return {"provas": _listar_provas_professor()}


@app.post("/api/provas-professor")
def api_criar_prova_professor(request: Request, dados: ProvaProfessorManual):
    """Salva uma prova feita fora do site, com o gabarito digitado
    pelo professor, para corrigir por foto depois."""
    usuario = _usuario_do_token(request)
    if not usuario:
        return {"erro": "Faca login para salvar uma prova."}
    if not _beta_ativa() and not _acesso_liberado(usuario):
        return _erro_assinatura(usuario, "salvar provas")
    titulo = (dados.titulo or "").strip() or "Prova com gabarito digitado"
    gabaritos = _parse_gabarito_manual(dados.gabarito)
    if not gabaritos:
        return {"erro": ("Digite o gabarito: as letras separadas por "
                         "espaco, ex.: A B C D E.")}
    if len(gabaritos) > MAX_QUESTOES:
        return {"erro": (f"O gabarito tem {len(gabaritos)} questoes, e o "
                         f"limite e {MAX_QUESTOES}.")}
    registro = _salvar_prova_professor(titulo, gabaritos, origem="manual")
    return {"prova": {
        "id": registro["id"],
        "titulo": registro["titulo"],
        "total": registro["total"],
        "criado_em": registro["criado_em"],
    }}


@app.get("/api/turmas")
def api_turmas(request: Request):
    """Turmas do professor logado, com media geral e media por
    bimestre, para comparar do 1o ao 4o bimestre."""
    usuario = _usuario_do_token(request)
    if not usuario:
        return {"erro": "Faca login para ver suas turmas.", "turmas": []}
    if not _beta_ativa() and not _acesso_liberado(usuario):
        return {**_erro_assinatura(usuario, "ver suas turmas"),
                "turmas": []}
    correcoes = [c for c in _carregar_json_local(ARQ_CORRECOES_PROVA, [])
                 if c.get("user_id") == usuario["id"]]
    turmas = {}
    for c in correcoes:
        nome = c.get("turma") or "Sem turma"
        grupo = turmas.setdefault(nome, {
            "turma": nome, "correcoes": 0, "alunos": set(),
            "notas": [], "por_bimestre": {},
        })
        grupo["correcoes"] += 1
        grupo["alunos"].add(c.get("aluno"))
        grupo["notas"].append(c.get("nota") or 0)
        bim = c.get("bimestre") or "Sem bimestre"
        grupo["por_bimestre"].setdefault(bim, []).append(c.get("nota") or 0)
    lista = []
    for nome in sorted(turmas):
        g = turmas[nome]
        lista.append({
            "turma": nome,
            "total_correcoes": g["correcoes"],
            "total_alunos": len(g["alunos"]),
            "media": _media_notas(g["notas"]),
            "por_bimestre": {
                bim: {"media": _media_notas(notas), "total": len(notas)}
                for bim, notas in sorted(g["por_bimestre"].items())
            },
        })
    return {"turmas": lista}


@app.get("/api/turma/{nome}")
def api_turma_detalhe(request: Request, nome: str):
    """Detalhe de uma turma: alunos com media, e cada correcao com
    o detalhe questao por questao (onde cada aluno errou)."""
    usuario = _usuario_do_token(request)
    if not usuario:
        return {"erro": "Faca login para ver a turma.",
                "turma": nome, "alunos": []}
    if not _beta_ativa() and not _acesso_liberado(usuario):
        return {**_erro_assinatura(usuario, "ver a turma"),
                "turma": nome, "alunos": []}
    correcoes = [c for c in _carregar_json_local(ARQ_CORRECOES_PROVA, [])
                 if c.get("user_id") == usuario["id"]
                 and (c.get("turma") or "") == nome]
    alunos = {}
    for c in correcoes:
        alunos.setdefault(c.get("aluno") or "Sem nome", []).append(c)
    lista_alunos = []
    for aluno_nome in sorted(alunos):
        regs = alunos[aluno_nome]
        lista_alunos.append({
            "aluno": aluno_nome,
            "media": _media_notas([r.get("nota") or 0 for r in regs]),
            "correcoes": [{
                "id": r.get("id"),
                "prova_titulo": r.get("prova_titulo"),
                "bimestre": r.get("bimestre"),
                "total": r.get("total"),
                "acertos": r.get("acertos"),
                "erros": r.get("erros"),
                "nota": r.get("nota"),
                "data": r.get("data"),
                "detalhes": r.get("detalhes") or [],
            } for r in reversed(regs)],
        })
    por_bimestre = {}
    for c in correcoes:
        por_bimestre.setdefault(
            c.get("bimestre") or "Sem bimestre", []).append(
                c.get("nota") or 0)
    return {
        "turma": nome,
        "media_geral": _media_notas([c.get("nota") or 0 for c in correcoes]),
        "total_correcoes": len(correcoes),
        "total_alunos": len(alunos),
        "por_bimestre": {
            bim: {"media": _media_notas(v), "total": len(v)}
            for bim, v in sorted(por_bimestre.items())
        },
        "alunos": lista_alunos,
    }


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
    # Token de login (opcional): se o aluno estiver logado, o
    # resultado fica salvo no historico da conta dele.
    token: str = ""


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


def _guardar_prova(titulo, blocos, redacao=None, modo=None, questoes=None):
    """Guarda o gabarito no servidor e devolve o id da prova.

    Guarda tambem os metadados de cada questao (area, subtipo,
    dificuldade) para o RAIO-X: sem eles nao da para dizer onde o
    aluno errou mais. `questoes` sao as questoes ja estruturadas
    (com area/subtipo/dificuldade); sem elas, usa-se o que houver
    nos blocos brutos."""
    prova_id = uuid.uuid4().hex[:12]
    if questoes:
        meta = [{
            "area": q.get("area") or titulo,
            "subtipo": q.get("subtipo"),
            "dificuldade": q.get("dificuldade"),
        } for q in questoes]
    else:
        meta = [{
            "area": titulo,
            "subtipo": b.get("subtipo"),
            "dificuldade": b.get("dificuldade"),
        } for b in blocos]
    PROVAS_ATIVAS[prova_id] = {
        "titulo": titulo,
        "gabaritos": [b["gabarito"] for b in blocos],
        "total": len(blocos),
        "redacao": redacao,
        "modo": modo,
        "questoes_meta": meta,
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
    request: Request,
    materia: str,
    nivel: str = "Médio",
    tema: str = "",
    quantidade: int = 10,
    adaptada: str = "nao",
    dificuldade: str = "",
    token: str = "",
):
    """Simulado do Aluno (e base do Concurso): devolve as questoes
    para responder no site. O gabarito NAO vem nesta resposta."""
    _usuario, erro = _verificar_acesso_pago(request, token)
    if erro:
        return erro
    try:
        if quantidade < 1:
            quantidade = 1
        if quantidade > MAX_QUESTOES:
            quantidade = MAX_QUESTOES
        eh_adaptada = adaptada.lower() in ["sim", "s", "true", "1", "leve"]
        client = _get_client()
        blocos, _contagem, _subtipos, _info = \
            _gerar_blocos_com_retentativas(
                client, materia, nivel, tema, quantidade, eh_adaptada,
                dificuldade=dificuldade)
        questoes = _estruturar_blocos(blocos, 1)
        prova_id = _guardar_prova(
            f"Simulado - {materia} ({nivel})", blocos, questoes=questoes)
        return _sem_gabarito(prova_id, f"Simulado - {materia} ({nivel})",
                             questoes, len(questoes))
    except Exception as e:
        return {"erro": str(e), "prova_id": None, "questoes": []}


@app.get("/gerar_concurso_interativo")
def gerar_concurso_interativo(
    request: Request,
    materia: str,
    quantidade: int = 20,
    banca: str = "CESPE",
    tema: str = "",
    token: str = "",
    redacao: str = "",
):
    """Simulado do Concurso por banca, para responder no site."""
    _usuario, erro = _verificar_acesso_pago(request, token)
    if erro:
        return erro
    try:
        if quantidade < 1:
            quantidade = 1
        if quantidade > MAX_QUESTOES:
            quantidade = MAX_QUESTOES
        client = _get_client()
        cobra_redacao = _cobra_redacao(banca) or redacao in ("1", "true", "sim")
        blocos, _contagem, _subtipos, _info = \
            _gerar_blocos_com_retentativas(
                client, materia, f"Concurso - {banca}", tema, quantidade,
                False, perfil_banca=_perfil_banca(banca))
        questoes = _estruturar_blocos(blocos, 1)
        redacao = None
        tema_redacao = None
        if cobra_redacao:
            tema_redacao = _escolher_tema_redacao()
            redacao = _gerar_proposta_redacao(client, tema_redacao)
        prova_id = _guardar_prova(
            f"Concurso - {banca} - {materia}", blocos,
            redacao=redacao, modo="concurso", questoes=questoes)
        return _sem_gabarito(
            prova_id, f"Concurso - {banca} - {materia}", questoes,
            len(questoes), redacao=redacao, tema_redacao=tema_redacao,
            com_redacao=cobra_redacao)
    except Exception as e:
        return {"erro": str(e), "prova_id": None, "questoes": []}


def _gerar_enem_estruturado(modo, on_progress=None, tema_redacao=None):
    """ENEM estruturado (questoes clicaveis), por area, sem gabarito
    na resposta. Modos: dia1, dia2 e completo (2 dias, 180 questoes).
    Os modos antigos por area continuam funcionando no backend, mas
    a tela do Aluno nao os oferece mais (v4: ENEM e uma prova so).
    Modo "redacao": so a proposta de redacao, sem nenhuma questao
    objetiva (v4, 10/12/2026, a pedido do Erick: o aluno escolhe
    so redacao). `tema_redacao`, quando informado pelo aluno, e
    usado no lugar do tema sorteado da lista."""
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
                # Barra de progresso (v4, 10/12/2026): quando a
                # geracao tenta de novo sozinha, a mensagem da
                # retentativa ("tentativa 2 de 3") vai junto, para a
                # barra mostrar e continuar sem zerar.
                msg = (f"Gerando {_area['titulo']}: "
                       f"{feitas}/{total} questoes")
                if "tentativa" in mensagem:
                    msg += f" — {mensagem}"
                on_progress(
                    _chave, _area["titulo"], feitas, total,
                    feitas_geral + feitas, total_geral, msg,
                )

        try:
            blocos, _contagem, _subtipos, _info = \
                _gerar_blocos_com_retentativas(
                    client, area["materia"], "ENEM", area["tema"], qtd,
                    False,
                    subtipos_lista=area["subtipos"],
                    on_progress=progresso_area,
                )
        except Exception as e:
            raise RuntimeError(
                f"Falha na area {area['titulo']} do ENEM: {e}. "
                "O site ja tentou 3 vezes sozinho. "
                "Nenhuma prova incompleta foi entregue."
            ) from e
        feitas_geral += qtd
        questoes.extend(_estruturar_blocos(blocos, numero_atual,
                                            area=area["titulo"]))
        blocos_todos.extend(blocos)
        numero_atual += qtd
    redacao = None
    if com_redacao:
        if not tema_redacao:
            tema_redacao = _escolher_tema_redacao()
        redacao = _gerar_proposta_redacao(client, tema_redacao)
    prova_id = _guardar_prova(titulo, blocos_todos, redacao=redacao,
                              modo=f"enem-{modo}", questoes=questoes)
    return _sem_gabarito(prova_id, titulo, questoes, len(questoes),
                         redacao=redacao, tema_redacao=tema_redacao,
                         com_redacao=com_redacao)


@app.get("/gerar_enem_interativo")
def gerar_enem_interativo(request: Request, modo: str = "dia1",
                          token: str = "", tema_redacao: str = ""):
    """ENEM completo para responder no site: dia1 (90 + Redacao),
    dia2 (90) ou completo (180 + Redacao). Pode levar varios minutos.
    Modo "redacao": so a proposta de redacao, sem questoes
    objetivas; o aluno pode escolher o tema (tema_redacao)."""
    _usuario, erro = _verificar_acesso_pago(request, token)
    if erro:
        return erro
    try:
        if modo not in ("dia1", "dia2", "completo", "redacao"):
            modo = "dia1"
        return _gerar_enem_estruturado(
            modo, tema_redacao=tema_redacao.strip() or None)
    except Exception as e:
        return {"erro": str(e), "prova_id": None, "questoes": []}


@app.get("/gerar_enem_interativo_stream")
def gerar_enem_interativo_stream(request: Request, modo: str = "dia1",
                                 token: str = "", tema_redacao: str = ""):
    """ENEM interativo com progresso (SSE): emite progresso por lote
    e, no fim, {"tipo": "concluido", ...questoes sem gabarito...}.
    Modo "redacao": so a proposta de redacao, sem questoes."""
    _usuario, erro = _verificar_acesso_pago(request, token)
    if erro:
        return erro
    if modo not in ("dia1", "dia2", "completo", "redacao"):
        modo = "dia1"
    tema_escolhido = tema_redacao.strip() or None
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
            resultado = _gerar_enem_estruturado(
                modo, on_progress=progresso, tema_redacao=tema_escolhido)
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


def _grupo_raio_x(registros):
    """Um grupo do Raio-X: total, acertos e percentual."""
    total = len(registros)
    acertos = sum(1 for r in registros if r["acertou"])
    return {
        "total": total,
        "acertos": acertos,
        "erros": total - acertos,
        "percentual": round(acertos / total * 100) if total else 0,
    }


def _calcular_raio_x(prova, detalhes):
    """Raio-X de desempenho (estuda.com): por area, por tema/subtipo
    e por dificuldade, com os pontos fracos em destaque.

    Sem login ainda, o historico fica no navegador do aluno
    (localStorage); aqui so sai o Raio-X desta prova."""
    meta = prova.get("questoes_meta") or []
    por_area, por_subtipo, por_dificuldade = {}, {}, {}
    for i, det in enumerate(detalhes):
        m = meta[i] if i < len(meta) else {}
        area = m.get("area") or "Geral"
        subtipo = m.get("subtipo") or "Geral"
        dificuldade = m.get("dificuldade") or "Não informada"
        por_area.setdefault(area, []).append(det)
        por_subtipo.setdefault(subtipo, []).append(det)
        por_dificuldade.setdefault(dificuldade, []).append(det)
    raio = {
        "por_area": {k: _grupo_raio_x(v) for k, v in por_area.items()},
        "por_subtipo": {k: _grupo_raio_x(v) for k, v in por_subtipo.items()},
        "por_dificuldade": {
            k: _grupo_raio_x(v) for k, v in por_dificuldade.items()},
    }
    # Pontos fracos: grupos com pelo menos 2 questoes e menos de 60%.
    fracos = []
    for tipo, grupos in (("area", raio["por_area"]),
                         ("tema", raio["por_subtipo"])):
        for nome, g in grupos.items():
            if g["total"] >= 2 and g["percentual"] < 60:
                fracos.append({"tipo": tipo, "nome": nome, **g})
    fracos.sort(key=lambda x: (x["percentual"], -x["total"]))
    raio["pontos_fracos"] = fracos[:5]
    return raio


@app.post("/entregar_prova")
def entregar_prova(entrega: EntregaProva):
    """Corrige a prova respondida no site. So aqui o gabarito e
    revelado: devolve acertos, erros, nota (0 a 1000) e, questao por
    questao, a resposta do aluno e a correta."""
    if not _beta_ativa():
        usuario_entrega = (auth_mod.verificar_token(entrega.token)
                           if entrega.token else None)
        if not usuario_entrega:
            return {"erro": ("A beta gratuita terminou em 16/12/2026. "
                             "Faca login para entregar a prova."),
                    "exige_login": True, "redirect": "/login",
                    "fim_beta": "2026-12-16"}
        if not _acesso_liberado(usuario_entrega):
            return _erro_assinatura(usuario_entrega,
                                    "entregar a prova")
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
    # Login (v4): se o aluno entregou logado, salva o resultado no
    # historico da conta dele e, se a prova tinha redacao, coloca a
    # redacao na fila de pendentes do painel de admin. Sem login, o
    # resultado aparece so na hora, como antes.
    usuario_logado = None
    if entrega.token:
        usuario_logado = auth_mod.verificar_token(entrega.token)
    if usuario_logado:
        auth_mod.registrar_historico(
            usuario_logado["id"], prova["titulo"], total, acertos, nota,
            redacao_tema=prova.get("tema_redacao"))
        if prova.get("redacao"):
            # A proposta de redacao vem como texto; o tema e a
            # primeira linha dele (ou "Redacao", se nao der para ler).
            texto_redacao = str(prova["redacao"]).strip().split("\n")[0]
            tema_redacao = texto_redacao[:120] if texto_redacao else "Redação"
            auth_mod.registrar_redacao_pendente(
                usuario_logado["id"], usuario_logado["nome"],
                tema_redacao, prova["titulo"])
    return {
        "prova_id": entrega.prova_id,
        "titulo": prova["titulo"],
        "total": total,
        "respondidas": len(respostas),
        "acertos": acertos,
        "erros": total - acertos,
        "nota": nota,
        "detalhes": detalhes,
        "raio_x": _calcular_raio_x(prova, detalhes),
        "redacao": prova.get("redacao"),
        "historico_salvo": bool(usuario_logado),
    }


# ============================================================ LOGIN (v4)
# Login, cadastro e painel de admin. Tudo passa por auth.py; aqui
# ficam so as rotas. O login e OPCIONAL so na beta (ate 16/12/2026):
# sem login, o site funciona como antes (prova na hora, resultado
# so na tela). Com login, o resultado fica salvo no historico da
# conta. Depois da beta, login + assinatura ativa sao obrigatorios
# (ver DATA_FIM_BETA e _verificar_acesso_pago).
# Nenhuma senha ou chave aparece aqui: admins vem do .env
# (ADMIN_EMAIL_ERICK / ADMIN_SENHA_ERICK e ADMIN_EMAIL_BITA /
# ADMIN_SENHA_BITA) e o token e assinado com SECRET_KEY.

class CadastroLogin(BaseModel):
    nome: str = ""
    email: str = ""
    senha: str = ""
    # Codigo da escola/cursinho (opcional): so cria a conta se o
    # e-mail estiver na lista liberada daquele codigo. O tipo diz
    # se a pessoa entra como professor ou aluno da escola.
    codigo_escola: str = ""
    tipo_escola: str = ""




def _usuario_do_token(request: Request):
    """Le o token do cabecalho 'Authorization: Bearer <token>'."""
    auth_header = request.headers.get("authorization", "")
    if auth_header.lower().startswith("bearer "):
        return auth_mod.verificar_token(auth_header[7:].strip())
    return None


def _exigir_admin(request: Request):
    """Devolve (usuario_admin, erro). Erro e None quando pode entrar."""
    usuario = _usuario_do_token(request)
    if not usuario:
        return None, "Faca login para acessar o painel."
    if usuario.get("papel") != "admin":
        return None, ("Acesso negado: esta pagina e so para "
                       "administradores (Erick e Bita).")
    return usuario, None


@app.get("/planos")
def pagina_planos():
    return FileResponse(BASE_DIR / "planos.html")


@app.get("/login")
def pagina_login():
    return FileResponse(BASE_DIR / "login.html")


@app.get("/cadastro")
def pagina_cadastro():
    return FileResponse(BASE_DIR / "cadastro.html")


@app.get("/admin")
def pagina_admin():
    return FileResponse(BASE_DIR / "admin.html")


@app.get("/historico")
def pagina_historico():
    return FileResponse(BASE_DIR / "historico.html")


@app.get("/corrigir-provas")
def pagina_corrigir_provas():
    return FileResponse(BASE_DIR / "corrigir_provas.html")


@app.post("/api/cadastro")
def api_cadastro(dados: CadastroLogin):
    # Cadastro com codigo de escola/cursinho: o e-mail precisa
    # estar na lista liberada daquele codigo e o tipo (professor
    # ou aluno) precisa bater com o da lista, senao a conta NAO e
    # criada. A senha e criada pela propria pessoa, nunca pelo
    # Erick, e nunca aparece no painel de admin.
    codigo = (dados.codigo_escola or "").strip()
    if codigo:
        _escola, erro_codigo = auth_mod.validar_cadastro_escola(
            codigo, dados.email, dados.tipo_escola)
        if erro_codigo:
            return {"erro": erro_codigo}
    usuario, erro = auth_mod.criar_usuario(
        dados.nome, dados.email, dados.senha)
    if erro:
        return {"erro": erro}
    escola_vinculada = None
    if codigo:
        auth_mod.vincular_usuario_escola(
            usuario["id"], codigo, dados.tipo_escola)
        usuario = auth_mod._publico(
            auth_mod.buscar_por_id(usuario["id"]))
        escola_vinculada = auth_mod.buscar_escola(codigo)
    resposta = {"usuario": usuario, "token": auth_mod.gerar_token(usuario)}
    if escola_vinculada:
        resposta["escola"] = {
            "codigo": escola_vinculada["codigo"],
            "nome": escola_vinculada["nome"],
            "fim": escola_vinculada["fim"],
        }
    return resposta


class VincularEscola(BaseModel):
    codigo: str = ""
    tipo: str = ""


@app.post("/api/vincular-escola")
def api_vincular_escola(request: Request, dados: VincularEscola):
    """Vincula o codigo da escola a uma conta que JA existe (ex.:
    a pessoa criou a conta durante a beta e so depois a escola
    passou o codigo). Exige login e as mesmas regras do cadastro
    com codigo: e-mail na lista liberada, tipo certo, codigo
    ativo e dentro do prazo, e vaga no limite do pacote."""
    usuario = _usuario_do_token(request)
    if not usuario:
        return {"erro": "Faca login para vincular o codigo da escola."}
    if usuario.get("codigo_escola"):
        return {"erro": ("Sua conta ja esta vinculada ao codigo "
                         f"{usuario['codigo_escola']}.")}
    _escola, erro_codigo = auth_mod.validar_cadastro_escola(
        dados.codigo, usuario["email"], dados.tipo)
    if erro_codigo:
        return {"erro": erro_codigo}
    if not auth_mod.vincular_usuario_escola(
            usuario["id"], dados.codigo, dados.tipo):
        return {"erro": "Nao foi possivel vincular o codigo."}
    usuario = auth_mod._publico(auth_mod.buscar_por_id(usuario["id"]))
    escola = auth_mod.buscar_escola(dados.codigo)
    return {"usuario": usuario,
            "escola": {"codigo": escola["codigo"],
                       "nome": escola["nome"],
                       "fim": escola["fim"]}}


@app.post("/api/login")
def api_login(dados: CadastroLogin):
    usuario, erro = auth_mod.autenticar(dados.email, dados.senha)
    if erro:
        return {"erro": erro}
    return {"usuario": usuario, "token": auth_mod.gerar_token(usuario)}


@app.get("/api/eu")
def api_eu(request: Request):
    usuario = _usuario_do_token(request)
    if not usuario:
        return {"erro": "Voce nao esta logado.", "usuario": None}
    return {"usuario": usuario}


@app.get("/api/acesso")
def api_acesso(request: Request):
    """O que a tela precisa saber sobre o bloqueio pos-beta:
    se a beta ainda esta ativa, se o usuario esta logado, se tem
    assinatura ativa e para onde redirecionar (null = pode entrar).
    A inicial usa para trocar o selo da beta; as telas de Professor,
    Aluno, Concurso e Corrigir-provas usam para redirecionar."""
    usuario = _usuario_do_token(request)
    beta = _beta_ativa()
    liberado = bool(usuario and _acesso_liberado(usuario))
    if beta:
        redirect = None
    elif not usuario:
        redirect = "/login"
    elif not liberado:
        redirect = "/planos"
    else:
        redirect = None
    escola = auth_mod.escola_do_usuario(usuario) if usuario else None
    registro_testador = (auth_mod.buscar_testador(
        usuario.get("email", "")) if usuario else None)
    return {
        "beta_ativa": beta,
        "fim_beta": "2026-12-16",
        "logado": bool(usuario),
        "assinatura_ativa": liberado,
        "familia": bool(usuario and auth_mod.eh_familia(
            usuario.get("email", ""))),
        "testador": bool(usuario and auth_mod.eh_testador(
            usuario.get("email", ""))),
        # Quando a pessoa e testadora (vigente ou nao), a tela
        # sabe o intervalo e o status, e recebe o aviso para
        # mostrar em /planos quando o periodo ja terminou.
        "testador_info": ({
            "inicio": registro_testador.get("inicio", ""),
            "valido_ate": registro_testador.get("valido_ate", ""),
            "status": auth_mod._status_testador(registro_testador),
        } if registro_testador else None),
        "aviso_assinatura": (
            _aviso_assinatura(usuario)
            if (usuario and not beta and not liberado) else None),
        "acesso_gratuito": bool(usuario and auth_mod.tem_acesso_gratuito(
            usuario)),
        # Codigo de escola/cursinho vinculado a conta (None quando
        # a conta nao veio de nenhum pacote de escola). "ativo"
        # diz se o acesso pelo codigo ainda vale (dentro do prazo,
        # codigo ativo e e-mail na lista).
        "escola": ({
            "codigo": escola["codigo"],
            "nome": escola["nome"],
            "fim": escola["fim"],
            "ativo": bool(usuario and auth_mod.acesso_escola_ativo(
                usuario)),
        } if escola else None),
        "exige_login": (not beta and not usuario),
        "exige_assinatura": (not beta and bool(usuario)
                             and redirect == "/planos"),
        "redirect": redirect,
    }


@app.get("/api/meu-historico")
def api_meu_historico(request: Request):
    usuario = _usuario_do_token(request)
    if not usuario:
        return {"erro": "Faca login para ver seu historico.",
                "historico": []}
    return {"usuario": usuario,
            "historico": auth_mod.listar_historico(usuario["id"])}


@app.get("/api/admin/resumo")
def api_admin_resumo(request: Request):
    _admin, erro = _exigir_admin(request)
    if erro:
        return {"erro": erro}
    return {
        "usuarios": len(auth_mod._carregar_usuarios()),
        "provas_entregues": auth_mod.contar_provas(),
        "redacoes_pendentes": len(auth_mod.listar_redacoes_pendentes()),
        "redacoes": auth_mod.listar_redacoes_pendentes(),
        "corretor_ia": auth_mod.resumo_corretor_ia(),
        "assinaturas_ativas": pag_mod.contar_assinaturas_ativas(),
        "familia": auth_mod.listar_familia(),
        "testadores": auth_mod.listar_testadores(),
        "escolas": [auth_mod.resumo_escola(e["codigo"])
                    for e in auth_mod.listar_escolas()],
    }


@app.get("/api/admin/familia")
def api_admin_familia(request: Request):
    """Lista da familia com acesso gratuito (so admin)."""
    _admin, erro = _exigir_admin(request)
    if erro:
        return {"erro": erro, "familia": []}
    return {"familia": auth_mod.listar_familia()}


class NovoFamiliar(BaseModel):
    email: str = ""
    nome: str = ""


@app.post("/api/admin/familia")
def api_admin_adicionar_familia(request: Request, dados: NovoFamiliar):
    """Cadastra um familiar com acesso gratuito (so admin). A
    pessoa precisa ja ter conta no site: o e-mail da lista tem de
    ser o mesmo e-mail da conta dela."""
    _admin, erro = _exigir_admin(request)
    if erro:
        return {"erro": erro}
    registro, erro2 = auth_mod.adicionar_familia(dados.email, dados.nome)
    if erro2:
        return {"erro": erro2}
    return {"familiar": registro,
            "familia": auth_mod.listar_familia()}


@app.delete("/api/admin/familia/{email}")
def api_admin_remover_familia(request: Request, email: str):
    """Tira um e-mail da lista da familia (so admin). A partir
    dai, a pessoa volta a precisar de assinatura ativa."""
    _admin, erro = _exigir_admin(request)
    if erro:
        return {"erro": erro}
    if not auth_mod.remover_familia(email):
        return {"erro": "Esse e-mail nao esta na lista da familia."}
    return {"ok": True, "familia": auth_mod.listar_familia()}


# ------------------------------------------- ESCOLAS/CURSINHOS (v4, 10/12)
# Codigo por escola/cursinho (so admin). O Erick cria o codigo com
# pacote e prazo, cola a lista de e-mails liberados e acompanha
# quem entrou, quantos faltam no limite e quando o pacote vence.
# Nenhum endpoint aqui cria senha para ninguem nem mostra senha.

class NovaEscola(BaseModel):
    nome: str = ""
    tipo: str = ""
    pacote: str = ""
    prazo_meses: int = 6
    codigo: str = ""
    max_professores: int = 0
    max_alunos: int = 0
    max_turmas: int = 0
    redacoes_mes: int = 0


class EmailsEscola(BaseModel):
    emails: str = ""
    tipo_padrao: str = "aluno"


@app.get("/api/admin/testadores")
def api_admin_testadores(request: Request):
    """Lista de testadores beta/parceiros (so admin)."""
    _admin, erro = _exigir_admin(request)
    if erro:
        return {"erro": erro, "testadores": []}
    return {"testadores": auth_mod.listar_testadores()}


class NovoTestador(BaseModel):
    email: str = ""
    nome: str = ""
    meses: int = 2
    inicio: str = ""
    valido_ate: str = ""


@app.post("/api/admin/testadores")
def api_admin_adicionar_testador(request: Request, dados: NovoTestador):
    """Cadastra um testador beta/parceiro com acesso gratuito por
    prazo (so admin). A pessoa precisa ja ter conta no site: o
    e-mail da lista tem de ser o mesmo e-mail da conta dela. Sem
    'valido_ate', a validade e hoje + meses (padrao 2 meses)."""
    _admin, erro = _exigir_admin(request)
    if erro:
        return {"erro": erro}
    registro, erro2 = auth_mod.adicionar_testador(
        dados.email, dados.nome, meses=dados.meses,
        inicio=dados.inicio or None,
        valido_ate=dados.valido_ate or None)
    if erro2:
        return {"erro": erro2}
    return {"testador": registro,
            "testadores": auth_mod.listar_testadores()}


class EditarTestador(BaseModel):
    inicio: str = ""
    valido_ate: str = ""
    meses: int = 0


@app.put("/api/admin/testadores/{email}")
def api_admin_editar_testador(request: Request, email: str,
                              dados: EditarTestador):
    """Muda as datas de um testador (so admin): inicio, fim ou
    meses (o fim e recalculado como inicio + meses quando so os
    meses sao informados)."""
    _admin, erro = _exigir_admin(request)
    if erro:
        return {"erro": erro}
    registro, erro2 = auth_mod.editar_testador(
        email, inicio=dados.inicio or None,
        valido_ate=dados.valido_ate or None,
        meses=dados.meses or None)
    if erro2:
        return {"erro": erro2}
    return {"testador": registro,
            "testadores": auth_mod.listar_testadores()}


@app.delete("/api/admin/testadores/{email}")
def api_admin_remover_testador(request: Request, email: str):
    """Tira um e-mail da lista de testadores (so admin). A partir
    dai, a pessoa volta a precisar de assinatura ativa."""
    _admin, erro = _exigir_admin(request)
    if erro:
        return {"erro": erro}
    if not auth_mod.remover_testador(email):
        return {"erro": "Esse e-mail nao esta na lista de testadores."}
    return {"ok": True, "testadores": auth_mod.listar_testadores()}


@app.get("/api/admin/escolas")
def api_admin_escolas(request: Request):
    """Lista de escolas/cursinhos com resumo (so admin)."""
    _admin, erro = _exigir_admin(request)
    if erro:
        return {"erro": erro, "escolas": []}
    return {"escolas": [auth_mod.resumo_escola(e["codigo"])
                        for e in auth_mod.listar_escolas()]}


@app.post("/api/admin/escolas")
def api_admin_criar_escola(request: Request, dados: NovaEscola):
    """Cria o codigo de uma escola/cursinho (so admin). Sem codigo
    digitado, o codigo e sugerido pelo nome (ex.: SERMAIS-2027).
    Os limites ja vem do pacote; so preencha max_* quando a escola
    negociar diferente (0 = usar o do pacote)."""
    _admin, erro = _exigir_admin(request)
    if erro:
        return {"erro": erro}
    limites = {}
    for chave in ("max_professores", "max_alunos", "max_turmas",
                  "redacoes_mes"):
        valor = getattr(dados, chave)
        if valor:
            limites[chave] = valor
    if (dados.codigo or "").strip():
        registro, erro2 = auth_mod.criar_escola_com_codigo(
            dados.nome, dados.tipo, dados.pacote, dados.prazo_meses,
            dados.codigo, limites or None)
    else:
        registro, erro2 = auth_mod.criar_escola(
            dados.nome, dados.tipo, dados.pacote, dados.prazo_meses,
            limites or None)
    if erro2:
        return {"erro": erro2}
    return {"escola": auth_mod.resumo_escola(registro["codigo"]),
            "escolas": [auth_mod.resumo_escola(e["codigo"])
                        for e in auth_mod.listar_escolas()]}


@app.get("/api/admin/escolas/{codigo}")
def api_admin_escola_detalhe(request: Request, codigo: str):
    """Detalhe de uma escola: quem entrou, lista liberada, limites
    e redacoes do mes (so admin)."""
    _admin, erro = _exigir_admin(request)
    if erro:
        return {"erro": erro}
    resumo = auth_mod.resumo_escola(codigo)
    if not resumo:
        return {"erro": "Codigo nao encontrado."}
    return {"escola": resumo}


@app.post("/api/admin/escolas/{codigo}/emails")
def api_admin_adicionar_emails(request: Request, codigo: str,
                               dados: EmailsEscola):
    """Cadastra os e-mails liberados da escola, de uma vez (so
    admin). Cola a lista no campo `emails` (um por linha, como
    'email' ou 'email,professor' / 'email,aluno'); sem tipo na
    linha, vale `tipo_padrao`."""
    _admin, erro = _exigir_admin(request)
    if erro:
        return {"erro": erro}
    adicionados, problemas, _escola = auth_mod.adicionar_emails_escola(
        codigo, dados.emails, dados.tipo_padrao)
    if _escola is None:
        return {"erro": "Codigo nao encontrado."}
    return {"adicionados": adicionados, "problemas": problemas,
            "escola": auth_mod.resumo_escola(codigo)}


@app.delete("/api/admin/escolas/{codigo}/emails/{email}")
def api_admin_remover_email(request: Request, codigo: str, email: str):
    """Tira um e-mail da lista liberada da escola (so admin). Se a
    pessoa ja tinha criado conta com o codigo, o acesso dela e
    bloqueado na hora."""
    _admin, erro = _exigir_admin(request)
    if erro:
        return {"erro": erro}
    if not auth_mod.remover_email_escola(codigo, email):
        return {"erro": "Esse e-mail nao esta na lista dessa escola."}
    return {"ok": True, "escola": auth_mod.resumo_escola(codigo)}


@app.post("/api/admin/escolas/{codigo}/desativar")
def api_admin_desativar_escola(request: Request, codigo: str):
    """Desativa o codigo (so admin). Todo mundo da escola perde o
    acesso pelo codigo e volta a precisar de assinatura."""
    _admin, erro = _exigir_admin(request)
    if erro:
        return {"erro": erro}
    _registro, erro2 = auth_mod.desativar_escola(codigo)
    if erro2:
        return {"erro": erro2}
    return {"ok": True, "escola": auth_mod.resumo_escola(codigo)}


@app.post("/api/admin/escolas/{codigo}/ativar")
def api_admin_ativar_escola(request: Request, codigo: str):
    """Reativa um codigo desativado (so admin). So funciona se o
    pacote ainda estiver dentro do prazo."""
    _admin, erro = _exigir_admin(request)
    if erro:
        return {"erro": erro}
    registro, erro2 = auth_mod.ativar_escola(codigo)
    if erro2:
        return {"erro": erro2}
    if not auth_mod.escola_vigente(registro):
        return {"erro": ("O pacote dessa escola ja venceu em "
                         f"{registro.get('fim', '')}. Ativar nao "
                         "devolve o acesso: crie um codigo novo "
                         "com o prazo renovado."),
                "escola": auth_mod.resumo_escola(codigo)}
    return {"ok": True, "escola": auth_mod.resumo_escola(codigo)}


@app.get("/api/admin/redacoes")
def api_admin_redacoes(request: Request):
    _admin, erro = _exigir_admin(request)
    if erro:
        return {"erro": erro}
    return {"redacoes": auth_mod.listar_redacoes_pendentes()}


# ============================================================ PAGAMENTO (v4)
# Pagamento por Pix com Mercado Pago. So Pix, sem cartao: nenhum
# dado de cartao e pedido em lugar nenhum, e nenhum dado financeiro
# fica no site - quem cobra e o Mercado Pago. A chave vem so de
# MERCADO_PAGO_ACCESS_TOKEN no ambiente; sem ela, o site avisa que
# o pagamento ainda nao esta configurado e NAO inventa aprovacao.
# O webhook confirma o pagamento consultando a API do Mercado Pago
# e so entao libera o plano por 30 dias. Pagamento pendente =
# acesso bloqueado. O Erick vende como pessoa fisica (CPF), sem
# CNPJ por enquanto.

class AssinarPlano(BaseModel):
    plano: str = ""


@app.get("/api/planos")
def api_planos():
    return {
        "planos": [
            {"id": k, "nome": v["nome"], "valor": v["valor"],
             "descricao": v["descricao"]}
            for k, v in pag_mod.PLANOS.items()
        ],
        "mercado_pago_configurado": pag_mod.token_configurado(),
        "modo_teste": pag_mod.modo_simulado(),
    }


@app.get("/api/assinatura")
def api_assinatura(request: Request):
    usuario = _usuario_do_token(request)
    if not usuario:
        return {"erro": "Faca login para ver sua assinatura.",
                "ativo": False}
    gratuito = auth_mod.tem_acesso_gratuito(usuario)
    escola = auth_mod.escola_do_usuario(usuario)
    escola_ativa = bool(usuario and auth_mod.acesso_escola_ativo(usuario))
    assinatura = pag_mod.assinatura_do_usuario(usuario["id"])
    if not assinatura:
        return {"ativo": bool(gratuito or escola_ativa),
                "familia": bool(usuario and auth_mod.eh_familia(
                    usuario.get("email", ""))),
                "testador": bool(usuario and auth_mod.eh_testador(
                    usuario.get("email", ""))),
                "acesso_gratuito": gratuito,
                "escola": ({
                    "codigo": escola["codigo"],
                    "nome": escola["nome"],
                    "fim": escola["fim"],
                    "ativo": escola_ativa,
                } if escola else None),
                "plano": ("gratuito" if gratuito else
                          "escola" if escola_ativa else None)}
    plano = pag_mod.PLANOS.get(assinatura.get("plano", ""), {})
    return {
        "ativo": bool(gratuito or escola_ativa
                      or pag_mod.assinatura_ativa(usuario["id"])),
        "familia": bool(usuario and auth_mod.eh_familia(
            usuario.get("email", ""))),
        "testador": bool(usuario and auth_mod.eh_testador(
            usuario.get("email", ""))),
        "acesso_gratuito": gratuito,
        "escola": ({
            "codigo": escola["codigo"],
            "nome": escola["nome"],
            "fim": escola["fim"],
            "ativo": escola_ativa,
        } if escola else None),
        "plano": assinatura.get("plano"),
        "plano_nome": plano.get("nome", assinatura.get("plano")),
        "valor": plano.get("valor"),
        "status": assinatura.get("status"),
        "inicio": assinatura.get("inicio"),
        "vencimento": assinatura.get("vencimento"),
    }


@app.post("/api/assinar")
def api_assinar(request: Request, dados: AssinarPlano):
    usuario = _usuario_do_token(request)
    if not usuario:
        return {"erro": "Faca login para assinar um plano."}
    resultado, erro = pag_mod.criar_pix(
        usuario["id"], usuario["email"], usuario["nome"], dados.plano)
    if erro:
        return {"erro": erro}
    return resultado


@app.get("/api/pagamento/{pagamento_id}/status")
def api_status_pagamento(request: Request, pagamento_id: str):
    usuario = _usuario_do_token(request)
    if not usuario:
        return {"erro": "Faca login para ver o pagamento."}
    pagamento = pag_mod._buscar_pagamento(pagamento_id)
    if not pagamento or pagamento.get("user_id") != usuario["id"]:
        return {"erro": "Pagamento nao encontrado."}
    assinatura, status = pag_mod.confirmar_pagamento(pagamento_id)
    if assinatura:
        plano = pag_mod.PLANOS.get(assinatura["plano"], {})
        return {"status": "approved", "plano": assinatura["plano"],
                "plano_nome": plano.get("nome"),
                "vencimento": assinatura["vencimento"]}
    return {"status": status}


@app.post("/api/pagamento/{pagamento_id}/simular-aprovacao")
def api_simular_aprovacao(request: Request, pagamento_id: str):
    """So no modo de teste (MERCADO_PAGO_SIMULADO=ok)."""
    usuario = _usuario_do_token(request)
    if not usuario:
        return {"erro": "Faca login para testar o pagamento."}
    pagamento = pag_mod._buscar_pagamento(pagamento_id)
    if not pagamento or pagamento.get("user_id") != usuario["id"]:
        return {"erro": "Pagamento nao encontrado."}
    assinatura, status = pag_mod.simular_aprovacao(pagamento_id)
    if not assinatura:
        return {"erro": status}
    plano = pag_mod.PLANOS.get(assinatura["plano"], {})
    return {"status": "approved", "plano": assinatura["plano"],
            "plano_nome": plano.get("nome"),
            "vencimento": assinatura["vencimento"]}


@app.post("/webhook/mercadopago")
async def webhook_mercado_pago(request: Request):
    """Webhook do Mercado Pago: recebe o aviso de pagamento e
    confirma consultando a API (nunca confia so no aviso).
    Sempre devolve 200, para o Mercado Pago nao ficar repetindo
    o aviso sem parar."""
    try:
        corpo = await request.json()
    except Exception:
        return {"ok": True}
    # O aviso pode vir como {"type": "payment", "data": {"id": ...}}
    # ou como {"action": "payment.created", "data": {"id": ...}}.
    dados = corpo.get("data") or {}
    pagamento_id = str(dados.get("id") or "")
    if corpo.get("type") == "payment" and pagamento_id:
        pag_mod.confirmar_pagamento(pagamento_id)
    return {"ok": True}
