# Nível das questões: ENEM mais difícil, resposta fora do texto — 11/12/2026 (v4, SEM criar v5)

O Brian (Bita), testador, avisou o Erick: as provas do ENEM geradas estavam muito fáceis, nível 2º ano do Ensino Médio, questões pequenas e com a resposta dentro da própria questão. Ele tem razão — e a medição confirmou.

**O que estava errado (medido no banco real, `banco_enem.json`, 2.538 questões 2009–2023):**
- Enunciado+pergunta do ENEM real: média **105 palavras / 684 caracteres**, mediana 100 palavras / 645 caracteres; **Linguagens: média 149 palavras / 938 caracteres** (p90: 190 palavras / 1.195 caracteres); 441 questões têm mais de 1.000 caracteres. O ENEM real é LONGO e pede interpretação.
- O prompt antigo pedia TEXTO BASE de **100–130 palavras** — e a IA entregava menos ainda.
- Pior: o parâmetro `nivel` **não era dificuldade, era a TURMA** (1º ano, 2º ano, 3º ano...). Não existia nenhuma escolha de dificuldade: o prompt sempre misturava 3 fáceis / 4 médias / 3 difíceis, então mesmo pedindo "difícil" a prova vinha com questões fáceis. E o limite de saída era de 4.000 tokens por lote de 10 — 10 textos longos nem cabiam, a IA cortava as últimas questões ou encurtava o texto.

**O que mudou (só `app.py`, `professor.html` e teste novo):**
1. **ENEM com regra própria de texto longo:** cada questão tem TEXTO BASE de **150 a 250 palavras** (Linguagens e Humanas: 180 a 280; Matemática e Natureza: 120 a 200, com dados/tabela quando o tema pedir), com autor e fonte no fim, e pelo menos 1 em cada 3 questões usa DOIS textos (TEXTO I e TEXTO II) para comparar. Em cada lote de 10: **7 difíceis e 3 médias, NENHUMA fácil.**
2. **Professor escolhe a dificuldade na tela** (campo novo "📶 Dificuldade da prova" em `professor.html`, passado como `&dificuldade=` nas rotas `/gerar_prova` e `/gerar_prova_stream`): **Fácil** = texto curto de 40–70 palavras, pergunta direta, nível 2º ano no máximo; **Média** = 90–140 palavras, interpretação moderada; **Difícil** = 180–280 palavras, texto denso e complexo, nível Machado de Assis / ENEM difícil, exigindo análise e inferência. **Mista** (padrão) mantém a mistura antiga 3/4/3. Quando o professor escolhe um nível, TODAS as questões do lote são daquele nível — sem misturar.
3. **Regra anti-resposta-explícita (vale para ENEM, Difícil, Média e Mista):** a correta NUNCA pode ser frase copiada do texto base, nem a única alternativa que repete as palavras do enunciado. Quem ler SÓ a pergunta, sem o texto, NÃO pode acertar. Os distratores usam ideias do próprio texto, mas invertendo, generalizando demais ou trocando causa por efeito — nunca absurdos óbvios. Função nova `_resposta_explicita_no_texto()` detecta quando uma frase longa (8+ palavras) da alternativa correta aparece idêntica no texto base (usada nos testes).
4. **Limite de saída maior:** 12.000 tokens por lote no ENEM/Difícil e 8.000 nos demais (antes: 4.000 para todos). Custo por lote sobe, mas era o que cortava os textos longos.
5. **Regras mantidas:** gabarito A–E equilibrado, no máximo 2 seguidas com a mesma letra, subtipos variados, recuperação automática até 3 tentativas, ENEM 90/dia e 180/2 dias. Nada de v5.

**Testes** (`teste_nivel_v4.py`, 5 verificações, IA simulada, sem chave real): prompt ENEM com 150–250 palavras, 7 difíceis/3 médias, nenhuma fácil e anti-resposta; prompts Fácil/Média/Difícil/Mista com tamanhos e rótulos certos; ENEM simulado de 10 questões com mediana do texto base de **184 palavras**, gabarito 2 de cada letra, sem resposta explícita; Professor Difícil com mediana de 184 palavras e Fácil com mediana de 44 palavras; checagem que detecta a resposta copiada e libera a que exige interpretação. Regressão: retentativas, testadores, bancas, barra de progresso e opções do Aluno passaram; `teste_codigos_escola.py` falha no login do admin **do mesmo jeito no código original de antes desta mudança** (depende de senha/ambiente, falha pré-existente, não causada por esta correção). **Falta testar ao vivo com a chave real:** gerar um ENEM 1º dia e uma prova de Professor no Difícil e conferir o tamanho dos textos e se a resposta exige interpretação — a IA simulada obedece ao prompt, a real precisa ser conferida antes da reunião de 15/12.

# Testadores Beta / Parceiros — 10/12/2026 (v4, SEM criar v5)

O Erick olhou o site, gostou, já colocou a mãe na Família — e perguntou onde colocar os professores da escola estadual da mãe dele, que ajudaram no beta e ganharam 2 meses grátis. Resposta: **não na Família**. A Família é só família (mãe, irmão...) e **não tem prazo**. Os professores vão para uma lista nova, separada: **Testadores Beta / Parceiros**, com período configurável.

**Como funciona:**
- **Família (como estava, sem mudar):** sem prazo. Quem está lá usa de graça para sempre, até o Erick remover.
- **Testadores Beta / Parceiros (novo, `testadores.json`):** cada pessoa tem **início** e **fim**. O início **não** é a data do cadastro — o padrão é **16/02/2027** (início do período letivo; a data exata ainda não é certa, por isso dá para mudar no painel). O fim é **início + meses** (padrão 2 meses: 16/02/2027 a 16/04/2027). O acesso só vale **dentro** desse intervalo: antes do início, negado; depois do fim, negado.
- **No painel (`/admin`), seção "🧪 Testadores Beta / Parceiros — 2 meses grátis":** e-mail, nome, início do período (padrão 16/02/2027), meses (1, 2 ou 3 — o "válido até" é calculado sozinho e dá para mudar a data na mão). A lista mostra "válido de __ até __" e o status **Ativo / Ainda não começou / Vencido**, com botões **Copiar mensagem**, **Editar datas** e **Remover**.
- **Quando o período termina, não há tela de bloqueio:** quem tenta usar o site é levado para `/planos` com a mensagem **"Seu período gratuito terminou em 16/04/2027 — faça a assinatura para continuar usando o Banco de Provas."** É um convite para assinar, igual ao que já existia para quem nunca assinou (`exige_assinatura`, redirect `/planos`). A tela de planos mostra esse aviso em cima dos planos. Quem ainda não começou o período vê "Seu período gratuito começa em 16/02/2027 — faça a assinatura para usar agora, ou aguarde o início do período."
- **Mensagens prontas (sem disparo automático):** o site **não envia e-mail nem SMS sozinho** — não há serviço de envio configurado. Em vez disso, o painel tem **"Copiar mensagem pronta"**: por escola (com o código, o site e como criar a conta) e por testador (com o nome, o período de validade e como criar a conta). O Erick copia e manda por WhatsApp ou e-mail. **Disparo automático por e-mail é um passo futuro** e depende de configurar um serviço de envio (ex.: Resend ou SendGrid) com remetente e chave próprios — não foi implementado agora justamente porque não existe esse serviço no site.
- **Regras no código:** `auth.py` ganhou `adicionar_testador(email, nome, meses=2, inicio="2027-02-16", valido_ate=None)`, `editar_testador`, `listar_testadores()`, `remover_testador()`, `eh_testador()` (só True dentro do intervalo) e `testador_expirado()`; `app.py` inclui o testador vigente no portão pós-beta (`_acesso_liberado`, via `tem_acesso_gratuito` e checagem direta) e usa o helper `_erro_assinatura()` em todos os portões (gerar prova, entregar prova, corrigir por foto, provas do professor, turmas), para a mensagem de expiração valer em todo lugar; `/api/acesso` devolve `testador_info` (início, fim, status) e `aviso_assinatura`. Rotas admin: `GET/POST/PUT/DELETE /api/admin/testadores` (só admin).
- **Nada mudou para o resto:** beta até 16/12/2026, Família sem prazo, códigos de escola, Pix, login e correção por foto continuam iguais.

