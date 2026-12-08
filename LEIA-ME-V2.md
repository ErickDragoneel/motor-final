# Banco de Provas Brasil — v2 (08/12/2026): cobertura e gabarito

Corrige o bug que o Erick encontrou testando uma prova de 3º Ano,
Português, Figuras de Linguagem, 12 questões: só vinham comparação,
personificação e metáfora, e o gabarito era A,A,A,B,B,B,A,C,A,A.

## O que causava o bug

1. O prompt só dizia "crie N questões sobre o tema". A IA escolhia os
   subtipos mais fáceis e repetia os mesmos em todas as questões.
2. O corretor da v1 só desfazia 3 respostas seguidas iguais, trocando
   por qualquer letra. Uma prova A,A,A,B,B,B virava A,A,C,B,B,D — sem
   D e E, sem equilíbrio nenhum.

## O que mudou na v2 (só `app.py`, `gerador_perguntas.py`, `gerar_prova.py`)

- **Cobertura:** o prompt agora lista os subtipos do tema (para Figuras
  de Linguagem: comparação, metáfora, personificação, ironia, antítese,
  zeugma, hipérbole, eufemismo, paradoxo, sinestesia, metonímia,
  aliteração, anáfora, pleonasmo, etc.) e exige um subtipo DIFERENTE
  por questão — nunca repetir em provas de até 12, no máximo 2 vezes
  em provas maiores. Cada questão traz uma linha `SUBTIPO: ...`, que o
  código confere. Lotes seguintes já recebem a lista de subtipos usados.
- **Substituição:** se uma questão repetir um subtipo além do limite,
  o código gera outra questão só daquele lugar, pedindo um subtipo que
  ainda falta na prova.
- **Gabarito equilibrado:** o código agora mira a contagem ideal por
  letra — 10 questões: 2 de cada; 12: 2–3 de cada; 60: ~12 de cada —
  e só troca a letra se não criar outra sequência de 3 iguais. A
  resposta certa continua certa, só muda de letra.
- **Conferência visível:** a prova devolvida começa com
  `CONFERENCIA DO PROFESSOR` — contagem do gabarito
  (ex.: `A:3 B:2 C:3 D:2 E:2`) e lista dos subtipos cobertos. A API
  também devolve `gabarito_contagem` e `subtipos` no JSON.
- **Se não cobrir, erro em vez de prova repetida:** se a IA não
  conseguir variedade suficiente mesmo após tentar substituir, o site
  devolve um erro claro dizendo quantos subtipos vieram — nunca
  entrega uma prova repetitiva como se estivesse completa.

Nada da v1 foi quebrado: limite de 60 em lotes de 10, validação de
quantidade, tema restrito, logo, hero, 404 em HTML, rodapés, e nenhuma
chave de API no código (use só `OPENAI_API_KEY` no Render ou `.env`).

## Como testar no computador

1. Extraia este zip e entre na pasta `motor-final-atualizado-v2`.
2. Copie `.env.example` para `.env` e coloque a chave da OpenAI.
3. `pip install -r requirements.txt`
4. `uvicorn app:app --host 127.0.0.1 --port 8000`
5. Teste o caso do bug: Professor, Português, 3º Ano Ensino Médio,
   tema `Figuras de Linguagem`, 12 questões. Confira no topo da prova:
   - `Gabarito:` com cada letra 2–3 vezes, sem 3 seguidas iguais;
   - `Subtipos cobertos (12):` com 12 figuras diferentes, incluindo
     ironia, antítese, zeugma, hipérbole e eufemismo.
6. Teste também uma prova de 60 questões e confirme ~12 de cada letra.

## Como publicar no Render

Substitua os arquivos do projeto por esta pasta v2 (ou suba ao GitHub
que o Render usa). Build `pip install -r requirements.txt`, Start
`uvicorn app:app --host 0.0.0.0 --port $PORT` (o `Procfile` já tem
isso), variável de ambiente `OPENAI_API_KEY` com a chave da OpenAI.
Depois teste no site com o caso das Figuras de Linguagem acima.

## Testes feitos (sem chave real, com IA simulada)

- `python3 -m py_compile` em todos os `.py`: OK.
- Gabarito `A,A,A,B,B,B,A,C,A,A` → corrigido para 2 de cada letra
  (A:2 B:2 C:2 D:2 E:2), sem tripla, com a resposta certa preservada
  em cada questão.
- Cobertura de 12 questões com só 3 subtipos → detectada (3 distintos,
  até 5 do mesmo) e corrigida no fluxo completo para 12 subtipos
  diferentes; quando a IA simulada insistiu no repetitivo, o site
  devolveu erro claro em vez de prova repetida.
- 60 questões com gabarito todo em A → equilibrado para 12 de cada.
- Servidor sem chave: `/`, `/professor`, `/aluno`, `/concurso`,
  `/basecurricular` e `/logo.png` retornam 200; 404 em HTML;
  `/gerar_prova` sem chave devolve erro claro, sem travar.
- **Não testado ao vivo:** geração real de 12/60 questões com a
  OpenAI — não havia chave válida para usar. O Erick precisa fazer
  esse teste depois do deploy, com a chave dele.
