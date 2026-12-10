# Código por escola/cursinho — Banco de Provas Brasil (v4, 10/12/2026, SEM criar v5)

A escola (ou o cursinho) paga um **pacote fechado** e os professores e
alunos dela usam o site **sem pagar individualmente**. Cada escola tem
um **código** (ex.: `SERMAIS-2027`). Quem tem o código **e** está na
lista de e-mails da escola entra de graça, enquanto o pacote estiver
dentro do prazo.

**O que NÃO mudou:** o bloqueio pós-beta continua exatamente igual
(beta grátis até 16/12/2026; a partir de 17/12/2026, gerar prova,
responder no site e corrigir por foto exigem login + assinatura ativa
— ou admin, família, ou código de escola válido). O envio continua
segurado para depois de 16/12, como o Erick pediu.

**Arquivos novos:** `escolas.json` (a lista de escolas, códigos e
e-mails liberados — JSON local, igual a `familia.json`) e
`teste_codigos_escola.py` (o teste, 52 verificações).
**Arquivos mexidos:** `auth.py` (a lógica das escolas, na mesma
seção da família), `app.py` (o portão pós-beta, o cadastro com
código e os endpoints de admin), `cadastro.html` (campo do código),
`planos.html` (vincular código numa conta que já existe) e
`admin.html` (o painel de escolas).

---

## 1. Como o Erick cria o código (no painel de admin)

1. Faça login com a sua conta de admin (Erick) e abra **/admin**.
2. Desça até o cartão **"🏫 Escolas e cursinhos — código por escola"**.
3. Preencha:
   - **Nome da escola ou do cursinho** — ex.: `Colégio Ser Mais`.
   - **Tipo** — Escola ou Cursinho.
   - **Pacote** — Pequeno, Médio ou Grande. Os limites já vêm
     preenchidos do pacote, pela tabela de pacotes
     (`pacotes-escola-cursinho.md`):
     - Escola Pequena: 10 professores / 150 alunos / 6 turmas / 150 redações por mês.
     - Escola Média: 20 professores / 400 alunos / 16 turmas / 400 redações por mês.
     - Escola Grande: 40 professores / 900 alunos / 36 turmas / 900 redações por mês.
     - Cursinho Pequeno: 8 professores / 120 alunos / 4 turmas / 240 redações por mês.
     - Cursinho Médio: 15 professores / 300 alunos / 10 turmas / 600 redações por mês.
     - Cursinho Grande: 25 professores / 600 alunos / 20 turmas / 1200 redações por mês.
   - **Prazo do pacote** — 3 meses (sem desconto), 6 meses (10% de
     desconto) ou 12 meses (20% de desconto). A validade é calculada
     sozinha: fim = dia da criação + prazo. Ex.: criado em 10/12/2026
     com 6 meses, vale até 10/06/2027.
   - **Código (opcional)** — ex.: `SERMAIS-2027`. Se deixar em branco,
     o site cria o código pelo nome (ex.: "Colégio Ser Mais" vira
     `SERMAIS-2027`).
4. Clique em **"Criar código da escola"**. O site mostra o código e a
   validade. **Passe esse código para a coordenação da escola** — é
   ela quem repassa para os professores e alunos.

> O prazo começa a contar no dia em que você cria o código. Crie o
> código só depois que a escola fechar o pacote, para o prazo não
> começar antes da hora.

## 2. Como o Erick cadastra os e-mails (a lista liberada)

1. No painel, clique em **"Ver detalhes"** da escola.
2. Cole a lista de e-mails que a escola enviou na caixa
   **"Colar lista de e-mails"**, um e-mail por linha. Pode escrever
   só o e-mail (vale o tipo escolhido em "Tipo desta lista") ou
   escrever o tipo junto, para misturar os dois na mesma lista:
   ```
   professora@escola.com,professor
   aluno1@escola.com,aluno
   aluno2@escola.com,aluno
   ```
3. Escolha o **tipo desta lista** (Aluno ou Professor) para as linhas
   que não dizem o tipo.
4. Clique em **"Adicionar e-mails à lista"**. O site diz quantos
   entraram e avisa quais linhas não entraram (e-mail inválido ou
   e-mail que já estava na lista) — sem apagar nada.

**Regras da lista:**
- Só quem está na lista consegue criar conta com o código. Quem não
  está na lista recebe a mensagem: *"Seu e-mail não está na lista
  liberada dessa escola. Fale com a coordenação para incluir o seu
  e-mail na lista do código."* — e a conta **não** é criada.
- O tipo tem de bater: um e-mail liberado como aluno não consegue
  entrar como professor (e vice-versa).
- O limite do pacote vale na hora do cadastro: se o pacote já tem
  15 professores (Cursinho Médio), o 16º professor é recusado com
  a mensagem de limite atingido.
- Dá para colar a lista em várias vezes: os e-mails novos entram e
  os repetidos são só avisados.

## 3. Como o professor/aluno entra (cria a própria conta)

1. A pessoa abre **/cadastro** (Criar conta).
2. Preenche nome, e-mail e **a própria senha** (mínimo 6 caracteres).
3. No campo **"Código da escola/cursinho"**, digita o código
   (ex.: `SERMAIS-2027`) e escolhe se é **Professor(a)** ou
   **Aluno(a)**.
4. Clica em **"CRIAR MINHA CONTA"**. Se o e-mail estiver na lista
   daquele código e houver vaga no limite, a conta é criada na hora
   e já fica vinculada ao pacote da escola (válido até a data de
   fim, mostrada na tela).

**O que o Erick NÃO faz:** ele não cria senha para ninguém e não
recebe senha de ninguém. A senha é só da pessoa — fica guardada só
como hash, e **nunca aparece no painel de admin**.

