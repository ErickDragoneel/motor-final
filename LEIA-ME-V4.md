# Banco de Provas Brasil — v4 (08/12/2026): prova interativa no site

Esta versão atende ao feedback do Erick depois de testar a v3 com um
aluno: as questões estavam todas no mesmo estilo, sem diversidade e
sem imagens, o gabarito aparecia no final da prova para o aluno ver,
e o ENEM estava separado por área.

## 1. Aluno e Concurso respondem no site (a mudança principal)

Antes, a prova vinha como texto e o gabarito aparecia no final — o
aluno via as respostas antes de responder. Agora:

- Na página do **Aluno** e na do **Concurso**, as questões aparecem
  como cartões clicáveis (A, B, C, D, E). O aluno marca as respostas
  e clica em **"Entregar prova"**.
- Só depois da entrega ele vê: **quantas acertou, quais errou e a
  nota de 0 a 1000**. As certas ficam verdes e as erradas, vermelhas.
- O gabarito **não aparece antes da entrega**: ele fica guardado no
  servidor (em memória, identificado por um `prova_id`), e nunca vai
  para o HTML antes da entrega.

Novos endpoints (`app.py`):
- `GET /gerar_prova_interativa` — simulado do Aluno (matéria, turma,
  tema, até 60 questões). Devolve as questões **sem gabarito**.
- `GET /gerar_concurso_interativo` — simulado do Concurso por banca.
  Se a banca cobra redação, já vem a proposta de redação junto.
- `GET /gerar_enem_interativo` e `GET /gerar_enem_interativo_stream`
  — ENEM interativo, com progresso por lote/área.
- `POST /entregar_prova` — recebe `{prova_id, respostas}` e devolve
  acertos, erros, nota (0 a 1000) e, questão por questão, a resposta
  do aluno e a correta. **Só aqui o gabarito é revelado.**

Limite conhecido: sem login ainda (o login chega com a versão
profissional, a partir de 16/12, e os códigos de professor em
fevereiro/2027), a prova fica guardada só na memória do servidor e
some se o servidor reiniciar. Se isso acontecer, a entrega devolve
um erro claro pedindo para gerar a prova novamente. Nenhum dado
pessoal é guardado.

## 2. ENEM completo, sem separar por área

Na página do Aluno **não há mais** as opções separadas de Linguagens,
Humanas, Matemática ou Natureza. O ENEM é uma prova só, gigante:

- **ENEM Completo — 1º Dia (90 questões + Redação):** 45 de
  Linguagens e Códigos + 45 de Ciências Humanas + Redação.
- **ENEM Completo — 2º Dia (90 questões):** 45 de Matemática + 45 de
  Ciências da Natureza.
- **ENEM Completo — 2 Dias (180 questões + Redação):** o ENEM inteiro.

(Ainda existe o simulado por matéria, separado, para treinar um
assunto só.)

**Redação — um tema diferente por prova:** cada prova do ENEM sorteia
um tema atual e importante para a sociedade, de uma lista de 16
temas — diversidade cultural, diversidade sexual e identidade de
gênero, proteção ambiental e mudanças climáticas, minerais raros e
transição energética, inteligência artificial e desinformação, saúde
mental dos jovens, desigualdade social, violência contra a mulher,
futuro do trabalho, inclusão digital, Amazônia e povos indígenas,
envelhecimento da população, segurança alimentar, mobilidade urbana,
fake news e democracia, consumo consciente. O código não repete um
tema já usado enquanto houver outro disponível.

A redação continua sendo **só a proposta** (tema + textos
motivadores + instruções). A correção por foto, com nota ENEM de 0 a
1000, é do lançamento de fevereiro/2027 — **não foi inventada**
correção automática agora.

## 3. Professor — questões mais difíceis e com mais diversidade

O prompt do professor (`app.py`, `_montar_prompt`) agora exige:

- **Interpretação e aplicação, não localização:** a resposta correta
  **não pode estar escrita de forma literal no texto base**. O aluno
  tem de pensar, relacionar ideias, calcular ou aplicar o conceito.
  Os distratores (alternativas erradas) têm de ser plausíveis.
- **Formatos variados:** misturar texto base interpretativo, tabela,
  gráfico descrito em texto, situação-problema do dia a dia e questão
  conceitual. **Nunca todas as questões no mesmo estilo.**
- Mantidos da v2/v3: cobertura de subtipos diferentes (um subtipo
  por questão), gabarito equilibrado A–E (nunca 3 seguidas iguais,
  cada letra com contagem parecida) e validação da quantidade.

## 4. Imagens e gráficos — o que foi feito agora

Gerar uma imagem real por IA em cada questão seria caro e lento
(uma prova de 60 questões = 60 imagens), por isso **não foi
prometida geração de imagem real nesta versão**. O que foi feito:

- A IA agora pode incluir uma linha `CONTEXTO VISUAL:` em cada
  questão, descrevendo em texto uma figura, tabela ou gráfico com os
  dados que o aluno precisa interpretar — inclusive tabela em
  Markdown com valores. A pergunta tem de depender desse contexto.
- O site mostra esse contexto num cartão amarelo ("Figura / Tabela /
  Gráfico") antes do texto base, nas telas do Aluno e do Concurso.
- Isso vale principalmente para Matemática, Química, Física,
  Biologia e Geografia, quando o tema pedir.

## 5. Base Curricular — não mexida

A rota `/basecurricular` e o arquivo `basecurricular.html` continuam
**exatamente como estavam na v3**. A ideia de trocar a Base
Curricular por Universidade (com setor de aluno e de professor) é
uma decisão futura do Erick, fora desta versão.

## O que não mudou

Limite de 60 questões nas outras plataformas; ENEM com 45 por área /
90 por dia / 180 completo; cobertura de subtipos; gabarito
equilibrado; validação de contagem (nunca entrega prova parcial em
silêncio); logo; página inicial; erro 404 em HTML; rodapés; rotas
antigas preservadas (`/`, `/professor`, `/aluno`, `/concurso`,
`/basecurricular`, `/gerar_prova`, `/gerar_aluno`,
`/gerar_concurso`, `/gerar_enem`, `/gerar_enem_stream`,
`/download_prova`); nenhuma chave de API no código — use só
`OPENAI_API_KEY` no Render (Environment) ou num `.env` local, que
nunca deve ir para o Git.

## ATUALIZAÇÃO da v4 — 08/12/2026 (continua sendo v4, NÃO foi criada v5)

Decisão do Erick, conversando com o B-Tester:

1. **Base Curricular RETIRADA.** O site agora tem só **3 plataformas:
   Aluno, Professor e Concurso**. Removidos: o card da Base Curricular
   da inicial, a rota `/basecurricular` do `app.py` e o preço de
   R$ 34,90 da Base Curricular. A inicial agora diz "3 plataformas
   em 1 site". O arquivo `basecurricular.html` foi arquivado como
   `basecurricular.html.arquivada-v4-removida` dentro da pasta (não
   vai no zip e não é servido) e `/basecurricular` agora devolve
   404 em HTML. **Universidade NÃO foi criada** — é um projeto muito
   amplo (muitas universidades e cursos, cada uma trabalha de um
   jeito), fica para pensar depois.
2. **Concurso por banca — estilo e dificuldade da banca.** As questões
   oficiais das bancas não estão disponíveis para copiar, então o
   prompt (`PERFIS_BANCA` em `app.py`) gera questões **novas e
   inéditas no estilo e na dificuldade da banca escolhida**, sem
   reproduzir nenhuma prova inteira: Cebraspe (julgamento, texto
   denso, pegadinhas), FGV (texto longo, interpretação profunda),
   FCC (direta, letra da lei), VUNESP (direta, objetiva), AOCP,
   Cesgranrio, IBFC, Quadrix e IDECAN. Dificuldade de concurso de
   verdade, nunca questão básica de escola. Corrigido também: antes
   o tema da prova de concurso era o nome da banca; agora o tema é
   o cargo/tema digitado e a banca vai só como estilo.
3. **Redação: NÃO foi implementada correção.** A redação continua
   **só como proposta de tema** (ENEM e concurso que cobra redação).
   A correção por foto fica para depois.
4. **Professor — dificuldade modulada e mais variedade.** Cada prova
   mistura cerca de 3 questões fáceis, 4 médias e 3 difíceis a cada
   10 (ajustado ao nível da turma), cada questão traz uma linha
   `DIFICULDADE: Facil/Media/Dificil`, e o prompt exige variar
   também o **tipo** de questão (interpretação, aplicação, análise/
   comparação, cálculo/raciocínio, conceitual direta) e o formato
   (texto, tabela, gráfico descrito, situação-problema). A
   conferência do professor agora mostra também a mistura de
   dificuldade (ex.: `Dificuldade (Facil:Media:Dificil): 3:4:3`).
   Mantidos: cobertura de subtipos, gabarito equilibrado A–E,
   validação de contagem e limite de 60 questões.
5. **Bug corrigido no caminho:** `_gerar_proposta_redacao` era
   definida com 1 argumento, mas era chamada com 2 (cliente e tema)
   em 3 lugares — isso quebrava o ENEM com redação e o Concurso
   com redação. Agora a função aceita o tema escolhido e usa
   exatamente esse tema na proposta.

## O que ficou para depois (próximas fases)

1. **Banco de questões reais do ENEM e de concursos:** em vez de
   gerar todas as questões com IA, usar questões reais do ENEM
   (2009–2026, separadas por nível fácil/médio/difícil) e provas
   anteriores das bancas, para gerar questões no estilo exato da
   banca. Isso exige conseguir o banco de dados (Inep/Qconcursos ou
   outro) e uma forma legal de usá-lo — não foi feito nesta versão.
2. **Geração de imagens reais por IA** nas questões (figuras,
   gráficos e diagramas de verdade, e não só descritos em texto).
3. **Correção da redação por foto** (nota ENEM 0–1000), login com
   cadastro e histórico do aluno — lançamento de fevereiro/2027.
4. **Universidade** — o Erick decidiu que NÃO vai rolar agora; fica
   para pensar depois, não nesta versão.

## Tempo e custo

- Simulado de 10 questões: cerca de 20–60 segundos.
- ENEM 1º ou 2º dia (90 questões, 9 lotes): **5 a 10 minutos**,
  com progresso na tela. ENEM completo (180 questões, 18 lotes):
  **10 a 20 minutos**. Não feche a página durante a geração.
- Cada lote usa até 4.000 tokens de saída (gpt-4o-mini): uma prova
  de 90 custa até 9 vezes uma prova de 10; a de 180, até 18 vezes.
  Teste primeiro um simulado pequeno e um dia do ENEM, antes do
  completo.

## Como testar localmente

1. Extrair o zip e entrar em `motor-final-atualizado-v4`.
2. Copiar `.env.example` para `.env` e colocar a chave NOVA da
   OpenAI: `OPENAI_API_KEY=...`
3. `pip install -r requirements.txt`
4. `uvicorn app:app --host 127.0.0.1 --port 8000` e abrir
   http://127.0.0.1:8000
5. **Aluno:** escolher "ENEM Completo — 1º Dia", gerar, responder
   algumas questões, clicar em "Entregar prova" e conferir: o
   gabarito não aparece antes da entrega; depois, aparecem acertos,
   erros e nota de 0 a 1000, com certas em verde e erradas em
   vermelho. Depois, gerar outro 1º dia e conferir se o tema da
   redação mudou.
6. **Concurso:** escolher uma banca que cobra redação, gerar,
   responder e entregar.
7. **Professor:** gerar uma prova de Matemática ou Química com tema,
   e conferir se há questões com tabela/gráfico descrito e se as
   respostas exigem interpretação (não estão copiadas do texto).

## Como publicar no Render

Substituir os arquivos do projeto por esta pasta (ou subir ao GitHub
que o Render usa — **fazer Commit to main e Push origin no GitHub
Desktop, senão o Render não recebe**). Build
`pip install -r requirements.txt`, Start
`uvicorn app:app --host 0.0.0.0 --port $PORT` (o `Procfile` já tem
isso), e definir `OPENAI_API_KEY` com a chave NOVA em Environment.
Depois, testar no site: Aluno → ENEM 1º dia → responder → entregar.

## Testes feitos (IA simulada, sem chave real)

- `python3 -m py_compile` em todos os `.py`: OK.
- Prompt do professor contém as regras de dificuldade e de
  `CONTEXTO VISUAL`.
- 16 temas de redação sorteados em sequência, todos diferentes.
- Prova de aluno com 5 questões simuladas: o JSON de geração **não
  contém o gabarito**; entregar com 3 certas e 2 erradas devolve
  **3 acertos, 2 erros, nota 600**.
- Concurso (FGV, com redação): sem gabarito antes da entrega, com
  proposta de redação.
- ENEM 1º dia por streaming (IA simulada): **90 questões, 2 áreas,
  redação com tema atual**, sem gabarito no stream; entregar 90
  respostas "A" dá 18 acertos e nota 200 (gabarito equilibrado,
  9 de cada letra por área).
- Rotas `/`, `/logo.png`, `/basecurricular` retornam 200; 404 em HTML.
- **Não testado ao vivo com a OpenAI** — não havia chave válida.
  A geração real (principalmente ENEM de 90/180 questões) precisa
  ser testada pelo Erick depois do deploy, com a chave dele.

## Testes da atualização da v4 (08/12/2026, IA simulada, sem chave real)

- `python3 -m py_compile` em todos os `.py`: OK.
- `/basecurricular` devolve **404 em HTML**; `/`, `/professor`,
  `/aluno`, `/concurso` e `/logo.png` retornam **200**; a inicial
  fala em **3 plataformas** e não tem mais card nem preço da Base
  Curricular.
- Prompt do professor contém a mistura de dificuldade (3 fáceis,
  4 médias, 3 difíceis a cada 10) e a linha `DIFICULDADE:`; uma
  prova simulada de 10 questões com dificuldades marcadas devolve
  o resumo `Facil:3 Media:4 Dificil:3` na conferência.
- Prompt do concurso contém o perfil da banca escolhida (testado
  com Cebraspe e FGV); o tema da prova é o cargo/tema digitado,
  não o nome da banca.
- `_gerar_proposta_redacao(client, tema)` aceita o tema e o usa na
  proposta (antes quebrava com 2 argumentos).
- Zero ocorrências de chave de API no zip.
