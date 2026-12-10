#!/usr/bin/env python3
"""Importa questões REAIS do ENEM para o Banco de Provas Brasil.

Fonte: API pública enem.dev (https://api.enem.dev/v1) — questões do
ENEM 2009 a 2023 já em JSON, com enunciado, alternativas A-E,
gabarito oficial do INEP e imagens. Grátis, sem cadastro e sem chave.
Limite da API: 1 requisição por segundo — o script respeita isso.

O que o script faz:
  1. Baixa as questões, ano por ano, paginando de 50 em 50.
  2. Normaliza cada questão para o formato do site (id, origem, ano,
     area, disciplina, tema, dificuldade, enunciado, pergunta,
     alternativas, gabarito, imagens, fonte).
  3. Valida: só entram questões com 5 alternativas (A-E) e gabarito.
  4. Salva em banco_enem.json, sem duplicar (idempotente: rodar de
     novo com o mesmo arquivo não duplica nada).

Dificuldade: a API não traz o parâmetro TRI oficial do INEP. Por
isso as questões importadas ficam com dificuldade "nao_classificada"
— NUNCA inventar fácil/médio/difícil. A classificação oficial (terços
do parâmetro `b` dos microdados do INEP) é um passo seguinte, com o
arquivo ITENS_PROVA_<ano>.csv (ver o documento de fontes).

Direitos: as provas do ENEM são documentos públicos do INEP. Cada
questão guarda a fonte ("INEP / enem.dev") e o ano, e o site exibe a
questão como está, sem apresentá-la como criada pelo Banco de Provas.

Uso:
    python importar_enem.py                    # 2009-2023, tudo
    python importar_enem.py --anos 2023        # só 2023
    python importar_enem.py --anos 2018-2020   # 2018, 2019 e 2020
    python importar_enem.py --anos 2023 --max-por-ano 5   # teste rápido
    python importar_enem.py --saida banco_enem.json --anos 2023

Só usa a biblioteca padrão do Python (urllib) — não precisa instalar
nada além do que o projeto já usa.
"""
import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE_URL = "https://api.enem.dev/v1"
# discipline (API) -> área do ENEM no site.
AREAS = {
    "linguagens": "Linguagens e Códigos",
    "humanas": "Ciências Humanas",
    "natureza": "Ciências da Natureza",
    "matematica": "Matemática",
    "linguagens e códigos": "Linguagens e Códigos",
    "ciências humanas": "Ciências Humanas",
    "ciências da natureza": "Ciências da Natureza",
    # A API enem.dev devolve também estes nomes (com hífen, sem acento).
    "ciencias-humanas": "Ciências Humanas",
    "ciencias-natureza": "Ciências da Natureza",
    "ciencias humanas": "Ciências Humanas",
    "ciencias natureza": "Ciências da Natureza",
}


def _imagens_da_questao(q):
    """URLs de imagem da questão (contexto em Markdown e arquivos)."""
    urls = []
    for texto in (q.get("context") or "",):
        for url in re.findall(r"!\[.*?\]\((https?://[^)\s]+)\)", texto):
            if "broken-image" in url:
                continue  # placeholder da API, não é imagem da questão
            if url not in urls:
                urls.append(url)
    for arq in q.get("files") or []:
        url = arq.get("url") or arq.get("file") if isinstance(arq, dict) else arq
        if url and url not in urls:
            urls.append(str(url))
    for alt in q.get("alternatives") or []:
        if isinstance(alt, dict) and alt.get("file"):
            url = str(alt["file"])
            if "broken-image" in url:
                continue
            if url not in urls:
                urls.append(url)
    return [u for u in urls if "broken-image" not in u]