**Quem já tinha conta** (criou durante a beta, antes de receber o
código): não precisa criar outra. É só fazer login, abrir **/planos**
e usar o cartão **"🏫 Sou professor(a) ou aluno(a) de uma escola
parceira"** para vincular o código à conta que já existe. Vale a
mesma regra: o e-mail precisa estar na lista daquele código.

## 4. O que o Erick vê no painel, por escola

No cartão da escola, em **"Ver detalhes"**:
- **Código, validade e status** (Ativo, Desativado ou Vencido).
- **Professores e alunos que já entraram** — ex.: `1/15 (faltam 14)`
  e `1/300 (faltam 299)` — e a lista de quem entrou, com nome,
  e-mail e tipo.
- **Lista liberada** — todos os e-mails cadastrados, com o tipo e
  se a pessoa já entrou ou ainda não.
- **Redações neste mês** — ex.: `0/600`: quantas redações a IA já
  corrigiu neste mês para todo mundo do código, e o limite do
  pacote. Quando a cota acaba, a correção de redação por foto é
  recusada com mensagem clara, sem gastar IA.

## 5. Como tirar alguém e como encerrar o pacote

- **Tirar uma pessoa:** em "Ver detalhes", na lista liberada, clique
  em **Remover** no e-mail dela. Se ela já tinha conta, **o acesso
  dela é bloqueado na hora** — ela volta a precisar de assinatura.
- **Encerrar o pacote:** clique em **Desativar** na escola. Todo
  mundo daquela escola perde o acesso pelo código na hora e volta a
  precisar de assinatura. Dá para **Ativar** de novo, mas só se o
  pacote ainda estiver dentro do prazo: se já venceu, ativar não
  devolve o acesso — é preciso criar um código novo com o prazo
  renovado.
- **Pacote vencido:** quando passa a data de fim, o acesso de todo
  mundo da escola é bloqueado sozinho, sem o Erick precisar fazer
  nada. Na tela, a pessoa é mandada para /planos.

## 6. Depois da beta (a partir de 17/12/2026)

O acesso da escola respeita o mesmo bloqueio dos outros acessos:
para gerar prova, responder no site e corrigir por foto, é preciso
estar logado **e** ter uma destas coisas: ser admin, estar na
família, ter assinatura ativa **ou** ter entrado por um código de
escola válido e dentro do prazo. Sem login, o site manda para
/login; logado sem acesso, manda para /planos.

Enquanto a beta estiver valendo (até 16/12/2026), todo mundo entra
como antes, com ou sem login — o código só começa a fazer diferença
depois do dia 16.

---

## Testes (IA simulada, sem chave real, sem pagamento real)

Rode: `python3 teste_codigos_escola.py` — **52 verificações, todas
passaram**. O teste copia o projeto para uma pasta temporária (não
suja os arquivos de verdade) e simula as datas com `BETA_HOJE`:

- Criar código SERMAIS-2027 (Cursinho Médio, 6 meses): limites
  15/300/10/600 e fim = 10/06/2027.
- Código sugerido pelo nome (sem digitar): "Colégio New Way" vira
  `NEWWAY-2026`, com os limites da Escola Pequena.
- Cadastrar 2 e-mails de uma vez (1 professor, 1 aluno); linha
  duplicada e e-mail inválido são avisados, sem quebrar a lista.
- E-mail liberado entra com o código e cria a própria senha e
  conta (professor e aluno; código em minúsculas também vale).
- E-mail fora da lista é recusado com mensagem clara e a conta
  **não** é criada.
- Tipo errado é recusado (e-mail liberado como aluno não entra
  como professor).
- Limite do pacote: escola com no máximo 1 aluno — o 1º entra,
  o 2º é recusado por limite atingido.
- Desativar o código: depois da beta, o acesso é bloqueado
  (/api/acesso manda para /planos e o portão bloqueia a geração);
  reativar libera de novo.
- Pacote vencido (data simulada 11/06/2027, depois do fim
  10/06/2027): acesso bloqueado.
- Remover o e-mail da lista: o acesso é bloqueado na hora, mesmo
  com o código ativo e dentro do prazo; quem continua na lista
  continua liberado.
- Resumo do admin: quantos entraram, quantos faltam no limite,
  quem entrou, redações do mês — **sem nenhuma senha no resumo**.
- Quem não é admin não cria código nem lista escolas.
- Conta que já existia vincula o código depois
  (/api/vincular-escola) e passa a ter acesso; vincular 2 vezes
  é recusado.
- `python3 -m py_compile` em todos os `.py`: OK.
- Teste anterior (`teste_retentativas_v4.py`) continua passando
  — nada da geração de provas foi mexido.

**Não testado ao vivo:** o fluxo no site com a chave real e o
Render (o envio continua segurado para depois de 16/12, como o
Erick pediu). Depois do deploy, o Erick precisa testar: criar o
código SERMAIS-2027 no painel, colar 2 e-mails, criar as 2 contas
com o código e tentar entrar com um e-mail fora da lista.

## Limites conhecidos

- Os dados ficam em arquivos JSON locais (`escolas.json`,
  `usuarios.json`), como o resto do projeto. Funcionam no Render,
  mas voltam vazios se o serviço for recriado do zero. No
  lançamento (fevereiro/2027), o ideal é trocar por PostgreSQL,
  como já anotado para o login.
- O limite de **turmas** do pacote está registrado no código, mas
  o site ainda não impede o professor de criar uma turma além do
  limite — as turmas são nomes digitados pelo professor, sem
  cadastro prévio. O limite que vale hoje é o de professores e
  alunos (na hora do cadastro) e o de redações por mês (na hora
  da correção por foto).
