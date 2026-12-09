"""Pagamento por Pix com Mercado Pago (v4, 08/12/2026).

SEM criar v5. Modulo separado, como auth.py, para nao tocar no
codigo de geracao de provas.

COMO FUNCIONA (so Pix, sem cartao):
- O usuario logado escolhe um plano em /planos. O site cria um
  pagamento Pix na API do Mercado Pago (POST /v1/payments, com
  payment_method_id "pix") e mostra o QR Code e o codigo copia e
  cola. NENHUM dado de cartao e pedido em lugar nenhum, e nenhum
  dado financeiro fica no site: quem cobra e o Mercado Pago.
- O Mercado Pago avisa o site quando o Pix e pago, no webhook
  POST /webhook/mercadopago. O site confirma o pagamento
  consultando a API do Mercado Pago (GET /v1/payments/{id}) e,
  se estiver aprovado, libera o plano na conta por 30 dias.
- Enquanto o pagamento nao for confirmado, o plano continua
  BLOQUEADO (assinatura_ativa() devolve False). Nada e liberado
  "na confianca" nem inventado.
- A chave do Mercado Pago vem SO de variavel de ambiente
  (MERCADO_PAGO_ACCESS_TOKEN). Sem ela, o site mostra mensagem
  clara de que o pagamento ainda nao esta configurado e NAO
  inventa pagamento aprovado. NUNCA escreva o token no codigo,
  no .env.example (fica em branco) ou no Git.
- O Erick vende como PESSOA FISICA (CPF), sem CNPJ por enquanto.
  O Mercado Pago aceita conta de pessoa fisica.

MODO DE TESTE (sem token real):
- MERCADO_PAGO_SIMULADO=ok: cria um Pix FICTICIO, marcado como
  TESTE em todo lugar (qr_code e codigo copia e cola falsos, que
  nao pagam nada de verdade), e o endpoint
  POST /api/pagamento/{id}/simular-aprovacao simula o webhook de
  pagamento aprovado, para testar a liberacao do plano sem gastar
  nada. Sem essa variavel, vale o Mercado Pago de verdade.

Planos (mensais, 30 dias):
- aluno: R$ 14,90 - Simulados ENEM e historico de evolucao.
- professor: R$ 29,90 - Provas por turma, ate 60 questoes.
- concurseiro: R$ 39,90 - Prova por banca, com redacao.
"""
import base64
import json
import os
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ARQ_ASSINATURAS = BASE_DIR / "assinaturas.json"
ARQ_PAGAMENTOS = BASE_DIR / "pagamentos.json"

MP_API = "https://api.mercadopago.com"

# Planos em centavos (o Mercado Pago recebe valor com decimais).
PLANOS = {
    "aluno": {
        "nome": "Aluno",
        "valor": 14.90,
        "descricao": "Simulados ENEM e historico de evolucao.",
    },
    "professor": {
        "nome": "Professor",
        "valor": 29.90,
        "descricao": "Provas por turma, ate 60 questoes, notas por turma e bimestre.",
    },
    "concurseiro": {
        "nome": "Concurseiro",
        "valor": 39.90,
        "descricao": "Prova por banca, com redacao quando a banca cobra.",
    },
}
DURACAO_DIAS = 30


# ------------------------------------------------------------------ arquivos
def _carregar_json(caminho, padrao):
    try:
        with open(caminho, "r", encoding="utf-8") as f:
            dados = json.load(f)
        return dados if isinstance(dados, type(padrao)) else padrao
    except (FileNotFoundError, json.JSONDecodeError):
        return padrao


def _salvar_json(caminho, dados):
    tmp = caminho.with_suffix(caminho.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)
    os.replace(tmp, caminho)


def _carregar_assinaturas():
    return _carregar_json(ARQ_ASSINATURAS, [])


def _salvar_assinaturas(assinaturas):
    _salvar_json(ARQ_ASSINATURAS, assinaturas)


def _carregar_pagamentos():
    return _carregar_json(ARQ_PAGAMENTOS, [])


def _salvar_pagamentos(pagamentos):
    _salvar_json(ARQ_PAGAMENTOS, pagamentos)


# ------------------------------------------------------------------ config
def token_configurado():
    """True quando ha token do Mercado Pago no ambiente."""
    return bool(os.environ.get("MERCADO_PAGO_ACCESS_TOKEN", "").strip())


def modo_simulado():
    """True quando MERCADO_PAGO_SIMULADO=ok (teste, sem gastar nada)."""
    return os.environ.get("MERCADO_PAGO_SIMULADO", "").strip().lower() == "ok"


def _hoje():
    return datetime.now().strftime("%Y-%m-%d")


def _daqui_a_dias(dias):
    return (datetime.now() + timedelta(days=dias)).strftime("%Y-%m-%d")