**Testes** (`teste_testadores_v4.py`, 13 verificações, IA simulada, sem chave real, com `BETA_HOJE` simulando as datas): padrão 16/02/2027 + 2 meses = 16/04/2027; início configurável (01/03/2027 + 3 meses = 01/06/2027); fim antes do início recusado; edição de datas e recálculo por meses; acesso liberado dentro do período (20/02/2027); antes do início negado com convite para assinar; depois do fim (17/04/2027) expirado com `exige_assinatura`, redirect `/planos` e a mensagem exata de período terminado; rotas admin GET/POST/PUT/DELETE; `/api/acesso` do expirado com aviso e status Vencido; usuário comum sem aviso de testador; família sem prazo intacta. `node --check` no JavaScript de `admin.html` e `planos.html`: OK. **Falta testar ao vivo, depois de publicar no Render:** no `/admin`, cadastrar um testador com início 16/02/2027 e 2 meses, conferir "válido de 16/02/2027 até 16/04/2027", copiar a mensagem pronta, editar as datas, e testar o acesso com `BETA_HOJE` não é possível no Render — então conferir o acesso real só quando o período começar, ou pedir para um testador entrar e confirmar que vê o site normalmente.


# Bancas de concurso ampliadas — 10/12/2026 (v4, SEM criar v5)

O Erick apontou que a parte de concurso ficou pouco trabalhada e pediu o máximo possível de bancas, com uma base ampla.

**Quantas bancas tem agora: 19.** As 9 que já existiam (CESPE/Cebraspe, FGV, FCC, VUNESP, AOCP, Cesgranrio, IBFC, Quadrix, IDECAN) mais 10 novas: **Consulplan, IADES, Fundatec, FUMARC, FUNDEP, IBAM, FEPESE, Legalle, Objetiva e FAUEL**. Os 9 perfis antigos foram enriquecidos: cada perfil agora diz o **formato** (certo/errado no Cebraspe, texto longo na FGV, letra da lei na FCC, gráfico/tabela na Cesgranrio), o **tipo de distrator**, o **nível** e se a banca **cobra redação**.

**Redação por banca:** 9 bancas cobram redação com frequência (CESPE, FGV, FCC, VUNESP, AOCP, Cesgranrio, Consulplan, IADES e Fundatec). As outras 10 só cobram quando o edital do concurso pede — nesse caso o usuário marca a caixa "essa banca cobra redação" na tela do Concurso. Antes, a redação era decidida pelo texto do rótulo da tela; agora é decidida no servidor (`_cobra_redacao` em `app.py`).

**Banca em aberto:** a tela do Concurso tem a opção "Outra banca (digite o nome)". Banca fora da lista usa o perfil padrão de concurso — o site não inventa que conhece aquela banca. Apelidos funcionam: "Cebraspe" cai no perfil do CESPE, "Instituto AOCP" no da AOCP. Nova rota `GET /bancas` lista as 19 bancas com perfil e se cobram redação.

**Por que o site NÃO mistura questões reais de 2015/2020/2024 numa prova só:** as bancas são entidades privadas, sem API nem banco aberto, e o conjunto das questões é o produto delas. Copiar questões oficiais — de um ano só ou misturando vários anos — seria reproduzir o banco da banca, e isso não pode. O que o site faz é diferente: ele estuda o **padrão** da banca (formato, distrator, nível, redação) nas provas anteriores e gera questões **novas e inéditas** seguindo esse padrão, sem reproduzir nenhuma prova inteira nem nenhuma questão oficial. Por isso não existe importação de questões reais de concurso nem arquivo `banco_concurso.json` — só o banco real do ENEM, que é público do INEP. Se uma questão gerada ficar idêntica a uma real, descarte e gere outra.

**Testes** (`teste_bancas_v4.py`, 7 verificações, IA simulada, sem chave real): 19 bancas com as 10 novas; perfis distintos e completos; perfil certo por banca e padrão para desconhecida; redação nas 9 bancas certas; geração de 10 questões para CESPE, Consulplan e Fundatec, cada uma com o perfil da banca no prompt; HTTP `/bancas` com 19 e `/gerar_concurso_interativo` com Consulplan devolvendo 10 questões sem gabarito antes da entrega; e a checagem de que não há banco real de concurso no código. Testes antigos sem regressão: retentativas, barra de progresso, opções do Aluno e códigos de escola (52/52). **Falta testar ao vivo com a chave real:** gerar 10 questões no Concurso para uma banca nova (ex.: Consulplan) e conferir o estilo, e testar "Outra banca" digitando um nome fora da lista.

# Opções do Aluno: quantidade à escolha e Só Redação — 10/12/2026 (v4, SEM criar v5)

O Erick perguntou: o aluno já pode escolher quantas questões fazer e qual matéria, e pode escolher só redação? Resposta: **sim, nos três casos.**

**O que já estava assim (confirmado no código, não precisou mudar):**
- **Simulado por matéria:** o aluno escolhe a matéria, a turma, o tema e a quantidade — campo numérico, até 60 questões.
- **Simulado com questões reais do ENEM:** escolhe a área, o ano (2009–2023) e a quantidade — até 45 questões, sorteadas do banco real de 2.538 questões, com gabarito oficial do INEP.
- **ENEM Completo: 90 questões por dia, nunca 95.** 1º dia: 90 questões (45 Linguagens + 45 Humanas) + Redação. 2º dia: 90 questões (45 Matemática + 45 Natureza). 2 dias: 180 questões + Redação. Nenhum texto do site dizia "95" — conferido em `app.py` e `aluno.html`.

**O que foi adicionado agora:**
1. **Botões rápidos de quantidade 5 / 10 / 15 / 20 / 30** ao lado do campo numérico, no Simulado por matéria e no Simulado com questões reais do ENEM. O aluno pode digitar outro número, mas os botões cobrem os casos mais comuns (10 de Humanas, 10/15/20 de Exatas). O botão escolhido fica marcado.
2. **Opção "📝 Só Redação"** no menu do Aluno. O backend já tinha o modo `redacao` (0 questões + proposta), mas ele estava bloqueado nas rotas e não aparecia na tela — agora as rotas `/gerar_enem_interativo` e `/gerar_enem_interativo_stream` aceitam `modo=redacao`. O aluno escolhe o tema da redação (ou deixa em branco para sortear um tema atual da lista), o site gera só a proposta, o aluno escreve à mão, fotografa a folha e envia para correção por foto, com nota ENEM de 0 a 1000 (reaproveita a geração de proposta do 1º dia e a correção por foto que já existiam). Quando são 0 questões, a tela não mostra "marque uma alternativa" nem o botão Entregar prova — só a proposta e a correção por foto.

