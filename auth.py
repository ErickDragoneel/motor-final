"""Login e cadastro do Banco de Provas Brasil (v4, 08/12/2026).

SEM criar v5. Este modulo e propositalmente separado do app.py, para
nao tocar no codigo de geracao de provas.

Como funciona:
- Usuarios ficam num arquivo JSON local (usuarios.json), como o
  projeto ja fazia. A senha NUNCA fica em texto claro: fica um hash
  PBKDF2-HMAC-SHA256 com salt aleatorio por usuario.
- A sessao e um token assinado com HMAC-SHA256 (so stdlib, sem
  dependencia nova): base64url(payload) + "." + base64url(assinatura).
  O segredo vem da variavel de ambiente SECRET_KEY. Sem SECRET_KEY
  configurada, o servidor gera um segredo temporario a cada
  reinicio - funciona, mas todo mundo e deslogado quando o Render
  reinicia. No Render, defina SECRET_KEY em Environment.
- Historico de provas por conta fica em historico.json (uma linha
  por prova entregue, com nota e acertos). Redacoes pendentes de
  correcao ficam em redacoes.json. Redacoes ja corrigidas pela IA
  ficam em redacoes_corrigidas.json (data, tema, plano, nota e
  modelo). NAO ha corretor humano nem contratacao de corretores:
  a correcao de provas objetivas e automatica pelo gabarito e a
  correcao de redacao por foto e feita pela IA com visao (GPT-5).
  O arquivo corretores.json, da versao anterior, fica vazio e nao
  e mais usado por nenhum codigo. Nada disso e dado pessoal
  sensivel alem de nome e e-mail - e o dono do site e quem ve.

ADMINISTRADORES (2 logins principais):
- Erick (fundador) e Bita (o B-Tester, que da os feedbacks).
- Os dois sao criados automaticamente na primeira vez que o site
  sobe, A PARTIR DE VARIAVEIS DE AMBIENTE - nunca com e-mail ou
  senha escritos no codigo:
    ADMIN_EMAIL_ERICK, ADMIN_SENHA_ERICK
    ADMIN_EMAIL_BITA,  ADMIN_SENHA_BITA
- Se a variavel nao estiver definida, aquela conta de admin NAO e
  criada. O e-mail do Bita ainda nao foi informado: deixe
  ADMIN_EMAIL_BITA em branco no .env ate ele passar o e-mail, e
  cadastre o Bita pelo painel de admin depois (ou pelo .env).
- NUNCA escreva senha nenhuma neste arquivo, no .env.example ou
  no Git. A senha temporaria do admin e definida pelo proprio
  Erick/Bita no .env ou no Render (Environment) e deve ser trocada
  depois do primeiro login.
"""
import base64
import hashlib
import hmac
import json
import os
import secrets
import time
import uuid
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ARQ_USUARIOS = BASE_DIR / "usuarios.json"
ARQ_HISTORICO = BASE_DIR / "historico.json"
ARQ_REDACOES = BASE_DIR / "redacoes.json"
ARQ_REDACOES_CORRIGIDAS = BASE_DIR / "redacoes_corrigidas.json"
ARQ_FAMILIA = BASE_DIR / "familia.json"
# corretores.json (versao anterior, lista de corretores humanos)
# nao e mais usado: o corretor e uma IA, nao ha contratacao humana.

TOKEN_DURACAO_SEGUNDOS = 30 * 24 * 3600  # 30 dias


# ------------------------------------------------------------------ segredo
def _segredo():
    """Segredo para assinar os tokens. Vem de SECRET_KEY; sem ela,
    gera um segredo temporario (sessoes morrem ao reiniciar)."""
    segredo = os.environ.get("SECRET_KEY", "").strip()
    if segredo:
        return segredo.encode("utf-8")
    if not hasattr(_segredo, "_temporario"):
        _segredo._temporario = secrets.token_bytes(32)
    return _segredo._temporario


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


def _carregar_usuarios():
    return _carregar_json(ARQ_USUARIOS, [])


def _salvar_usuarios(usuarios):
    _salvar_json(ARQ_USUARIOS, usuarios)


# ------------------------------------------------------------------ senha
def _hash_senha(senha, salt=None):
    """PBKDF2-HMAC-SHA256, 200 mil iteracoes. Formato guardado:
    'pbkdf2$<salt hex>$<hash hex>'."""
    salt = salt or secrets.token_bytes(16)
    resumo = hashlib.pbkdf2_hmac(
        "sha256", senha.encode("utf-8"), salt, 200_000)
    return f"pbkdf2${salt.hex()}${resumo.hex()}"