# ------------------------------------------------------------------ assinatura
def assinatura_do_usuario(user_id):
    """Devolve a assinatura (ativa ou vencida) do usuario, ou None."""
    for a in _carregar_assinaturas():
        if a.get("user_id") == user_id:
            return a
    return None


def assinatura_ativa(user_id):
    """True somente quando ha plano pago e dentro do prazo de 30 dias.
    Pagamento pendente ou vencido = bloqueado."""
    assinatura = assinatura_do_usuario(user_id)
    if not assinatura or assinatura.get("status") != "ativo":
        return False
    vencimento = assinatura.get("vencimento", "")
    return bool(vencimento) and vencimento >= _hoje()


def contar_assinaturas_ativas():
    total = 0
    for a in _carregar_assinaturas():
        if a.get("status") == "ativo" and a.get("vencimento", "") >= _hoje():
            total += 1
    return total


def _liberar_assinatura(user_id, plano, pagamento_id):
    """Libera o plano por 30 dias a partir de hoje. Idempotente: se
    o mesmo pagamento ja liberou, nao duplica nem renova de novo."""
    assinaturas = _carregar_assinaturas()
    for a in assinaturas:
        if a.get("pagamento_id") == pagamento_id:
            return a  # ja liberado por este pagamento
    assinatura = {
        "user_id": user_id,
        "plano": plano,
        "status": "ativo",
        "inicio": _hoje(),
        "vencimento": _daqui_a_dias(DURACAO_DIAS),
        "pagamento_id": pagamento_id,
    }
    # Um usuario tem uma assinatura por vez: substitui a anterior.
    assinaturas = [a for a in assinaturas if a.get("user_id") != user_id]
    assinaturas.append(assinatura)
    _salvar_assinaturas(assinaturas)
    return assinatura


def _registrar_pagamento(pagamento_id, user_id, plano, valor, status,
                         mp_id=None):
    pagamentos = _carregar_pagamentos()
    for p in pagamentos:
        if p.get("pagamento_id") == pagamento_id:
            p["status"] = status
            _salvar_pagamentos(pagamentos)
            return p
    pagamento = {
        "pagamento_id": pagamento_id,
        "mp_id": mp_id,
        "user_id": user_id,
        "plano": plano,
        "valor": valor,
        "status": status,
        "criado_em": time.strftime("%Y-%m-%d %H:%M"),
    }
    pagamentos.append(pagamento)
    _salvar_pagamentos(pagamentos)
    return pagamento


def _buscar_pagamento(pagamento_id):
    for p in _carregar_pagamentos():
        if p.get("pagamento_id") == pagamento_id:
            return p
    return None


# ------------------------------------------------------------------ Mercado Pago
def _chamar_mp(metodo, caminho, corpo=None):
    """Chama a API do Mercado Pago. Devolve (status_http, json)."""
    token = os.environ.get("MERCADO_PAGO_ACCESS_TOKEN", "").strip()
    url = MP_API + caminho
    dados = json.dumps(corpo).encode("utf-8") if corpo is not None else None
    req = urllib.request.Request(url, data=dados, method=metodo)
    req.add_header("Authorization", "Bearer " + token)
    req.add_header("Content-Type", "application/json")
    if metodo == "POST":
        # Evita cobrar duas vezes se a requisicao for repetida.
        req.add_header("X-Idempotency-Key", str(uuid.uuid4()))
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8"))
        except Exception:
            return e.code, {"erro": "Mercado Pago devolveu erro HTTP %s" % e.code}
    except Exception as e:
        return 0, {"erro": "Nao consegui falar com o Mercado Pago: %s" % e}


