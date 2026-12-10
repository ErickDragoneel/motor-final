"""Teste do codigo por escola/cursinho da v4 (10/12/2026, sem criar v5).

Sistema novo, no mesmo padrao da familia (JSON local, painel de
admin, sem senha de ninguem no painel):
- O Erick cria o codigo no painel (nome, tipo, pacote, prazo) e
  os limites ja vem do pacote.
- Ele cola a lista de e-mails liberados (um por linha, com o tipo).
- Cada professor/aluno cria a PROPRIA conta com a PROPRIA senha
  no /cadastro, digitando o codigo. So entra se o e-mail estiver
  na lista daquele codigo e houver vaga no limite.
- Depois da beta (a partir de 17/12/2026), quem entrou pelo codigo
  usa o site sem pagar, enquanto o pacote estiver dentro do prazo
  e o e-mail continuar na lista. Pacote vencido, codigo desativado
  ou e-mail removido da lista = acesso bloqueado.

Roda sem chave real, sem pagamento real, com IA simulada (nao gera
prova aqui - so testa cadastro, login e o portao pos-beta):

    python3 teste_codigos_escola.py

O teste copia o projeto para uma pasta temporaria, para nao sujar
os arquivos JSON de verdade (usuarios.json, escolas.json), e usa
BETA_HOJE para simular as datas (beta, pos-beta e pacote vencido).

Casos:
1. Criar codigo SERMAIS-2027 (Cursinho Medio, 6 meses): limites
   do pacote (15 prof. / 300 alunos / 10 turmas / 600 redacoes)
   e fim = inicio + 6 meses.
2. Cadastrar 2 e-mails na lista (1 professor, 1 aluno), colando
   a lista de uma vez.
3. E-mail liberado entra com o codigo e cria a propria senha e
   conta (professor e aluno).
4. E-mail fora da lista tentando usar o codigo e recusado, com
   mensagem clara.
5. E-mail liberado como professor tentando entrar como aluno e
   recusado (o tipo tem de bater com o da lista).
6. Limite do pacote: escola com max. 1 aluno - o 1o entra, o 2o
   e recusado por limite atingido.
7. Desativar o codigo: depois da beta, o acesso e bloqueado
   (/api/acesso manda para /planos).
8. Pacote vencido (data simulada depois do fim): acesso bloqueado.
9. Remover o e-mail da lista: o acesso e bloqueado na hora, mesmo
   com o codigo ativo e dentro do prazo.
10. Admin ve o resumo: quantos entraram, quantos faltam no limite
    e quem entrou - sem nenhuma senha no resumo.
11. Quem nao e admin nao usa os endpoints de admin.
12. Conta que ja existia vincula o codigo depois (/api/vincular-escola).
"""
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

# Copia o projeto para uma pasta temporaria, para os JSONs de teste
# nao sujarem os arquivos de verdade.
ORIGEM = Path(__file__).resolve().parent
TMP = Path(tempfile.mkdtemp(prefix="bp-teste-escolas-"))
shutil.copytree(ORIGEM, TMP, dirs_exist_ok=True,
                ignore=shutil.ignore_patterns("__pycache__"))
sys.path.insert(0, str(TMP))

os.environ["SECRET_KEY"] = "chave-de-teste-codigo-escola"
os.environ["BETA_HOJE"] = "2026-12-10"

import auth as auth_mod  # noqa: E402
import app as app_mod  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

cliente = TestClient(app_mod.app)
PASSOU = []
FALHOU = []


def verificar(nome, condicao, detalhe=""):
    if condicao:
        PASSOU.append(nome)
        print(f"  OK   {nome}")
    else:
        FALHOU.append(nome)
        print(f"  FALHOU {nome} {detalhe}")


def login(email, senha):
    r = cliente.post("/api/login", json={"nome": "", "email": email,
                                        "senha": senha})
    d = r.json()
    assert "token" in d, f"login falhou: {d}"
    return d["token"]


def cabecalho(token):
    return {"Authorization": f"Bearer {token}"}