**Testes** (`teste_aluno_opcoes.py`, 7 verificações, IA simulada, sem chave real): simulado por matéria com 10 e com 20 questões; ENEM real com 15 questões (Humanas 2023 tem 54 no banco); ENEM 1º dia com 90 questões + redação; ENEM 2 dias = 180 + redação; só redação com tema escolhido e com tema sorteado; tela com botões 5/10/15/20/30 e opção Só Redação, sem nenhum "95". Teste HTTP (TestClient, IA simulada): rota `/gerar_enem_interativo?modo=redacao` devolve 0 questões e a proposta com o tema escolhido; página `/aluno` carrega com Só Redação e botões rápidos. Testes antigos sem regressão: retentativas (6 casos). **Falta testar ao vivo com a chave real:** no Aluno, gerar 10 questões por matéria, 15 reais do ENEM e uma Só Redação com tema escolhido, e conferir a correção por foto.

# Barra de progresso na geração da prova — 10/12/2026 (v4, SEM criar v5)

O Erick pediu: ao gerar uma prova, a tela não pode ficar parada por minutos. Agora o Professor, o Aluno e o Concurso mostram uma **barrinha de carregamento** com quantas questões já foram geradas (ex.: **7/15 questões — 47%**) e a **previsão de tempo restante** ("Faltam cerca de 40 segundos. Não feche a página."), mais o tempo decorrido ("Gerando há 12 segundos."). O ENEM já tinha progresso por área desde a v3; agora a barra dele também mostra a % e a previsão, no mesmo formato.

**Como a previsão é calculada:** no começo, estima ~5 segundos por questão (ex.: 15 questões ≈ 1 minuto e pouco). Assim que o primeiro lote chega, passa a usar o ritmo medido de verdade (tempo decorrido ÷ questões geradas × questões que faltam). A barra anda por lote (de 10 em 10), porque a IA gera em lotes de 10 — numa prova de 15, ela vai de 0 para 10 e depois para 15.

**Se tentar de novo sozinha:** quando a geração vem com pouca variedade e o site tenta de novo sozinho (até 3 vezes, correção de 09/12/2026), a barra mostra **"tentativa 2 de 3 — tentando de novo sozinha, sem você clicar em nada"** e continua sem zerar e sem mostrar erro. A barra nunca volta para trás: guarda o maior número de questões já geradas.

**O que mudou no código:** o `on_progress` que já existia no backend (a cada lote) agora chega até a tela por SSE — o mesmo padrão do `/gerar_enem_stream` da v3. Rotas novas: `/gerar_prova_stream` (Professor, texto), `/gerar_prova_interativa_stream` (Aluno, para responder no site) e `/gerar_concurso_interativo_stream` (Concurso por banca). Se o navegador ou a rede não aceitar o stream, a tela gera no modo normal de antes, sem barra — a prova sai do mesmo jeito. As rotas antigas (`/gerar_prova`, `/gerar_prova_interativa`, `/gerar_concurso_interativo`, `/gerar_enem_interativo_stream`) continuam funcionando como reserva. A tela do Professor não menciona mais "ChatGPT": só "Gerando sua prova... Não feche a página." — nada de OpenAI, créditos ou custo da IA na tela do cliente.

**Testes** (`teste_barra_progresso_v4.py`, 7 verificações, IA simulada, sem chave real): progresso até 10/10 e até 15/15; "tentativa 2 de 3" aparece e a prova sai sem clicar de novo; stream SSE emite progresso 0/10, 10/10 e "concluído" em ordem; `_gerar_prova_completa` repassa o progresso; as 3 rotas novas existem; telas sem menção a OpenAI/ChatGPT/custo da IA. Teste HTTP (TestClient, IA simulada): Professor 10/10 com 10 questões, Aluno 15/15 com 15 questões e **sem gabarito antes da entrega**, Concurso 10/10 com redação. Testes antigos sem regressão: retentativas (6 casos) e códigos de escola (52/52). **Falta testar ao vivo com a chave real:** gerar 10 e 15 questões no Professor e no Aluno e conferir se a barra anda, mostra X/total e a previsão, e termina com a prova completa.

# Banco real do ENEM completo — 10/12/2026 (v4, SEM criar v5)

O banco de questões reais do ENEM deixou de ter só 5 questões de exemplo: agora tem **2.538 questões únicas, de 2009 a 2023**, importadas da API pública enem.dev (grátis, sem cadastro, sem chave, sem IA nova) com `python3 importar_enem.py`. Por ano: 2009: 174, 2010: 174, 2011: 177, 2012: 168, 2013: 168, 2014: 170, 2015: 173, 2016: 170, 2017: 173, 2018: 160, 2019: 173, 2020: 162, 2021: 167, 2022: 163, 2023: 166. Nenhum ano falhou. Testado localmente: simulado de 10 questões de 2018, filtros por área (Humanas, Natureza, Matemática e Linguagens, todos funcionando), 45 questões de 2023, e entrega da prova respondida (5/10 certas → nota 500, com Raio-X por área e gabarito oficial só depois de entregar). **2024–2026 não estão no banco** — a API só vai até 2023; ficam para depois (Hugging Face `maritaca-ai/enem` para 2024, PDFs do INEP para 2025–2026). Para o banco aparecer no site ao vivo, o Erick precisa publicar este zip no Render.

# Código por escola/cursinho — 10/12/2026 (v4, SEM criar v5)

O Erick agora vende **pacote fechado para escola/cursinho**: ele cria
um código por escola no painel (`/admin`), com pacote (Pequeno/Médio/
Grande), prazo (3, 6 ou 12 meses) e limites que já vêm do pacote
(ver `pacotes-escola-cursinho.md`). Ele cola a lista de e-mails
liberados (um por linha, com o tipo: professor ou aluno) e cada
professor/aluno cria a **própria conta com a própria senha** no
`/cadastro`, digitando o código — a conta só é criada se o e-mail
estiver na lista daquele código e houver vaga no limite. O Erick
**nunca** cria senha para ninguém e **nunca** vê senha no painel.
Depois da beta (a partir de 17/12/2026), quem entrou pelo código usa
o site sem pagar, enquanto o pacote estiver dentro do prazo e o
e-mail continuar na lista: pacote vencido, código desativado ou
e-mail removido da lista bloqueiam o acesso na hora. O painel mostra,
por escola: código, validade, quantos professores/alunos já entraram
(e quantos faltam), quem entrou, a lista liberada e as redações do
mês (com a cota do pacote valendo na correção por foto). O passo a
passo completo está em **`LEIA-ME-ESCOLAS.md`**. Testes
(`teste_codigos_escola.py`, 52 verificações, IA simulada, sem chave
real): criar código SERMAIS-2027, cadastrar 2 e-mails, entrar com o
código, recusar e-mail fora da lista, recusar tipo errado, limite do
pacote, desativar/expirar/remover e confirmar o bloqueio, resumo do
admin sem senha, e vincular código numa conta que já existia.
**Bloqueio pós-beta / família: NÃO mexido.** O portão
(`DATA_FIM_BETA = 2026-12-16`, `_verificar_acesso_pago`, `/api/acesso`)
continua exatamente como estava, e o envio dele continua segurado
para depois de 16/12, como o Erick pediu. Esta entrega só acrescenta
o código de escola ao mesmo portão.