def _confere_senha(senha, guardado):
    try:
        _, salt_hex, hash_hex = guardado.split("$")
        resumo = hashlib.pbkdf2_hmac(
            "sha256", senha.encode("utf-8"),
            bytes.fromhex(salt_hex), 200_000)
        return hmac.compare_digest(resumo.hex(), hash_hex)
    except (ValueError, AttributeError):
        return False


# ------------------------------------------------------------------ usuarios
def buscar_por_email(email):
    email = (email or "").strip().lower()
    for u in _carregar_usuarios():
        if u.get("email", "").lower() == email:
            return u
    return None


def buscar_por_id(user_id):
    for u in _carregar_usuarios():
        if u.get("id") == user_id:
            return u
    return None


def criar_usuario(nome, email, senha, papel="usuario"):
    """Cria um usuario comum. Devolve (usuario_publico, erro).
    O erro e uma mensagem em portugues ou None."""
    nome = (nome or "").strip()
    email = (email or "").strip().lower()
    if len(nome) < 2:
        return None, "Informe seu nome."
    if "@" not in email or "." not in email.split("@")[-1]:
        return None, "Informe um e-mail valido."
    if len(senha or "") < 6:
        return None, "A senha precisa ter pelo menos 6 caracteres."
    if buscar_por_email(email):
        return None, "Ja existe uma conta com esse e-mail. Faca login."
    usuario = {
        "id": uuid.uuid4().hex[:12],
        "nome": nome,
        "email": email,
        "senha_hash": _hash_senha(senha),
        "papel": papel,
        "criado_em": time.strftime("%Y-%m-%d %H:%M"),
    }
    usuarios = _carregar_usuarios()
    usuarios.append(usuario)
    _salvar_usuarios(usuarios)
    return _publico(usuario), None


def _publico(usuario):
    """O que o navegador pode ver de um usuario (nunca a senha)."""
    return {
        "id": usuario["id"],
        "nome": usuario["nome"],
        "email": usuario["email"],
        "papel": usuario["papel"],
    }


def autenticar(email, senha):
    """Login: devolve (usuario_publico, erro)."""
    usuario = buscar_por_email(email)
    if not usuario or not _confere_senha(senha or "",
                                         usuario.get("senha_hash", "")):
        return None, "E-mail ou senha incorretos."
    return _publico(usuario), None


# ------------------------------------------------------------------ token
def _b64(dados: bytes) -> str:
    return base64.urlsafe_b64encode(dados).rstrip(b"=").decode("ascii")


def _b64_dec(texto: str) -> bytes:
    return base64.urlsafe_b64decode(texto + "=" * (-len(texto) % 4))


def gerar_token(usuario):
    """Token assinado: payload 'id|expiracao' + assinatura HMAC."""
    expira = int(time.time()) + TOKEN_DURACAO_SEGUNDOS
    payload = f"{usuario['id']}|{expira}".encode("utf-8")
    assinatura = hmac.new(_segredo(), payload, hashlib.sha256).digest()
    return _b64(payload) + "." + _b64(assinatura)


def verificar_token(token):
    """Devolve o usuario publico do token, ou None se invalido."""
    try:
        payload_b64, assinatura_b64 = (token or "").split(".")
        payload = _b64_dec(payload_b64)
        assinatura = _b64_dec(assinatura_b64)
        esperado = hmac.new(_segredo(), payload, hashlib.sha256).digest()
        if not hmac.compare_digest(assinatura, esperado):
            return None
        user_id, expira = payload.decode("utf-8").split("|")
        if int(expira) < int(time.time()):
            return None
        usuario = buscar_por_id(user_id)
        return _publico(usuario) if usuario else None
    except (ValueError, AttributeError, UnicodeDecodeError):
        return None


# ------------------------------------------------------------------ admins
def bootstrap_admins():
    """Cria as contas de admin do Erick e do Bita a partir do .env,
    na primeira vez que o site sobe. Se o e-mail ou a senha nao
    estiverem no ambiente, a conta NAO e criada (e nada e inventado).
    Devolve a lista de e-mails de admin que foram criados agora."""
    criados = []
    for sufixo, nome in (("ERICK", "Erick"),
                         ("BITA", "Bita")):
        email = os.environ.get(f"ADMIN_EMAIL_{sufixo}", "").strip().lower()
        senha = os.environ.get(f"ADMIN_SENHA_{sufixo}", "")
        if not email or not senha:
            continue
        if buscar_por_email(email):
            continue
        _usuario, erro = criar_usuario(nome, email, senha, papel="admin")
        if not erro:
            criados.append(email)
    return criados


