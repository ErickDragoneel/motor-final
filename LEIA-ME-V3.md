# Banco de Provas Brasil — v3 (08/12/2026): modo ENEM correto

Corrige o bug que o Erick encontrou na área do Aluno: a opção
"Prova Completa (Linguagens + Redação)" gerava só 10 questões.
O ENEM real não tem 10 questões e não é só Linguagens + Redação.

## A estrutura do ENEM que foi implementada

- **1º dia: 90 questões + Redação**
  - 45 de Linguagens e Códigos (Português, Literatura, Inglês,
    Artes, Educação Física)
  - 45 de Ciências Humanas (História, Geografia, Filosofia,
    Sociologia)
  - Proposta de Redação (tema + textos motivadores)
- **2º dia: 90 questões**
  - 45 de Matemática
  - 45 de Ciências da Natureza (Física, Química, Biologia)
- **Total: 180 questões + Redação.**
- **Cada área sozinha tem 45 questões:** Linguagens 45, Humanas 45,
  Matemática 45, Natureza 45.

A opção antiga ("Prova Completa (Linguagens + Redação)", 10 questões)
foi removida, junto com o código que forçava `quantidade = 10` no
modo ENEM.

## O que mudou na v3 (só `app.py` e `aluno.html`)

- **Novas opções no Aluno:** "ENEM — 1º Dia Completo (90 questões +
  Redação)", "ENEM — 2º Dia Completo (90 questões)", "ENEM —
  Linguagens (45)", "ENEM — Humanas (45)", "ENEM — Matemática (45)",
  "ENEM — Natureza (45)" e "ENEM — Redação (proposta)".
- **Geração por área (`app.py`, novos endpoints `/gerar_enem` e
  `/gerar_enem_stream`):** cada área de 45 é gerada em lotes de 10,
  reaproveitando a lógica da v2 — gabarito equilibrado por área
  (em 45 questões, 9 de cada letra; em 90, 18 de cada), cobertura
  de subtipos próprios da área (25 subtipos por área, no máximo 2
  questões do mesmo subtipo) e conferência por área. A prova vem
  organizada por área, com a numeração continuando (1º dia:
  Linguagens 1–45, Humanas 46–90) e o gabarito geral no final,
  separado por área.
- **Se uma área falhar, erro com o nome da área** — por exemplo,
  "Falha na área Linguagens e Códigos do ENEM" — e nenhuma prova
  incompleta é entregue como se estivesse completa.
- **Progresso na tela:** a página do Aluno agora usa
  `/gerar_enem_stream` e mostra o progresso por lote/área
  ("Gerando Linguagens: 20/45 questões — Progresso geral: 20/90"),
  em vez de travar a tela sem feedback. Se o streaming falhar, ela
  cai para o endpoint normal, sem progresso.
- **Aviso de tempo e custo:** ao escolher 1º ou 2º dia, a tela
  avisa que são 90 questões, que leva vários minutos (9 lotes) e
  que gasta mais créditos da OpenAI do que uma prova comum.
- **Redação:** no 1º dia (e na opção só de Redação) vem só a
  **proposta** — tema + textos motivadores + instruções. Não é uma
  redação pronta, e os textos motivadores não inventam dados nem
  citações com fonte falsa. A correção por foto, com nota ENEM de
  0 a 1000, é do lançamento de fevereiro/2027 — não foi inventada
  correção automática agora.

Nada da v2 foi quebrado: limite de 60 questões nas outras
plataformas (o ENEM é a exceção, com 45 por área / 90 por dia),
cobertura de subtipos, gabarito equilibrado, validação de
contagem, logo, hero, 404 em HTML, rodapés, rotas existentes
(`/`, `/professor`, `/aluno`, `/concurso`, `/basecurricular`,
`/gerar_prova`, `/gerar_aluno`, `/gerar_concurso`,
`/download_prova`) e nenhuma chave de API no código — use só
`OPENAI_API_KEY` no Render ou num arquivo `.env` local, que
nunca deve ir para o Git.