# Correção de 09/12/2026 — retentativas automáticas (v4, SEM criar v5)

**O problema que o Erick apontou:** quando a IA gerava uma prova com
subtipos repetidos (ex.: 5 subtipos em 10 questões de Brasil Colônia),
o site recusava a prova inteira e o usuário tinha de clicar em
"gerar" de novo. Ninguém quer comprar um produto que falha assim.

**O que causava a recusa:** a validação só trocava as questões que
passavam do máximo de repetições. Quando a IA vinha com 5 subtipos,
cada um 2 vezes, nenhuma questão passava do máximo — então nada era
trocado e a prova era jogada fora inteira, sem tentar completar a
variedade. Além disso, a reposição aceitava trocar um repetido por
outro subtipo já usado, o que não aumentava a variedade e fazia a
tentativa girar em falso.

**O que mudou (só `app.py` e um aviso em `professor.html`):**
1. **Tentativa automática interna (até 3 vezes):** o servidor tenta
   sozinho, sem o usuário clicar de novo. A tela mostra "Gerando...
   tentativa 2 de 3" enquanto isso. Erro seco só depois das 3
   tentativas falharem — e a mensagem diz que foram 3 tentativas.
2. **Regeneração parcial:** se faltarem subtipos, o site gera de novo
   só as questões que faltam (uma por uma, pedindo um subtipo que
   ainda não apareceu), em vez de jogar a prova inteira fora. E, com
   poucos subtipos, a troca só é aceita se trouxer um subtipo NOVO.
3. **Relaxamento progressivo e seguro:** tentativa 1, regra rígida de
   sempre; tentativa 2, o mínimo de subtipos cai (10 questões: de 10
   para 6 subtipos diferentes, e 1 repetição a mais); tentativa 3,
   aceita o melhor resultado gerado, desde que passe no piso de
   segurança (10 questões: pelo menos 3 subtipos diferentes, no
   máximo 4 do mesmo; 45 questões: pelo menos 11 subtipos, no máximo
   8 do mesmo). A conferência do professor avisa quando a variedade
   foi ajustada automaticamente ("Tentativas automaticas: 3 de 3").
   **Nunca** entrega prova fora do tema, com menos questões que o
   pedido, nem com o gabarito todo na mesma letra.
4. **Regras mantidas:** gabarito A–E equilibrado, no máximo 2
   respostas seguidas com a mesma letra (conferido de novo depois do
   relaxamento — se não der para equilibrar, a prova não é
   entregue), questões restritas à matéria/tema, quantidade
   incompleta completada sozinha (até 2 tentativas de completar só
   o que falta) e nunca entregue parcial em silêncio.
5. **ENEM:** cada área também passa pelas 3 tentativas automáticas.
   O mínimo total do ENEM afrouxou de 30 para 24 subtipos em 90
   questões (48 em 180), porque cada área já foi tentada 3 vezes.
6. **Custo:** cada tentativa extra gasta chamadas à IA. No pior caso
   (IA que só repete 2 subtipos), uma prova de 10 questões pode
   gastar ~27 chamadas até desistir. No caso normal, a reposição
   parcial resolve na 1ª tentativa (6 chamadas no teste).

**Testes (IA simulada, sem chave real) — `teste_retentativas_v4.py`:**
`python3 teste_retentativas_v4.py` — 6 testes, todos passaram:
- Caso do Erick: 5 subtipos em 10 questões → prova entregue com 10
  subtipos, gabarito 2 de cada letra, na tentativa 1 (6 chamadas).
- IA teimosa (só 2 subtipos): erro só depois de 3 tentativas
  automáticas, sem entregar prova repetitiva.
- Relaxamento: IA com 7 subtipos em 10 → tentativa 1 falha, tentativa
  2 (mínimo 6) entrega a prova, gabarito equilibrado.
- Quantidade incompleta: IA gera 6 de 10 → completa só as 4 que
  faltam e entrega 10.
- Gabarito todo em B → equilibrado para 2 de cada letra, sem tripla.
- Regras: 10 questões t1=(10,1), t2=(6,2), piso=(3,3); 45 questões
  piso=(11,8).
- Também testado por HTTP (`/gerar_prova`, com a 1ª geração repetida):
  200, prova entregue com 10 subtipos, sem erro.
- `python3 -m py_compile` em todos os `.py`: OK.
- **Não testado ao vivo com a OpenAI** — o Erick precisa gerar uma
  prova de 10 questões depois do deploy e conferir que, se a 1ª
  tentativa vier repetida, a prova sai mesmo assim.

**Bloqueio pós-beta / família:** NÃO mexido nesta entrega. O portão
(`DATA_FIM_BETA = 2026-12-16`, `_verificar_acesso_pago`, `/api/acesso`)
continua exatamente como estava, e o envio dele continua segurado
para depois de 16/12, como o Erick pediu. Esta entrega é só a
correção das retentativas.

## Bloqueio pós-beta — 08/12/2026 (noite), sem criar v5

Regra do Erick: **enquanto estiver no teste beta (até 16/12/2026), tudo bem acessar as provas sem login e senha. Depois do dia 16, só acessa quem tiver cadastro e pagar.**

1. **Data de corte:** constante `DATA_FIM_BETA = 2026-12-16` no topo do `app.py` (beta vale até 16/12 inclusive). A partir de **17/12/2026**, gerar prova, responder no site e corrigir por foto exigem **login + assinatura ativa** (plano pago via Pix, em `assinaturas.json`). Para mudar o prazo depois, muda-se só essa constante. **Quem não precisa pagar:** os admins Erick e Bita, e a família cadastrada pelo Erick no painel (`/admin`, lista em `familia.json`) — trabalho paralelo integrado ao mesmo portão (`_acesso_liberado`).
2. **O que continua livre depois do dia 16:** a página inicial (`/`), `/login`, `/cadastro` e `/planos`.
3. **O que passa a exigir login + pagamento:** gerar qualquer prova (`/gerar_prova`, `/gerar_aluno`, `/gerar_concurso`, `/gerar_enem`, `/gerar_enem_stream`, `/gerar_enem_real`, `/gerar_prova_interativa`, `/gerar_concurso_interativo`, `/gerar_enem_interativo`, `/gerar_enem_interativo_stream`, `/download_prova`), responder no site (`/entregar_prova`), correção de redação por foto (`/corrigir_redacao`) e correção de prova por foto do professor (`/corrigir_prova_foto`, e as APIs `/api/provas-professor`, `/api/turmas`, `/api/turma/{nome}`).
4. **Como o bloqueio responde:** sem login, a API devolve erro com `exige_login: true` e `redirect: "/login"`; logado sem assinatura ativa, devolve `exige_assinatura: true` e `redirect: "/planos"`. As telas de Professor, Aluno, Concurso e Corrigir-provas consultam o endpoint novo `GET /api/acesso` ao abrir e redirecionam sozinhas; as chamadas de geração mandam o token do login e, se voltar `redirect`, a tela vai para lá. **Admins (Erick e Bita) e família cadastrada não precisam pagar** — passam pelo portão sem assinatura.
5. **A inicial mostra o prazo:** o selo continua "Beta grátis até 16/12/2026" durante a beta; depois dessa data, o selo muda sozinho para "Beta encerrada em 16/12/2026 — é preciso ter cadastro e assinar um plano". A página de login também muda o texto: na beta o login é opcional; depois, só entra quem tem cadastro e assinatura ativa.
6. **Como testar mudando a data (sem esperar o dia 16):** defina a variável de ambiente `BETA_HOJE=AAAA-MM-DD` antes de subir o site (só para teste — sem ela, vale a data de verdade). Ex.: `BETA_HOJE=2026-12-10` → beta, gera sem login; `BETA_HOJE=2026-12-16` → último dia da beta, ainda gera sem login; `BETA_HOJE=2026-12-17` → bloqueado: sem login vai para `/login`, logado sem assinatura vai para `/planos`, logado com assinatura ativa e admin entram. Testes automatizados (26 verificações, em cópia temporária, sem chave real): gerar nas 3 plataformas + ENEM + simulado real, entregar prova, corrigir redação e corrigir prova por foto, `/api/acesso` nos 3 estados, páginas livres (`/`, `/login`, `/cadastro`, `/planos`) e selo/texto dinâmicos.

