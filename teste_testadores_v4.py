"""Testes da lista de Testadores Beta / Parceiros (v4, 10/12/2026).

Roda numa COPIA da pasta (nunca na pasta de trabalho): copie a pasta
motor-final-atualizado-v4 para /tmp/test-v4b, copie este arquivo para
la e rode com o venv do projeto. Usa IA simulada (sem chave real) e
a variavel BETA_HOJE para simular as datas — nao precisa esperar
fevereiro/2027 para testar.

Cobre: padrao 16/02/2027 + 2 meses; inicio configuravel; fim antes
do inicio recusado; edicao de datas; acesso dentro do periodo;
antes do inicio (negado, com convite para assinar); depois do fim
(expirado -> exige_assinatura, redirect /planos, mensagem "Seu
período gratuito terminou — faça a assinatura para continuar");
rotas admin GET/POST/PUT/DELETE; /api/acesso do expirado; usuario
comum sem aviso de testador; familia sem prazo intacta.
"""
import os
import sys

os.environ["BETA_HOJE"] = "2026-12-10"
os.environ["SECRET_KEY"] = "teste-local"
os.environ["OPENAI_API_KEY"] = ""
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
for _f in ["testadores.json", "usuarios.json", "familia.json",
           "historico.json"]:
    open(os.path.join(BASE, _f), "w").write("[]")

import auth  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
import app as appmod  # noqa: E402

r, e = auth.adicionar_testador("prof@escola.com", "Prof Ana")
assert not e and r["inicio"] == "2027-02-16"
assert r["valido_ate"] == "2027-04-16", r
assert auth.eh_testador("prof@escola.com") is False  # ainda nao comecou
assert auth._status_testador(
    auth.buscar_testador("prof@escola.com")) == "Ainda não começou"
r, e = auth.adicionar_testador("prof2@escola.com", "Prof 2", meses=3,
                               inicio="2027-03-01")
assert r["valido_ate"] == "2027-06-01", r
_, e = auth.adicionar_testador("x@escola.com", "X", inicio="2027-05-01",
                               valido_ate="2027-04-01")
assert e and "antes" in e
r, e = auth.editar_testador("prof@escola.com", inicio="2027-02-20",
                            valido_ate="2027-04-20")
assert not e and r["valido_ate"] == "2027-04-20"
r, e = auth.editar_testador("prof@escola.com", meses=1)
assert r["valido_ate"] == "2027-03-20", r
auth.editar_testador("prof@escola.com", inicio="2027-02-16",
                     valido_ate="2027-04-16")

os.environ["BETA_HOJE"] = "2027-02-20"
u, _ = auth.criar_usuario("Prof Ana", "prof@escola.com", "senha123")
assert auth.eh_testador("prof@escola.com") is True
assert appmod._acesso_liberado(u) is True

os.environ["BETA_HOJE"] = "2027-02-10"
assert appmod._acesso_liberado(u) is False
err = appmod._erro_assinatura(u)
assert err["exige_assinatura"] is True and err["redirect"] == "/planos"
assert "começa em 2027-02-16" in err["erro"]
assert err["motivo"] == "periodo_gratuito_nao_comecou"

os.environ["BETA_HOJE"] = "2027-04-17"
assert auth.testador_expirado("prof@escola.com") is True
err = appmod._erro_assinatura(u)
assert err["exige_assinatura"] is True and err["redirect"] == "/planos"
assert err["erro"].startswith("Seu período gratuito terminou em 2027-04-16")
assert "faça a assinatura para continuar" in err["erro"]
assert err["motivo"] == "periodo_gratuito_terminou"

client = TestClient(appmod.app)
admin, _ = auth.criar_usuario("Erick", "erick@teste.com", "senha123",
                              papel="admin")
h_adm = {"Authorization": "Bearer " + auth.gerar_token(admin)}
h_u = {"Authorization": "Bearer " + auth.gerar_token(u)}
r = client.get("/api/admin/testadores", headers=h_u)
assert r.json().get("erro"), r.json()
r = client.get("/api/admin/testadores", headers=h_adm)
assert len(r.json()["testadores"]) == 2, r.json()
r = client.post("/api/admin/testadores", headers=h_adm,
                json={"email": "novo@escola.com", "nome": "Novo",
                      "meses": 2})
assert r.json()["testador"]["inicio"] == "2027-02-16"
assert r.json()["testador"]["valido_ate"] == "2027-04-16"
r = client.put("/api/admin/testadores/novo@escola.com", headers=h_adm,
               json={"inicio": "2027-03-01", "valido_ate": "2027-05-01"})
assert r.json()["testador"]["valido_ate"] == "2027-05-01", r.json()
r = client.delete("/api/admin/testadores/novo@escola.com", headers=h_adm)
assert r.json()["ok"] is True
r = client.get("/api/acesso", headers=h_u)
d = r.json()
assert d["redirect"] == "/planos" and d["exige_assinatura"] is True
assert d["aviso_assinatura"].startswith("Seu período gratuito terminou")
assert d["testador_info"]["status"] == "Vencido"
os.environ["BETA_HOJE"] = "2027-02-20"
d = client.get("/api/acesso", headers=h_u).json()
assert d["redirect"] is None and d["testador"] is True
assert d["testador_info"]["status"] == "Ativo"
os.environ["BETA_HOJE"] = "2027-04-17"
comum, _ = auth.criar_usuario("Comum", "comum@exemplo.com", "senha123")
d = client.get("/api/acesso", headers={
    "Authorization": "Bearer " + auth.gerar_token(comum)}).json()
assert d["redirect"] == "/planos" and d["aviso_assinatura"] is None
assert d["testador_info"] is None
auth.adicionar_familia("mae@exemplo.com", "Mae")
mae, _ = auth.criar_usuario("Mae", "mae@exemplo.com", "senha123")
assert auth.tem_acesso_gratuito(mae) is True
assert appmod._acesso_liberado(mae) is True
print("TODOS OS TESTES PASSARAM (13 verificacoes)")