# ------------------------------------------------------------------ historico
def registrar_historico(user_id, titulo, total, acertos, nota,
                        redacao_tema=None):
    """Salva o resultado de uma prova entregue, na conta do usuario.
    Devolve o registro salvo (ou None se nao houver usuario)."""
    if not user_id:
        return None
    registro = {
        "id": uuid.uuid4().hex[:8],
        "user_id": user_id,
        "titulo": titulo,
        "total": total,
        "acertos": acertos,
        "erros": total - acertos,
        "nota": nota,
        "redacao_tema": redacao_tema,
        "data": time.strftime("%Y-%m-%d %H:%M"),
    }
    historico = _carregar_json(ARQ_HISTORICO, [])
    historico.append(registro)
    _salvar_json(ARQ_HISTORICO, historico)
    return registro


def listar_historico(user_id, limite=50):
    historico = _carregar_json(ARQ_HISTORICO, [])
    do_usuario = [h for h in historico if h.get("user_id") == user_id]
    return list(reversed(do_usuario))[:limite]


def contar_provas():
    """Quantas provas ja foram entregues (todas as contas)."""
    return len(_carregar_json(ARQ_HISTORICO, []))


# ------------------------------------------------------------------ redacoes
def registrar_redacao_pendente(user_id, nome_usuario, tema, titulo_prova):
    """Quando um aluno logado entrega uma prova que tinha redacao,
    a redacao entra na fila de pendentes do painel de admin.
    Ela fica pendente porque a IA ainda nao a corrigiu: a redacao
    so e corrigida quando o aluno envia a foto da folha em
    /corrigir_redacao. NAO ha corretor humano para pegar a fila."""
    if not user_id or not tema:
        return None
    registro = {
        "id": uuid.uuid4().hex[:8],
        "user_id": user_id,
        "nome": nome_usuario,
        "tema": tema,
        "titulo_prova": titulo_prova,
        "status": "pendente",
        "motivo": ("Aguardando o envio da foto da redacao para a IA "
                   "corrigir. Nao ha corretor humano."),
        "data": time.strftime("%Y-%m-%d %H:%M"),
    }
    redacoes = _carregar_json(ARQ_REDACOES, [])
    redacoes.append(registro)
    _salvar_json(ARQ_REDACOES, redacoes)
    return registro


def listar_redacoes_pendentes():
    redacoes = _carregar_json(ARQ_REDACOES, [])
    return [r for r in redacoes if r.get("status") == "pendente"]


# ------------------------------------------------------------------ corretor por IA
# NAO ha corretor humano: a correcao e feita por IA.
# - Provas objetivas: correcao automatica pelo gabarito, sem custo extra.
# - Redacao por foto: IA com visao (GPT-5, ~US$ 0,019/redacao), com
#   limite mensal por plano (Aluno 4, Professor 10, Concurseiro 4)
#   e teto diario global sem login. Cada redacao corrigida pela IA
#   fica registrada em redacoes_corrigidas.json, para o painel de
#   admin mostrar quantas ja foram corrigidas neste mes.
REDACAO_CUSTO_USD = 0.019
REDACAO_LIMITES_MENSAIS = {"aluno": 4, "professor": 10, "concurseiro": 4}


def registrar_redacao_corrigida_pela_ia(user_id, tema, plano, nota,
                                        modelo="gpt-5"):
    """Registra uma redacao corrigida pela IA (depois de /corrigir_redacao
    devolver a nota). Devolve o registro salvo."""
    registro = {
        "id": uuid.uuid4().hex[:8],
        "user_id": user_id,
        "tema": (tema or "").strip()[:120] or "Redacao",
        "plano": (plano or "aluno").strip().lower(),
        "nota": nota,
        "modelo": modelo,
        "corrigido_por": "IA (GPT-5 com visao)",
        "custo_estimado_usd": REDACAO_CUSTO_USD,
        "mes": time.strftime("%Y-%m"),
        "data": time.strftime("%Y-%m-%d %H:%M"),
    }
    corrigidas = _carregar_json(ARQ_REDACOES_CORRIGIDAS, [])
    corrigidas.append(registro)
    _salvar_json(ARQ_REDACOES_CORRIGIDAS, corrigidas)
    return registro