## Correção de 08/12/2026 (noite) — sem criar v5

0. **Família com acesso gratuito:** tirando o login do Erick (admin, já gratuito), o Erick libera a família dele para usar sem pagar, mesmo depois que a beta acabar em 16/12/2026. No painel de admin (`/admin`) entrou a lista **"👨‍👩‍👧 Família — acesso gratuito"**: o Erick digita o e-mail do familiar (tem de ser o mesmo e-mail da conta que a pessoa já criou no site) e ela passa a gerar prova, responder no site e corrigir por foto sem assinar plano. A lista fica em `familia.json` e o Erick pode remover quem quiser — aí a pessoa volta a precisar de assinatura. O portão pós-beta agora libera, nesta ordem: admin, família ou assinatura ativa. Endpoints novos: `GET/POST /api/admin/familia` e `DELETE /api/admin/familia/{email}` (só admin); `/api/acesso` e `/api/assinatura` passam a informar `familia` e `acesso_gratuito`.
1. **ENEM 1º Dia voltava a falhar, agora em Ciências Humanas:** o site recusou uma área com 19 subtipos em 45 questões porque o mínimo era 20. O mínimo para áreas de 45 questões baixou para **15 subtipos diferentes** (no máximo 6 do mesmo subtipo), e para 90 questões no total baixou para **30 subtipos**. Provas pequenas (até 12 questões) continuam com a regra rígida: 1 subtipo por questão.
2. **Tela do aluno não fala mais de créditos:** removido de todas as telas o texto sobre gastar créditos da OpenAI, custo da IA e lotes. O aviso do ENEM completo agora só diz que leva vários minutos e para não fechar a página. O painel de admin mantém apenas a instrução de onde configurar a chave (não é tela do cliente).

# Banco de Provas Brasil — v4 (08/12/2026): prova interativa no site