def criar_pix(user_id, email, nome, plano):
    """Cria um pagamento Pix. Devolve (resultado, erro). Erro e uma
    mensagem em portugues ou None. Sem token configurado, devolve
    erro claro e NAO inventa Pix nem aprovacao."""
    plano_norm = (plano or "").strip().lower()
    if plano_norm not in PLANOS:
        return None, "Escolha um plano: Aluno, Professor ou Concurseiro."
    valor = PLANOS[plano_norm]["valor"]

    if modo_simulado():
        pagamento_id = "TESTE-" + uuid.uuid4().hex[:12]
        qr_falso = ("00020126580014BR.GOV.BCB.PIX0136teste-banco-de-provas"
                    "-brasil520400005303986540" + str(valor).replace(".", "")
                    + "5802BR5913BANCO DE PROVAS6008SAO PAULO62070503***6304TESTE")
        _registrar_pagamento(pagamento_id, user_id, plano_norm, valor,
                             "pending")
        return {
            "pagamento_id": pagamento_id,
            "plano": plano_norm,
            "plano_nome": PLANOS[plano_norm]["nome"],
            "valor": valor,
            "status": "pending",
            "qr_code": qr_falso,
            "qr_code_base64": base64.b64encode(
                b"PIX DE TESTE - nao pague nada").decode("ascii"),
            "teste": True,
        }, None

    if not token_configurado():
        return None, ("Pagamento ainda nao configurado: falta a chave "
                      "do Mercado Pago (MERCADO_PAGO_ACCESS_TOKEN) no "
                      "Render, em Environment. Sem ela, nenhum Pix e "
                      "gerado e nenhum pagamento e aprovado.")

    corpo = {
        "transaction_amount": valor,
        "description": "Banco de Provas Brasil - Plano %s (30 dias)"
                       % PLANOS[plano_norm]["nome"],
        "payment_method_id": "pix",
        "payer": {
            "email": email,
            "first_name": (nome or "Aluno").split(" ")[0],
        },
    }
    webhook_url = os.environ.get("MERCADO_PAGO_WEBHOOK_URL", "").strip()
    if webhook_url:
        corpo["notification_url"] = webhook_url
    status, resp = _chamar_mp("POST", "/v1/payments", corpo)
    if status not in (200, 201):
        detalhe = resp.get("message", "") if isinstance(resp, dict) else ""
        return None, ("O Mercado Pago nao aceitou o pagamento (%s). %s "
                      "Confira a chave no Render e tente de novo."
                      % (status, detalhe))
    dados_pix = (resp.get("point_of_interaction", {})
                 .get("transaction_data", {}))
    pagamento_id = str(resp.get("id", ""))
    if not pagamento_id or not dados_pix.get("qr_code"):
        return None, ("O Mercado Pago respondeu sem o QR Code do Pix. "
                      "Tente de novo em alguns minutos.")
    _registrar_pagamento(pagamento_id, user_id, plano_norm, valor,
                         resp.get("status", "pending"), mp_id=pagamento_id)
    return {
        "pagamento_id": pagamento_id,
        "plano": plano_norm,
        "plano_nome": PLANOS[plano_norm]["nome"],
        "valor": valor,
        "status": resp.get("status", "pending"),
        "qr_code": dados_pix.get("qr_code"),
        "qr_code_base64": dados_pix.get("qr_code_base64", ""),
        "teste": False,
    }, None


def consultar_pagamento_mp(pagamento_id):
    """Consulta o status de um pagamento no Mercado Pago.
    Devolve o status ('approved', 'pending', ...) ou None se nao
    conseguir consultar. No modo simulado, le o arquivo local."""
    if modo_simulado():
        pagamento = _buscar_pagamento(pagamento_id)
        return pagamento.get("status") if pagamento else None
    if not token_configurado():
        return None
    pagamento = _buscar_pagamento(pagamento_id)
    mp_id = (pagamento or {}).get("mp_id") or pagamento_id
    status, resp = _chamar_mp("GET", "/v1/payments/%s" % mp_id)
    if status != 200 or not isinstance(resp, dict):
        return None
    return resp.get("status")


def confirmar_pagamento(pagamento_id):
    """Confirma um pagamento e libera o plano, se aprovado.
    Devolve (assinatura, status). Se nao estiver aprovado, a
    assinatura continua bloqueada e assinatura e None."""
    pagamento = _buscar_pagamento(pagamento_id)
    if not pagamento:
        return None, "nao_encontrado"
    status = consultar_pagamento_mp(pagamento_id)
    if status == "approved":
        _registrar_pagamento(pagamento_id, pagamento["user_id"],
                             pagamento["plano"], pagamento["valor"],
                             "approved")
        assinatura = _liberar_assinatura(pagamento["user_id"],
                                          pagamento["plano"],
                                          pagamento_id)
        return assinatura, "approved"
    if status:
        _registrar_pagamento(pagamento_id, pagamento["user_id"],
                             pagamento["plano"], pagamento["valor"],
                             status)
        return None, status
    return None, pagamento.get("status", "pendente")


def simular_aprovacao(pagamento_id):
    """So no modo de teste: marca um Pix de teste como aprovado e
    libera o plano, como faria o webhook do Mercado Pago."""
    if not modo_simulado():
        return None, "O modo de teste nao esta ligado."
    pagamento = _buscar_pagamento(pagamento_id)
    if not pagamento:
        return None, "Pagamento nao encontrado."
    if not str(pagamento_id).startswith("TESTE-"):
        return None, "So pagamentos de teste podem ser aprovados aqui."
    _registrar_pagamento(pagamento_id, pagamento["user_id"],
                         pagamento["plano"], pagamento["valor"],
                         "approved")
    assinatura = _liberar_assinatura(pagamento["user_id"],
                                      pagamento["plano"], pagamento_id)
    return assinatura, "approved"