def contar_redacoes_corrigidas_mes(mes=None):
    """Quantas redacoes a IA ja corrigiu neste mes (ou no mes dado).
    Sem dados registrados, devolve 0."""
    mes = mes or time.strftime("%Y-%m")
    corrigidas = _carregar_json(ARQ_REDACOES_CORRIGIDAS, [])
    return len([r for r in corrigidas if r.get("mes") == mes])


def resumo_corretor_ia():
    """Dados do bloco 'Corretor por IA' do painel de admin."""
    corrigidas_mes = contar_redacoes_corrigidas_mes()
    return {
        "tipo": "IA (sem corretor humano)",
        "modelo_redacao": os.getenv("REDACAO_MODEL", "gpt-5"),
        "custo_estimado_usd_por_redacao": REDACAO_CUSTO_USD,
        "custo_estimado_mes_usd": round(corrigidas_mes * REDACAO_CUSTO_USD, 3),
        "limites_mensais": dict(REDACAO_LIMITES_MENSAIS),
        "limite_diario_sem_login": int(os.getenv("REDACAO_LIMITE_DIA", "20")),
        "corrigidas_mes": corrigidas_mes,
        "corrigidas_total": len(_carregar_json(ARQ_REDACOES_CORRIGIDAS, [])),
        "chave_configurada": bool(os.getenv("OPENAI_API_KEY", "").strip()),
        "provas_objetivas": ("Correcao automatica pelo gabarito, "
                             "sem custo extra."),
    }


# ------------------------------------------------------------------ familia
# FAMILIA - ACESSO GRATUITO (v4, 08/12/2026, SEM criar v5):
# Tirando o login do Erick (admin, que ja e gratuito), o Erick
# libera a familia dele para usar sem precisar pagar, mesmo depois
# que a beta acabar em 16/12/2026. O admin cadastra o e-mail da
# pessoa no painel (/admin) e ela passa a ter acesso completo sem
# assinar plano: gerar prova, responder no site e corrigir por
# foto. A lista fica em familia.json (JSON local, como o
# historico.json). Nao e plano pago nem assinatura: e um extra,
# separado dos planos, e o admin pode remover quem quiser.
def listar_familia():
    """Lista de familiares com acesso gratuito (e-mail + nome)."""
    return _carregar_json(ARQ_FAMILIA, [])


def _salvar_familia(familia):
    _salvar_json(ARQ_FAMILIA, familia)


def eh_familia(email):
    """True quando o e-mail esta na lista da familia."""
    email = (email or "").strip().lower()
    if not email:
        return False
    return any(f.get("email", "").lower() == email
               for f in listar_familia())


def eh_familia_por_id(user_id):
    """True quando a conta (pelo id) esta na lista da familia."""
    usuario = buscar_por_id(user_id)
    if not usuario:
        return False
    return eh_familia(usuario.get("email", ""))


def tem_acesso_gratuito(usuario):
    """True quando o usuario nao precisa pagar: admin (Erick e
    Bita) ou familia cadastrada pelo Erick no painel."""
    if not usuario:
        return False
    if usuario.get("papel") == "admin":
        return True
    return eh_familia(usuario.get("email", ""))


def adicionar_familia(email, nome=""):
    """Cadastra um familiar com acesso gratuito. Devolve
    (registro, erro). O erro e uma mensagem em portugues ou None.
    A pessoa precisa ja ter conta no site (cadastro normal): o
    e-mail da lista tem de ser o mesmo e-mail da conta dela."""
    email = (email or "").strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        return None, "Informe um e-mail valido."
    if eh_familia(email):
        return None, "Esse e-mail ja esta na lista da familia."
    registro = {
        "email": email,
        "nome": (nome or "").strip(),
        "adicionado_em": time.strftime("%Y-%m-%d %H:%M"),
    }
    familia = listar_familia()
    familia.append(registro)
    _salvar_familia(familia)
    return registro, None


def remover_familia(email):
    """Tira um e-mail da lista da familia. Devolve True quando
    removeu alguem, False quando o e-mail nao estava na lista."""
    email = (email or "").strip().lower()
    familia = listar_familia()
    nova = [f for f in familia if f.get("email", "").lower() != email]
    if len(nova) == len(familia):
        return False
    _salvar_familia(nova)
    return True