> **ATUALIZAÇÃO da v4 (08/12/2026, SEM criar v5) — inspirada no estuda.com**
> O que entrou agora, nesta mesma v4:
>
> 1. **Raio-X de desempenho** — depois de entregar a prova, o aluno/concurseiro vê, além de acertos/erros/nota, o desempenho **por área** (ex.: Linguagens 70%, Humanas 50%), **por tema/subtipo** (ex.: Figuras de Linguagem 40%) e **por dificuldade**, com os **pontos fracos em destaque** (abaixo de 60%). O histórico das últimas 20 provas fica guardado **no navegador** (localStorage), para comparar a evolução — sem precisar de login. Com login, o resultado também vai para o histórico da conta (`/historico`).
> 2. **Banco de questões reais do ENEM** — novo script `importar_enem.py` que baixa questões reais do ENEM (2009–2023) da **API pública enem.dev** (JSON, gabarito oficial do INEP, imagens por URL) e salva em `banco_enem.json`. No modo Aluno há a opção **"📚 Simulado com questões reais do ENEM"** (área, ano, até 45 questões): a prova é montada **sorteando do banco, sem gerar com IA**, e se responde no site como as outras, com gabarito oficial. **Banco completo desde 10/12/2026: 2.538 questões únicas (2009–2023)** — 798 de Ciências Humanas, 571 de Ciências da Natureza, 616 de Linguagens e Códigos e 553 de Matemática; 877 com imagem; gabarito equilibrado (A: 484, B: 518, C: 515, D: 542, E: 479). Importado com `python3 importar_enem.py` (API grátis, sem cadastro e sem chave, 1 requisição/segundo, levou ~2 minutos, nenhum ano falhou). Limpeza feita na importação: 49 questões duplicadas idênticas devolvidas pela API foram removidas; áreas "ciencias-humanas"/"ciencias-natureza" foram normalizadas para "Ciências Humanas"/"Ciências da Natureza" (sem isso o filtro por área falhava); 5 imagens quebradas (`broken-image.svg`) foram descartadas. 126 questões têm o enunciado vazio mas a pergunta completa — foram mantidas, porque a pergunta carrega o texto da questão e elas aparecem normalmente no site. **2024–2026 NÃO estão no banco:** a API enem.dev só vai até 2023. Para 2024, a fonte é o Hugging Face `maritaca-ai/enem`; para 2025–2026, os PDFs oficiais do INEP — ficam para depois, não prometer 2024–2026 agora.
> 3. **Correção de redação por foto (ENEM 0–1000)** — na proposta de redação do Aluno agora há uma caixa **"📸 Corrigir minha redação por foto"**: o aluno tira foto da folha escrita à mão e envia. Pipeline em 2 passos, com **IA com visão (GPT-5, ~US$ 0,019 por redação)**: primeiro a foto é **transcrita literalmente e a transcrição é mostrada** antes de corrigir; depois vem a **correção por competência em JSON** (C1 a C5, cada uma de 0 a 200, nota total de 0 a 1000, erros principais e elogios). Limite: **4 redações/mês no plano Aluno, 10 no Professor, 4 no Concurseiro**; sem login vale um teto diário global de 20 correções (`REDACAO_LIMITE_DIA` no `.env`) para o custo não estourar. Se não houver chave de visão configurada, o site devolve erro claro e **não inventa nota nenhuma**. As fotos **não são guardadas** no servidor (só a transcrição volta na resposta). Arquivos: `POST /corrigir_redacao` (multipart, campo `arquivo`, `plano`, `tema`).
>
> **O que ficou para depois:** TRI completo (classificação oficial de dificuldade — hoje o banco real marca dificuldade como "não classificada", porque a API enem.dev não traz o parâmetro TRI do INEP; a classificação oficial está nos microdados do INEP e entra numa próxima fase), videoaula e cronograma (fora do escopo, não implementados), e a importação completa do banco ENEM 2024–2026 (só via Hugging Face/INEP, fora da API enem.dev).
>
> **Como testar cada novidade (sem chave real, com IA simulada):** rode `python3 -m py_compile` em todos os `.py` e o teste `test_v4_estuda.py` (8 testes: sorteio do banco real, entrega com Raio-X, erro sem banco, redação sem chave, redação simulada com nota 800, arquivo não-imagem, regra de cobertura do ENEM preservada, rotas 200 / `/basecurricular` 404). Com chave real: (1) no Aluno, escolha "Simulado com questões reais do ENEM", gere 10 questões e entregue — veja o Raio-X e o histórico embaixo; (2) rode `python3 importar_enem.py --anos 2023 --max-por-ano 5` e repita; (3) gere um ENEM 1º Dia, escreva a redação à mão, fotografe e envie na caixa de correção — confira a transcrição antes da nota.
>
> **Não desfeito:** a correção da regra de cobertura do ENEM (45 questões: pelo menos 20 subtipos, no máximo 6 do mesmo, com até 3 tentativas) continua valendo — o erro "23 subtipos em 45 questões" não volta. Todo o resto da v4 continua: ENEM completo, aluno/concurso respondendo no site, gabarito equilibrado, Base Curricular removida (só 3 plataformas), concurso por banca, professor com dificuldade modulada, nenhuma chave no código.
>
> **Observação:** nesta mesma pasta também entrou, por trabalho paralelo, o login/cadastro da versão profissional (`auth.py`, `/login`, `/cadastro`, `/historico`, painel de admin). Ele não faz parte desta atualização do estuda.com, mas já está incluído no zip porque o `app.py` o importa — não remova esses arquivos.
>
> **ATUALIZAÇÃO da v4 (08/12/2026, SEM criar v5) — correção de prova por foto para o professor**
>
> O Erick perguntou como vai funcionar mandar foto quando fizer login — se o professor vai poder mandar foto das provas, dividir por turmas, dar a nota e mostrar onde cada questão ficou errada. Até aqui a v4 só tinha correção de **redação** por foto (para o aluno). Agora o **professor logado** também corrige **prova objetiva por foto**, na página **`/corrigir-provas`** (link novo na página do Professor e no cartão "Sou Professor" da inicial):
>
> 1. **Como o professor usa, passo a passo:** (1) faz login; (2) abre "📸 Corrigir provas por foto"; (3) digita o nome da turma (ex.: 7º ano A — ele cria o nome, e as turmas já corrigidas aparecem para escolher); (4) escolhe qual prova aquela foto corresponde — toda prova gerada no site já aparece na lista com o gabarito guardado (o gabarito passa a ser salvo em `provas_professor.json` toda vez que uma prova é gerada em `/gerar_prova`, `/gerar_aluno` ou `/gerar_concurso`); se a prova foi feita fora do site, ele digita o gabarito (ex.: `A B C D E`) e salva; (5) digita o nome do aluno e o bimestre (1º a 4º); (6) tira a foto do cartão-resposta ou da folha de respostas e envia.
> 2. **O que a IA faz:** a IA com visão (o mesmo modelo da redação, GPT-5, mesma chave — sem custo novo de chave, só o custo por foto) lê as letras marcadas (A–E) na foto, compara com o gabarito guardado e devolve **nota de 0 a 1000** (padrão ENEM), **acertos e erros** e, **questão por questão**, a resposta marcada e a certa, mostrando onde o aluno errou. A foto **não fica guardada** no servidor — só o resultado da leitura.
> 3. **Resultado por turma:** embaixo, na mesma página, ficam as **turmas** do professor, com a **média da turma** e a **média por bimestre** (para comparar do 1º ao 4º bimestre). Clicando numa turma, aparecem os alunos com a média de cada um; clicando num aluno, aparecem as correções dele com o detalhe questão por questão. Tudo fica salvo em `correcoes_prova.json` (JSON local, como o `historico.json`), por turma/prova/bimestre, para consultar depois.
> 4. **Foto ilegível — sem nota inventada:** se a foto estiver escura, tremida, desfocada ou cortada, ou se alguma resposta não puder ser lida com certeza, a questão vai para **"não lidas"**: **não há nota, o resultado NÃO é salvo na turma** e a tela mostra claramente **quais questões não foram lidas** e pede para **enviar a foto de novo**. A IA nunca inventa letra nem nota para questão não lida. Sem chave configurada, devolve erro claro (não inventa nota).
>
> Novos endpoints (`app.py`): `POST /corrigir_prova_foto` (multipart: `arquivo`, `turma`, `prova_id` ou `gabarito`, `aluno`, `bimestre`, `token` — exige login); `GET /api/provas-professor` (provas guardadas, sem expor as letras do gabarito); `POST /api/provas-professor` (salva prova com gabarito digitado); `GET /api/turmas` (turmas com média geral e por bimestre); `GET /api/turma/{nome}` (alunos e correções com detalhe por questão). Arquivos novos: `corrigir_provas.html`, `provas_professor.json`, `correcoes_prova.json` (vazios no zip).
>
> **Como testar (sem chave real, com IA simulada):** defina `CORRECAO_PROVA_SIMULADA=ok` e rode o teste `teste_correcao_prova_foto.py` (8 testes: criar prova com gabarito digitado `A B C D E`; corrigir foto simulada — 3 certas, 2 erradas, nota 600; lista de turmas com média 600; detalhe da turma com o aluno e o erro questão por questão; foto ilegível sem nota e sem salvar; correção sem login recusada; gabarito inválido recusado; página `/corrigir-provas` 200). Com `CORRECAO_PROVA_SIMULADA=ilegivel`, a mesma foto simulada volta como ilegível. Com chave real: gere uma prova no Professor, imprima, aplique, fotografe um cartão-resposta e corrija na página — confira a nota, o detalhe por questão e a turma salva.
>
> **Não desfeito:** tudo o resto da v4 continua — ENEM completo, aluno/concurso respondendo no site, gabarito equilibrado, Base Curricular removida (só 3 plataformas), concurso por banca, professor com dificuldade modulada, Raio-X, banco ENEM, correção de redação por foto por IA (não humana), login/cadastro com admins Erick e Bita, e nenhuma chave de API ou senha no código.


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
motivadores + instruções) — **e agora a correção por foto já funciona
nesta v4** (ver o quadro de atualização no topo): na página do Aluno,
abaixo da proposta, há a caixa "📸 Corrigir minha redação por foto",
com transcrição mostrada antes da correção e nota ENEM de 0 a 1000.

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

1. **Banco de questões reais do ENEM:** em vez de gerar todas as
   questões com IA, usar questões reais do ENEM (2009–2023, já
   importadas em `banco_enem.json`). **De concurso, NÃO importar
   questões reais:** as bancas são privadas, sem banco aberto, e
   copiar questões oficiais — de um ano só ou misturando 2015,
   2020, 2024 — seria reproduzir o banco da banca. O Concurso
   continua gerando questões NOVAS e INÉDITAS no estilo da banca,
   com as provas anteriores só como referência de estilo (ver a
   seção "Bancas de concurso ampliadas" no topo deste arquivo).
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
- Desde 11/12/2026: cada lote usa até 12.000 tokens de saída no ENEM/Difícil e 8.000 nos demais (gpt-4o-mini) — antes eram 4.000 para todos, o que cortava os textos longos. Uma prova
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

## CORREÇÃO da v4 — erro do ENEM 1º Dia (08/12/2026, continua sendo v4, NÃO foi criada v5)

O Erick tentou gerar o ENEM 1º Dia e deu erro: a área de Linguagens
tinha **23 subtipos diferentes em 45 questões, com até 6 questões do
mesmo subtipo** — e o site recusou a prova.

