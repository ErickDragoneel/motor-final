# Banco de Provas Brasil — versão atualizada (dez/2026)

Código completo, pronto para copiar, colar e publicar no Render.
É só substituir a pasta do projeto por esta e publicar de novo.

## O que mudou

### app.py (o principal)
- Limite de 60 questões em todas as plataformas. Antes, `/gerar_prova`
  cortava tudo para 10, e `/gerar_aluno` e `/gerar_concurso` chamavam
  essa mesma função — por isso o limite de 60 deles nunca funcionava.
- Geração em lotes de 10 questões por chamada à IA (o limite antigo de
  4000 tokens não cabe 60 questões numa chamada só). Os lotes são
  juntados e renumerados de 1 até a quantidade pedida.
- Validação da quantidade: se a IA gerar menos que o pedido, o código
  tenta completar com mais uma chamada. Se ainda assim vier incompleto,
  devolve um erro claro dizendo quantas questões vieram — nunca entrega
  prova parcial em silêncio, como se estivesse completa.
- Gabarito: o prompt agora exige 5 alternativas A–E, gabarito variado e
  equilibrado, com no máximo 2 respostas seguidas com a mesma letra.
  Depois de gerar, o código confere: se houver 3 seguidas iguais,
  embaralha as alternativas daquela questão (a correta continua correta,
  só muda de letra). O gabarito final vai só no final, separado da prova
  do aluno.
- Tema: o prompt agora obriga todas as questões a serem só da matéria
  e do tema digitado. Se o tema estiver em branco, usa o tema mais
  cobrado da BNCC daquela matéria/turma.
- Rota `/logo.png` criada: a logo existia no projeto, mas o app não a
  servia — por isso ela não aparecia e virava só texto. Também foi
  criado `/favicon.ico` com a mesma logo.
- Erro 404 agora devolve uma página HTML simples e bonita, com link
  para a inicial, em vez de JSON cru do FastAPI.
- O app agora acha os arquivos pela pasta do próprio `app.py`
  (antes dependia da pasta de onde o servidor era iniciado).
- Sem a chave da OpenAI, a inicial continua abrindo. Só a geração
  devolve erro claro pedindo para configurar a chave.

### index.html (página inicial)
- Hero profissional: título, frase do que o site faz, botão
  "Gerar minha primeira prova", selo "Beta grátis até 16/12/2026 •
  Lançamento em fevereiro/2027".
- Como funciona em 3 passos e preços do lançamento
  (Professor R$ 29,90 / Aluno R$ 14,90 / Concurseiro R$ 39,90 /
  Base Curricular R$ 34,90 por mês).
- Sem depoimentos, escolas parceiras ou números de usuários inventados.
- Visual azul/branco mantido. A logo agora carrega de `/logo.png`.

### professor.html, aluno.html, concurso.html, basecurricular.html
- Campo de quantidade agora permite até 60 em todas (antes o
  professor estava travado em 20 no campo e em 10 no servidor).
- Rodapé simples no final de cada página, igual ao da inicial,
  com contato@bancodeprovasbrasil.com.br e © 2026.
- Aluno, concurso e base curricular agora mostram o erro da geração
  na tela, em vez de ficar em branco.

### gerador_perguntas.py — URGENTE
- A chave da OpenAI que estava escrita direto no código foi REMOVIDA.
  Agora usa só a variável de ambiente `OPENAI_API_KEY`.
- Também recebeu as regras de tema e de gabarito (máx. 2 seguidas).

### gerar_prova.py (script avulso, não usado pelo site)
- Só o prompt: regras de tema e de gabarito (máx. 2 seguidas) e um
  aviso no terminal se o gabarito vier com 3 seguidas iguais.

## ATENÇÃO — revogue a chave antiga

A chave da OpenAI que estava escrita em `gerador_perguntas.py` (e num
arquivo `chave de acesso.txt`, que foi excluído desta versão) já
circulou em código. Ela pode ter sido copiada por qualquer pessoa que
teve acesso ao zip.

1. Entre em https://platform.openai.com/api-keys
2. Apague/revogue a chave antiga.
3. Crie uma chave nova e coloque só no Render (aba Environment) ou
   num arquivo `.env` local — nunca dentro do código nem no Git.

Sem revogar, qualquer pessoa com a chave antiga pode gastar crédito
na sua conta da OpenAI.

## Como testar no computador

1. Extraia este zip e entre na pasta `motor-final-atualizado`.
2. Crie um arquivo `.env` (copie o `.env.example`) com:
   `OPENAI_API_KEY=sua-chave-nova`
3. Instale as dependências:
   `pip install -r requirements.txt`
4. Rode: `uvicorn app:app --host 127.0.0.1 --port 8000`
5. Abra http://127.0.0.1:8000 — a inicial deve carregar com a logo.
6. Teste gerar uma prova de 10 e uma de 60 questões, em Português
   e em Matemática, com um tema digitado. Confira a contagem e o
   gabarito no final (no máximo 2 letras iguais seguidas).
7. Sem a chave, a inicial abre normal e a geração devolve erro claro.

## Como publicar no Render

1. Substitua os arquivos do projeto por esta pasta (ou faça upload
   deste zip no GitHub, no repositório que o Render usa).
2. No Render, no serviço do site, confira:
   - Build: `pip install -r requirements.txt`
   - Start: `uvicorn app:app --host 0.0.0.0 --port $PORT`
     (o `Procfile` já tem isso)
   - Environment: `OPENAI_API_KEY` = chave NOVA da OpenAI.
3. Faça o deploy e teste no site: inicial com logo, `/logo.png`
   abrindo, e uma prova de 60 questões.

## O que NÃO mudou (fica para fevereiro/2027)

Login, cadastro, redação por foto, banco de dados, pagamento e
códigos de professor/escola — nada disso foi inventado aqui.
As rotas continuam as mesmas:
`/`, `/professor`, `/aluno`, `/concurso`, `/basecurricular`,
`/gerar_prova`, `/gerar_aluno`, `/gerar_concurso`, `/download_prova`.