## Tempo e custo esperados de uma prova de 90 questões

- **Tempo:** cada lote de 10 questões leva em torno de 20 a 60
  segundos (é o tempo que a IA leva para escrever). Uma área de
  45 (5 lotes) leva cerca de 2 a 5 minutos; um dia completo de 90
  (9 lotes) leva cerca de **5 a 10 minutos**. Se a IA precisar
  refazer um lote ou substituir uma questão repetida, pode demorar
  um pouco mais. Não feche a página durante a geração.
- **Custo (OpenAI, modelo gpt-4o-mini, o mesmo do site):** cada
  lote usa até 4.000 tokens de saída. Uma prova de 90 questões
  usa até 9 lotes, ou seja, até 9 vezes o custo de uma prova de
  10 questões. O valor exato depende do preço do token na conta
  da OpenAI na hora — confira em platform.openai.com/usage.
  Por isso, para testar, comece por uma área só (45 questões)
  e só depois gere o dia completo.
- **Render gratuito:** o plano gratuito do Render pode ter
  tempo limite por requisição. Se uma prova de 90 questões
  travar no meio, gere uma área de cada vez (45 questões) e
  junte as duas — o resultado é o mesmo.

## Como testar no computador

1. Extraia este zip e entre na pasta `motor-final-atualizado-v3`.
2. Copie `.env.example` para `.env` e coloque a chave da OpenAI.
3. `pip install -r requirements.txt`
4. `uvicorn app:app --host 127.0.0.1 --port 8000`
5. Abra http://127.0.0.1:8000/aluno e teste:
   - **ENEM — Linguagens (45):** confira 45 questões, gabarito
     9 de cada letra e subtipos variados (interpretação de texto,
     literatura, inglês, artes...).
   - **ENEM — 1º Dia Completo:** confira 90 questões
     (Linguagens 1–45, Humanas 46–90) + proposta de redação no
     final, com o progresso aparecendo por lote na tela.
   - **ENEM — Redação:** confira que vem só a proposta, sem
     redação pronta.
6. Teste também uma prova normal (Professor, 12 questões) para
   confirmar que nada da v2 quebrou.

## Como publicar no Render

Substitua os arquivos do projeto por esta pasta v3 (ou suba ao
GitHub que o Render usa — lembre de fazer Commit e Push no
GitHub Desktop, senão o Render não recebe). Build
`pip install -r requirements.txt`, Start
`uvicorn app:app --host 0.0.0.0 --port $PORT` (o `Procfile`
já tem isso), variável de ambiente `OPENAI_API_KEY` com a chave
da OpenAI. Depois teste no site com Linguagens 45 antes de
gerar um dia completo de 90.

## Testes feitos (sem chave real, com IA simulada)

- `python3 -m py_compile` em todos os `.py`: OK.
- Linguagens 45: 45/45 questões, gabarito 9 de cada letra,
  25 subtipos diferentes, 5 eventos de progresso.
- 1º dia: 90/90 questões (45+45) + proposta de redação,
  gabarito geral 18 de cada letra, numeração 1–45 e 46–90.
- 2º dia: 90/90 questões, sem redação.
- Redação sozinha: só a proposta, 0 questões.
- IA repetitiva (só 3 subtipos): erro claro com o nome da área
  ("Falha na área Linguagens e Códigos do ENEM"), sem prova
  parcial entregue.
- Prova normal da v2 (Figuras de Linguagem, 12 questões) ainda
  funciona: 12/12, gabarito equilibrado, 12 subtipos.
- Servidor sem chave (TestClient): `/`, `/aluno`, `/professor`,
  `/concurso`, `/basecurricular` e `/logo.png` retornam 200;
  404 em HTML; `/gerar_enem_stream?modo=linguagens` devolve
  eventos de progresso e termina com 45 questões.
- **Não testado ao vivo:** geração real de 45/90 questões com
  a OpenAI — não havia chave válida para usar. O Erick precisa
  fazer esse teste depois do deploy, com a chave dele, começando
  por uma área de 45.