**O que estava errado na regra:** a regra da v2 exigia 1 subtipo
diferente por questão e no máximo 2 repetições do mesmo subtipo.
Isso funciona para uma prova de 10 ou 12 questões, mas é impossível
numa área de 45 do ENEM: Linguagens tem poucos subtipos de verdade,
e interpretação de texto vai se repetir — é o coração do ENEM.
23 subtipos em 45 questões, com até 6 do mesmo, já é uma boa
variedade. Pior: o prompt dizia à IA para **não repetir nenhum
subtipo já usado**, mas a lista da área só tem 25 subtipos — depois
de 25 questões, a IA não tinha mais o que usar.

**O que mudou (só em `app.py`):**
- **Regra por tamanho da prova** (função nova `_regras_cobertura`):
  até 12 questões continua igual (1 subtipo por questão, sem
  repetir); 13 a 30 questões, no máximo 2 repetições; **45 questões,
  no mínimo 20 subtipos diferentes e no máximo 6 do mesmo subtipo**;
  60 questões, no mínimo 25 e no máximo 6; acima de 60, no mínimo
  35 e no máximo 6. **Numa prova de 90 questões (ENEM 1º ou 2º dia),
  o total tem de ter pelo menos 35 subtipos diferentes.**
- **O prompt agora sabe o tamanho da prova:** em provas de 45+ ele
  permite repetir até 6 vezes e diz que interpretação de texto vai
  se repetir — e é normal. E o prompt agora recebe a lista de
  subtipos da área do ENEM (antes ele ignorava essa lista).
- **Tentativas extras antes de desistir:** se a cobertura ficar
  abaixo do mínimo, o código gera de novo só as questões que
  repetiram demais, com seed diferente e pedindo os subtipos que
  faltam — **até 2 tentativas extras**. Só depois disso, se ainda
  não atingir o mínimo, devolve erro — e a mensagem agora diz
  quantos subtipos vieram **e qual é o mínimo** para aquela prova.
- Nada mais mudou: ENEM completo, aluno/concurso respondendo no
  site, gabarito equilibrado, Base Curricular removida (só 3
  plataformas), concurso por banca, professor com dificuldade
  modulada.

**Atenção ao custo:** as tentativas extras geram questões novas uma
por uma. Se a IA insistir em repetir muito, uma área de 45 pode
gastar mais chamadas do que antes. Se isso acontecer com frequência,
o próximo passo é baixar o banco de questões reais do ENEM (já
pesquisado) em vez de gerar tudo com IA.

## Testes da correção do ENEM (08/12/2026, IA simulada, sem chave real)

- `python3 -m py_compile` em todos os `.py`: OK.
- **Caso do Erick PASSA:** área de Linguagens com 23 subtipos em 45
  questões, até 6 do mesmo subtipo, gabarito 9 de cada letra.
- **Área com só 5 subtipos em 45, com IA que ignora as reposições,
  ainda FALHA** — e a mensagem diz o mínimo (20 subtipos).
- **As tentativas extras salvam a prova** quando a IA obedece aos
  pedidos de reposição: uma área que começou com 5 subtipos chegou
  a 20 subtipos depois das tentativas.
- **Regra antiga preservada:** 12 questões com 3 subtipos falham;
  12 questões com 12 subtipos passam.
- Rotas: `/`, `/professor`, `/aluno`, `/concurso` e `/logo.png`
  retornam 200; `/basecurricular` e página inexistente retornam
  404 em HTML.
- **Não testado ao vivo com a OpenAI** — não havia chave válida.
  A geração real do ENEM 1º Dia precisa ser testada pelo Erick
  depois do deploy, com a chave dele.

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
- Rotas `/` e `/logo.png` retornam 200; `/basecurricular` retorna 404 em HTML.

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

## LOGIN E CADASTRO (atualização da v4, 08/12/2026 — continua sendo v4, NÃO foi criada v5)

O login chegou mais cedo do que o planejado (era para janeiro): a
partir de agora o site já tem cadastro, login e painel de admin.

### Como funciona para o usuário comum

- **Cadastro** (`/cadastro`): nome, e-mail e senha (mínimo 6
  caracteres). A senha fica guardada só como hash PBKDF2 com salt —
  nunca em texto claro, nem no arquivo nem no código.
- **Login** (`/login`): e-mail e senha. A sessão dura 30 dias e é um
  token assinado com HMAC (segredo `SECRET_KEY`); o token fica no
  navegador do usuário, não no servidor.
- **O login é OPCIONAL na beta (até 16/12/2026):** sem login, o site funciona como
  antes — gera prova, responde no site, vê o resultado na hora.
  **Depois da beta (a partir de 17/12/2026), login + assinatura ativa passam a ser
  obrigatórios** (ver `DATA_FIM_BETA` no `app.py`): sem login, o site manda para
  `/login`; logado sem assinatura ativa, manda para `/planos`. Admins (Erick e Bita)
  não precisam pagar.
  Com login, o resultado fica salvo no **histórico da conta**
  (`/historico`): cada prova entregue aparece com acertos e nota,
  para acompanhar a evolução. O Raio-X continua aparecendo na hora
  da entrega; o histórico é o que fica guardado por conta.
- Quem está logado vê o próprio nome na inicial, com links para
  "Meu histórico" e "Sair".

### Os dois logins principais (administradores)

- **Erick** (fundador) e **Bita** (o B-Tester, que dá os feedbacks)
  são administradores, com acesso ao **painel de admin** (`/admin`).
- As contas de admin são criadas sozinhas na primeira vez que o
  site sobe, a partir do `.env` — **nenhum e-mail ou senha foi
  inventado e nenhuma senha está escrita no código**:
  - `ADMIN_EMAIL_ERICK` / `ADMIN_SENHA_ERICK`
  - `ADMIN_EMAIL_BITA` / `ADMIN_SENHA_BITA`
- **O QUE FALTA PREENCHER (antes de publicar):**
  1. `SECRET_KEY` — um valor aleatório longo. Sem ele, o site
     funciona, mas todo mundo é deslogado quando o Render reinicia.
  2. `ADMIN_SENHA_ERICK` — a senha temporária do Erick (trocar
     depois do primeiro login).
  3. `ADMIN_EMAIL_BITA` e `ADMIN_SENHA_BITA` — **o e-mail do Bita
     ainda não foi informado**: está em branco no `.env.example`.
     Sem preencher, a conta do Bita NÃO é criada. Preencha quando
     ele passar o e-mail, ou crie a conta dele depois pelo painel.
  4. Confirmar se o e-mail do Erick no `.env.example`
     (joaoerick064@gmail.com, o e-mail que ele já usa) é o certo.
- No Render, coloque essas variáveis em **Environment** — nunca no
  código nem no Git.

### Correção de conceito (08/12/2026 — continua sendo v4)

O corretor **não é humano**: é uma **IA para correção de provas e
de redação**. O Erick **não vai contratar corretores humanos**. A
lista de corretores para contratar foi removida do painel, do
`auth.py` e das rotas — no lugar entrou o bloco "Corretor por IA"
(abaixo). A fila de redações pendentes continua, mas é a fila da
IA, não de um humano.

### Painel de admin (`/admin`) — só Erick e Bita entram

- **Resumo:** quantos usuários cadastrados, quantas provas foram
  entregues, quantas redações estão pendentes e quantas redações a
  IA já corrigiu neste mês.