def normalizar(q):
    """Uma questão da API -> formato do banco_enem.json. None se inválida."""
    try:
        ano = int(q.get("year"))
        indice = int(q.get("index"))
    except (TypeError, ValueError):
        return None
    alternativas = {}
    for alt in q.get("alternatives") or []:
        letra = str(alt.get("letter") or "").strip().upper()
        texto = str(alt.get("text") or "").strip()
        if letra in ("A", "B", "C", "D", "E") and texto:
            alternativas[letra] = texto
    gabarito = str(q.get("correctAlternative") or "").strip().upper()
    if sorted(alternativas) != ["A", "B", "C", "D", "E"]:
        return None
    if gabarito not in alternativas:
        return None
    lingua = str(q.get("language") or "").strip().lower()
    disciplina = str(q.get("discipline") or "").strip().lower()
    area = AREAS.get(disciplina, disciplina or "ENEM")
    questao_id = f"ENEM-{ano}-{indice}"
    if lingua and lingua not in ("português", "portugues", "pt", ""):
        # Inglês e espanhol: a mesma posição do caderno tem 2 questões
        # (uma em cada língua). O id leva a língua para não colidir.
        questao_id += "-" + lingua[:2]
    return {
        "id": questao_id,
        "origem": "ENEM",
        "ano": ano,
        "area": area,
        "disciplina": disciplina or area,
        "tema": None,
        "dificuldade": "nao_classificada",
        "dificuldade_b_tri": None,
        "enunciado": q.get("context") or "",
        "pergunta": q.get("alternativesIntroduction") or "",
        "alternativas": alternativas,
        "gabarito": gabarito,
        "imagens": _imagens_da_questao(q),
        "fonte": "INEP / enem.dev",
        "anulado": bool(q.get("nullified") or q.get("anulada")),
    }


def baixar_ano(ano, maximo=None):
    """Baixa todas as questões de um ano, paginando (limite 50)."""
    questoes = []
    offset = 0
    while True:
        url = f"{BASE_URL}/exams/{ano}/questions?limit=50&offset={offset}"
        req = urllib.request.Request(url, headers={"User-Agent": "BancoDeProvasBrasil/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                dados = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            print(f"  [ano {ano}] HTTP {e.code} em {url} — parando este ano.", file=sys.stderr)
            break
        except Exception as e:  # noqa: BLE001 - erro de rede vai para a tela
            print(f"  [ano {ano}] Erro de rede: {e} — parando este ano.", file=sys.stderr)
            break
        lote = dados.get("questions") or []
        if not lote:
            break
        for q in lote:
            norm = normalizar(q)
            if norm:
                questoes.append(norm)
            if maximo and len(questoes) >= maximo:
                return questoes
        offset += 50
        if not dados.get("metadata", {}).get("hasMore"):
            break
        time.sleep(1)  # a API aceita 1 requisição por segundo
    return questoes


def parse_anos(texto):
    if "-" in texto:
        ini, fim = texto.split("-", 1)
        return list(range(int(ini), int(fim) + 1))
    return [int(x) for x in texto.split(",") if x.strip()]


def main():
    parser = argparse.ArgumentParser(description="Importa questões reais do ENEM (API enem.dev).")
    parser.add_argument("--anos", default="2009-2023",
                        help="Anos a baixar: '2023' ou '2009-2023' (padrão).")
    parser.add_argument("--saida", default="banco_enem.json",
                        help="Arquivo de saída (padrão: banco_enem.json).")
    parser.add_argument("--max-por-ano", type=int, default=0,
                        help="Limite de questões por ano (0 = sem limite). "
                             "Use 5 para um teste rápido.")
    args = parser.parse_args()
    anos = parse_anos(args.anos)
    saida = Path(args.saida)
    existentes = []
    if saida.exists():
        try:
            dados = json.loads(saida.read_text(encoding="utf-8"))
            if isinstance(dados, list):
                existentes = dados
        except Exception:
            existentes = []
    vistos = {q.get("id") for q in existentes if isinstance(q, dict)}
    total_novas = 0
    for ano in anos:
        print(f"Baixando ENEM {ano}...")
        lote = baixar_ano(ano, maximo=args.max_por_ano or None)
        novas = []
        for q in lote:
            # A API devolve a mesma questão 2x em alguns anos (índices
            # 50/100/150) — dedup também dentro do lote, não só contra
            # o arquivo existente.
            if q["id"] not in vistos:
                vistos.add(q["id"])
                novas.append(q)
        existentes.extend(novas)
        total_novas += len(novas)
        print(f"  {ano}: {len(lote)} válidas, {len(novas)} novas.")
        time.sleep(1)
    existentes.sort(key=lambda q: (q.get("ano", 0), q.get("id", "")))
    saida.write_text(json.dumps(existentes, ensure_ascii=False, indent=1),
                     encoding="utf-8")
    print(f"\nPronto: {len(existentes)} questões no total em {saida} "
          f"({total_novas} novas nesta execução).")
    print("Para usar no site, suba o banco_enem.json junto com o projeto "
          "e abra /aluno > 'Simulado com questões reais do ENEM'.")


if __name__ == "__main__":
    main()