def main():
    print("== 0. Preparacao: conta de admin ==")
    _u, erro = auth_mod.criar_usuario("Erick", "erick@teste.com",
                                      "senha-do-erick", papel="admin")
    verificar("admin criado", erro is None, str(erro))
    token_admin = login("erick@teste.com", "senha-do-erick")

    print("== 1. Criar codigo SERMAIS-2027 (Cursinho Medio, 6 meses) ==")
    r = cliente.post("/api/admin/escolas",
                     json={"nome": "Colégio Ser Mais", "tipo": "cursinho",
                           "pacote": "Médio", "prazo_meses": 6,
                           "codigo": "SERMAIS-2027"},
                     headers=cabecalho(token_admin))
    d = r.json()
    verificar("codigo criado sem erro", "erro" not in d, str(d))
    escola = d.get("escola", {})
    verificar("codigo e SERMAIS-2027",
              escola.get("codigo") == "SERMAIS-2027", str(escola))
    verificar("limites do Cursinho Medio: 15 prof.",
              escola.get("max_professores") == 15, str(escola))
    verificar("limites do Cursinho Medio: 300 alunos",
              escola.get("max_alunos") == 300, str(escola))
    verificar("limites do Cursinho Medio: 10 turmas",
              escola.get("max_turmas") == 10, str(escola))
    verificar("limites do Cursinho Medio: 600 redacoes/mes",
              escola.get("redacoes_mes") == 600, str(escola))
    verificar("inicio 2026-12-10 (data simulada)",
              escola.get("inicio") == "2026-12-10", str(escola))
    verificar("fim = inicio + 6 meses (2027-06-10)",
              escola.get("fim") == "2027-06-10", str(escola))
    verificar("codigo ativo e vigente",
              escola.get("ativo") is True and escola.get("vigente") is True)

    print("== 1b. Codigo sugerido pelo nome (sem digitar o codigo) ==")
    r = cliente.post("/api/admin/escolas",
                     json={"nome": "Colégio New Way", "tipo": "escola",
                           "pacote": "Pequeno", "prazo_meses": 3,
                           "codigo": ""},
                     headers=cabecalho(token_admin))
    d = r.json()
    verificar("codigo sugerido NEWWAY-2026",
              d.get("escola", {}).get("codigo") == "NEWWAY-2026", str(d))
    verificar("limites da Escola Pequena: 10/150/6/150",
              (d.get("escola", {}).get("max_professores") == 10
               and d.get("escola", {}).get("max_alunos") == 150
               and d.get("escola", {}).get("max_turmas") == 6
               and d.get("escola", {}).get("redacoes_mes") == 150), str(d))

    print("== 2. Cadastrar 2 e-mails na lista (1 professor, 1 aluno) ==")
    r = cliente.post("/api/admin/escolas/SERMAIS-2027/emails",
                     json={"emails": ("prof.sermais@teste.com,professor\n"
                                      "aluno.sermais@teste.com,aluno"),
                           "tipo_padrao": "aluno"},
                     headers=cabecalho(token_admin))
    d = r.json()
    verificar("2 e-mails adicionados", len(d.get("adicionados", [])) == 2,
              str(d))
    verificar("nenhum problema na lista", d.get("problemas") == [], str(d))
    verificar("lista liberada tem 2 e-mails",
              d.get("escola", {}).get("emails_liberados") == 2, str(d))

    print("== 2b. Linha duplicada e invalida sao avisadas, nao quebram ==")
    r = cliente.post("/api/admin/escolas/SERMAIS-2027/emails",
                     json={"emails": ("prof.sermais@teste.com,professor\n"
                                      "nao-e-email\n"
                                      "novo.sermais@teste.com,aluno"),
                           "tipo_padrao": "aluno"},
                     headers=cabecalho(token_admin))
    d = r.json()
    verificar("so o novo entra (1 adicionado)",
              len(d.get("adicionados", [])) == 1, str(d))
    verificar("2 problemas avisados (duplicado + invalido)",
              len(d.get("problemas", [])) == 2, str(d))

    print("== 3. E-mail liberado entra com o codigo e cria a conta ==")
    r = cliente.post("/api/cadastro",
                     json={"nome": "Professora Ser Mais",
                           "email": "prof.sermais@teste.com",
                           "senha": "senha-da-professora",
                           "codigo_escola": "SERMAIS-2027",
                           "tipo_escola": "professor"})
    d = r.json()
    verificar("professora cria a conta com o codigo",
              "token" in d and "erro" not in d, str(d))
    verificar("conta vinculada ao codigo",
              d.get("usuario", {}).get("codigo_escola") == "SERMAIS-2027",
              str(d))
    verificar("tipo professor na conta",
              d.get("usuario", {}).get("tipo_escola") == "professor", str(d))
    verificar("resposta traz a escola e a validade",
              d.get("escola", {}).get("nome") == "Colégio Ser Mais"
              and d.get("escola", {}).get("fim") == "2027-06-10", str(d))
    token_prof = d["token"]
    r = cliente.post("/api/cadastro",
                     json={"nome": "Aluno Ser Mais",
                           "email": "aluno.sermais@teste.com",
                           "senha": "senha-do-aluno",
                           "codigo_escola": "sermais-2027",
                           "tipo_escola": "aluno"})
    d = r.json()
    verificar("aluno cria a conta (codigo em minusculas tambem vale)",
              "token" in d and "erro" not in d, str(d))
    token_aluno = d["token"]
    verificar("o admin NAO ve senha no resumo da escola",
              "senha" not in json.dumps(
                  cliente.get("/api/admin/escolas/SERMAIS-2027",
                              headers=cabecalho(token_admin)).json()),
              "senha apareceu no resumo")

    print("== 4. E-mail fora da lista e recusado ==")
    r = cliente.post("/api/cadastro",
                     json={"nome": "Intruso",
                           "email": "intruso@fora.com",
                           "senha": "senha-do-intruso",
                           "codigo_escola": "SERMAIS-2027",
                           "tipo_escola": "aluno"})
    d = r.json()
    verificar("cadastro com codigo recusado",
              "erro" in d and "token" not in d, str(d))
    verificar("mensagem clara (e-mail nao esta na lista)",
              "lista" in d.get("erro", ""), str(d))
    verificar("a conta do intruso NAO foi criada",
              auth_mod.buscar_por_email("intruso@fora.com") is None)

    print("== 5. Tipo errado e recusado ==")
    r = cliente.post("/api/cadastro",
                     json={"nome": "Aluno fingindo ser professor",
                           "email": "aluno.sermais@teste.com",
                           "senha": "outra-senha",
                           "codigo_escola": "SERMAIS-2027",
                           "tipo_escola": "professor"})
    d = r.json()
    verificar("tipo diferente do da lista e recusado",
              "erro" in d and "liberado como aluno" in d.get("erro", ""),
              str(d))

    print("== 6. Limite do pacote ==")
    r = cliente.post("/api/admin/escolas",
                     json={"nome": "Cursinho Teste Limite",
                           "tipo": "cursinho", "pacote": "Pequeno",
                           "prazo_meses": 3, "codigo": "LIMITE-2027",
                           "max_alunos": 1},
                     headers=cabecalho(token_admin))
    verificar("escola de teste criada com max. 1 aluno",
              r.json().get("escola", {}).get("max_alunos") == 1, str(r.json()))
    cliente.post("/api/admin/escolas/LIMITE-2027/emails",
                 json={"emails": "a1@teste.com,aluno\na2@teste.com,aluno",
                       "tipo_padrao": "aluno"},
                 headers=cabecalho(token_admin))
    r1 = cliente.post("/api/cadastro",
                      json={"nome": "Aluno 1", "email": "a1@teste.com",
                            "senha": "senha123",
                            "codigo_escola": "LIMITE-2027",
                            "tipo_escola": "aluno"})
    verificar("1o aluno entra (dentro do limite)",
              "token" in r1.json(), str(r1.json()))
    r2 = cliente.post("/api/cadastro",
                      json={"nome": "Aluno 2", "email": "a2@teste.com",
                            "senha": "senha123",
                            "codigo_escola": "LIMITE-2027",
                            "tipo_escola": "aluno"})
    d2 = r2.json()
    verificar("2o aluno recusado (limite atingido)",
              "erro" in d2 and "limite" in d2.get("erro", ""), str(d2))

    print("== 7. Desativar o codigo bloqueia o acesso depois da beta ==")
    os.environ["BETA_HOJE"] = "2026-12-17"  # beta acabou
    r = cliente.get("/api/acesso", headers=cabecalho(token_prof))
    d = r.json()
    verificar("antes de desativar: acesso liberado pos-beta",
              d.get("redirect") is None
              and d.get("escola", {}).get("ativo") is True, str(d))
    r = cliente.post("/api/admin/escolas/SERMAIS-2027/desativar",
                     headers=cabecalho(token_admin))
    verificar("codigo desativado", r.json().get("ok") is True, str(r.json()))
    r = cliente.get("/api/acesso", headers=cabecalho(token_prof))
    d = r.json()
    verificar("depois de desativar: manda para /planos",
              d.get("redirect") == "/planos"
              and d.get("escola", {}).get("ativo") is False, str(d))
    _usuario, erro_portao = app_mod._verificar_acesso_pago(
        type("Req", (), {"headers": {"authorization": "Bearer " + token_prof}})())
    verificar("portao bloqueia gerar prova com codigo desativado",
              erro_portao is not None
              and erro_portao.get("exige_assinatura") is True,
              str(erro_portao))
    r = cliente.post("/api/admin/escolas/SERMAIS-2027/ativar",
                     headers=cabecalho(token_admin))
    verificar("codigo reativado", r.json().get("ok") is True, str(r.json()))
    r = cliente.get("/api/acesso", headers=cabecalho(token_prof))
    verificar("depois de reativar: acesso liberado de novo",
              r.json().get("redirect") is None, str(r.json()))

    print("== 8. Pacote vencido bloqueia o acesso ==")
    os.environ["BETA_HOJE"] = "2027-06-11"  # depois do fim (2027-06-10)
    r = cliente.get("/api/acesso", headers=cabecalho(token_aluno))
    d = r.json()
    verificar("pacote vencido: manda para /planos",
              d.get("redirect") == "/planos", str(d))
    os.environ["BETA_HOJE"] = "2026-12-17"
    r = cliente.get("/api/acesso", headers=cabecalho(token_aluno))
    verificar("dentro do prazo: acesso liberado",
              r.json().get("redirect") is None, str(r.json()))

    print("== 9. Remover o e-mail da lista bloqueia na hora ==")
    r = cliente.delete(
        "/api/admin/escolas/SERMAIS-2027/emails/aluno.sermais@teste.com",
        headers=cabecalho(token_admin))
    verificar("e-mail removido da lista", r.json().get("ok") is True,
              str(r.json()))
    r = cliente.get("/api/acesso", headers=cabecalho(token_aluno))
    verificar("sem o e-mail na lista: manda para /planos",
              r.json().get("redirect") == "/planos", str(r.json()))
    r = cliente.get("/api/acesso", headers=cabecalho(token_prof))
    verificar("a professora (ainda na lista) continua liberada",
              r.json().get("redirect") is None, str(r.json()))

    print("== 10. Admin ve o resumo da escola ==")
    r = cliente.get("/api/admin/escolas/SERMAIS-2027",
                    headers=cabecalho(token_admin))
    d = r.json().get("escola", {})
    verificar("resumo: 1 professora entrou",
              d.get("professores") == 1, str(d))
    verificar("resumo: 1 aluno entrou",
              d.get("alunos") == 1, str(d))
    verificar("resumo: faltam 14 professores",
              d.get("professores_restantes") == 14, str(d))
    verificar("resumo: faltam 299 alunos",
              d.get("alunos_restantes") == 299, str(d))
    verificar("resumo: lista de quem entrou tem 2 pessoas",
              len(d.get("quem_entrou", [])) == 2, str(d))
    verificar("resumo: redacoes do mes 0/600",
              d.get("redacoes_usadas_mes") == 0
              and d.get("redacoes_mes") == 600, str(d))

    print("== 11. Quem nao e admin nao usa os endpoints ==")
    r = cliente.post("/api/admin/escolas",
                     json={"nome": "Tentativa", "tipo": "escola",
                           "pacote": "Pequeno", "prazo_meses": 3,
                           "codigo": "TENTATIVA-2027"},
                     headers=cabecalho(token_prof))
    verificar("professora nao cria codigo",
              "erro" in r.json(), str(r.json()))
    r = cliente.get("/api/admin/escolas", headers=cabecalho(token_prof))
    verificar("professora nao lista escolas",
              "erro" in r.json(), str(r.json()))

    print("== 12. Conta que ja existia vincula o codigo depois ==")
    _u2, _e2 = auth_mod.criar_usuario(
        "Aluno Novo", "novo.sermais@teste.com", "senha-do-novo")
    token_novo = login("novo.sermais@teste.com", "senha-do-novo")
    cliente.post("/api/admin/escolas/SERMAIS-2027/emails",
                 json={"emails": "novo.sermais@teste.com,aluno",
                       "tipo_padrao": "aluno"},
                 headers=cabecalho(token_admin))
    r = cliente.post("/api/vincular-escola",
                     json={"codigo": "SERMAIS-2027", "tipo": "aluno"},
                     headers=cabecalho(token_novo))
    d = r.json()
    verificar("conta existente vincula o codigo",
              "erro" not in d
              and d.get("usuario", {}).get("codigo_escola") == "SERMAIS-2027",
              str(d))
    r = cliente.get("/api/acesso", headers=cabecalho(token_novo))
    verificar("depois de vincular: acesso liberado pos-beta",
              r.json().get("redirect") is None, str(r.json()))
    r = cliente.post("/api/vincular-escola",
                     json={"codigo": "SERMAIS-2027", "tipo": "aluno"},
                     headers=cabecalho(token_novo))
    verificar("vincular 2 vezes e recusado",
              "erro" in r.json(), str(r.json()))

    print()
    print(f"PASSARAM: {len(PASSOU)}  FALHARAM: {len(FALHOU)}")
    if FALHOU:
        print("Falhas:", FALHOU)
        shutil.rmtree(TMP, ignore_errors=True)
        sys.exit(1)
    shutil.rmtree(TMP, ignore_errors=True)
    print("Tudo certo. Pasta temporaria apagada.")


if __name__ == "__main__":
    main()