- **Corretor por IA:** não há corretor humano nem contratação de
  corretores. As provas objetivas têm correção automática pelo
  gabarito, sem custo extra. A redação por foto é corrigida pela
  IA com visão (GPT-5, ~US$ 0,019 por redação), com limite de
  4 redações/mês no plano Aluno, 10/mês no Professor e 4/mês no
  Concurseiro, e teto diário global de 20 sem login. O painel
  mostra o modelo, o custo por redação, os limites, quantas
  redações a IA já corrigiu neste mês e o custo estimado do mês,
  e se a chave da IA está configurada.
- **Redações pendentes de correção:** quando um aluno logado entrega
  uma prova com redação, ela entra nesta fila. A correção é da IA:
  a redação só é corrigida quando o aluno envia a foto da folha.
  Se ficar pendente, é porque a IA ainda não corrigiu — sem chave
  configurada, erro na correção ou limite atingido — e o painel
  mostra o motivo. Quem tenta abrir o painel sem ser admin vê
  "Acesso negado" (testado).

### Arquivos novos (tudo na v4)

- `auth.py` — login, cadastro, token, hash de senha, admins,
  histórico, redações pendentes e registro das redações corrigidas
  pela IA (só stdlib, sem dependência nova no `requirements.txt`).
  Não há lista de corretores humanos: o corretor é uma IA.
- `login.html`, `cadastro.html`, `admin.html`, `historico.html`.
- `usuarios.json` (contas), `historico.json` (resultados por
  conta), `redacoes.json` (fila de redações), `redacoes_corrigidas.json`
  (redações já corrigidas pela IA, com nota e modelo). O arquivo
  `corretores.json` da versão anterior fica vazio e não é mais
  usado — não há contratação de corretores humanos. São arquivos JSON locais — funcionam no
  Render, mas se o serviço for recriado do zero eles voltam vazios.
  No lançamento (fevereiro/2027), o ideal é trocar por um banco
  de dados de verdade (PostgreSQL).
- `app.py` ganhou só as rotas de login no final do arquivo e o
  registro do histórico na entrega da prova — o código de geração
  de provas não foi tocado.

### Pagamento por Pix com Mercado Pago (08/12/2026 — continua sendo v4)

Só Pix, sem cartão. O Erick já tem conta no Mercado Pago e vende
como **pessoa física (CPF), sem CNPJ por enquanto** — o Mercado
Pago aceita conta de pessoa física.

**Como funciona:**
- O usuário faz login e abre **/planos** (botão "Assinar por Pix"
  na inicial e na barra de login). Escolhe Aluno R$ 14,90/mês,
  Professor R$ 29,90/mês ou Concurseiro R$ 39,90/mês.
- O site cria o pagamento Pix na API do Mercado Pago e mostra o
  QR Code e o código copia e cola. Nenhum dado de cartão é pedido
  em lugar nenhum, e nenhum dado financeiro fica no site: quem
  cobra é o Mercado Pago.
- Quando o Pix é pago, o Mercado Pago avisa o site no webhook
  `POST /webhook/mercadopago`. O site **confirma consultando a
  API do Mercado Pago** (nunca confia só no aviso) e libera o
  plano na conta por 30 dias. Enquanto o pagamento não for
  confirmado, o plano continua **bloqueado**.
- Arquivos novos: `pagamento.py` (só stdlib, sem dependência
  nova), `planos.html`, `assinaturas.json` (plano, início e
  vencimento por conta) e `pagamentos.json` (pagamentos criados).
  O resumo do admin (`/api/admin/resumo`) mostra quantas
  assinaturas estão ativas.

**O que o Erick precisa fazer no Mercado Pago (passo a passo):**
1. Entrar na conta do Mercado Pago e ir em **Seu negócio >
   Configurações > Credenciais**.
2. Copiar o **Access Token** — primeiro o de **TESTE**, para
   testar sem cobrar nada de verdade; depois o de **PRODUÇÃO**.
3. No Render, no serviço do site, ir em **Environment** e criar
   a variável `MERCADO_PAGO_ACCESS_TOKEN` com esse token.
   Nunca escreva o token no código, no .env nem no Git.
4. No painel do Mercado Pago, em **Webhooks**, cadastrar a URL
   `https://bancodeprovasbrasil.com.br/webhook/mercadopago`
   (também está no `.env.example`, como
   `MERCADO_PAGO_WEBHOOK_URL`).
5. Salvar no Render ("Save, rebuild, and deploy") e esperar o
   deploy terminar.

**Como testar sem gastar nada (modo de teste):**
1. No Render, em Environment, colocar `MERCADO_PAGO_SIMULADO=ok`
   (sem o token de verdade). O site gera um Pix **fictício**,
   marcado como TESTE em todo lugar — não paga nada de verdade.
2. Na página /planos, gerar o Pix de teste e clicar em "Simular
   pagamento aprovado (teste)": o plano é liberado por 30 dias.
3. Para cobrar de verdade, **tirar** o `MERCADO_PAGO_SIMULADO`
   e colocar o Access Token de produção.

**Segurança:** a chave do Mercado Pago fica só no Render, em
Environment. O site nunca guarda número de cartão, senha de
banco ou chave de pagamento. Se o token vazar, dá para gerar
outro no painel do Mercado Pago e trocar no Render.

**Limite conhecido:** os dados (contas, assinaturas, pagamentos)
ficam em arquivos JSON locais — funcionam no Render, mas voltam
vazios se o serviço for recriado do zero. No lançamento
(fevereiro/2027), o ideal é trocar por PostgreSQL, como já
anotado para o login.

### Testes do pagamento (modo de teste, sem token real)
- `python3 -m py_compile` em todos os `.py`: OK.
- Assinar sem login: recusado. Plano inválido: recusado.
- Pix de teste gerado (Aluno R$ 14,90, Professor R$ 29,90,
  Concurseiro R$ 39,90), marcado como TESTE, com QR Code e
  código copia e cola fictícios.
- Pagamento pendente: assinatura **bloqueada** (`ativo: false`).
- Simulação de aprovação: plano liberado por 30 dias
  (`ativo: true`, vencimento = hoje + 30 dias).
- Webhook do Mercado Pago com o mesmo pagamento: devolve 200 e
  não duplica a assinatura.
- Pagamento de outro usuário: não aparece para quem não é o dono.
- Sem token e sem modo de teste: erro claro de que o pagamento
  ainda não está configurado, sem inventar Pix nem aprovação.
- Rotas `/`, `/planos`, `/login`, `/cadastro`, `/aluno`,
  `/professor`, `/concurso` e `/logo.png` retornam 200;
  `/basecurricular` continua 404 em HTML.
- Zero ocorrências de chave de API, token ou senha no zip.
  **Não testado ao vivo com o Mercado Pago de verdade** — o
  Erick precisa testar com o token de teste e depois com o de
  produção, antes de divulgar o pagamento.

### Testes do login (IA simulada, sem chave real)

- `python3 -m py_compile` em todos os `.py`: OK.
- Cadastro de usuário de teste, login certo e login com senha
  errada (rejeitado), token adulterado (rejeitado), token expirado
  (rejeitado).
- Prova entregue com token: resultado salvo no histórico da conta;
  prova entregue sem login: resultado só na tela, sem salvar.
- Painel de admin sem ser admin: **403 / "Acesso negado"**;
  como admin: resumo com os números e as listas.
- Rotas `/`, `/login`, `/cadastro`, `/admin`, `/historico` e
  `/logo.png` retornam 200; `/basecurricular` continua 404 em HTML.
- Zero ocorrências de chave de API ou de senha no zip.
