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
import calendar
import hashlib
import hmac
import json
import os
import secrets
import time
import uuid
from datetime import date as _date
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ARQ_USUARIOS = BASE_DIR / "usuarios.json"
ARQ_HISTORICO = BASE_DIR / "historico.json"
ARQ_REDACOES = BASE_DIR / "redacoes.json"
ARQ_REDACOES_CORRIGIDAS = BASE_DIR / "redacoes_corrigidas.json"
ARQ_FAMILIA = BASE_DIR / "familia.json"
ARQ_TESTADORES = BASE_DIR / "testadores.json"
ARQ_ESCOLAS = BASE_DIR / "escolas.json"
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
        # Codigo da escola/cursinho vinculado a conta (vazio quando
        # a conta nao veio de nenhum pacote de escola).
        "codigo_escola": usuario.get("codigo_escola", ""),
        "tipo_escola": usuario.get("tipo_escola", ""),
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
    Bita), familia cadastrada pelo Erick no painel (sem prazo) ou
    testador beta/parceiro com a validade ainda vigente (ver
    eh_testador). Testador vencido volta a precisar de assinatura."""
    if not usuario:
        return False
    if usuario.get("papel") == "admin":
        return True
    if eh_familia(usuario.get("email", "")):
        return True
    return eh_testador(usuario.get("email", ""))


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

# ------------------------------------------------------------------ testadores
# TESTADORES BETA / PARCEIROS - ACESSO GRATUITO COM PRAZO (v4, 10/12/2026,
# SEM criar v5):
# Lista SEPARADA da familia. A familia e so para a familia do Erick
# (mae, irmao...) e nao tem prazo. Os testadores sao os professores
# da escola estadual da mae dele (e outros parceiros) que ajudaram
# no beta e ganharam 2 meses gratis: eles entram aqui, com INICIO e
# FIM configuraveis, e nao na familia.
# A validade NAO comeca na data do cadastro: o INICIO padrao e
# 16/02/2027 (quando comeca o periodo letivo - a data exata ainda
# nao e certa, por isso o Erick pode mudar no painel) e o FIM e
# inicio + meses (padrao 2 meses: 16/02/2027 a 16/04/2027). O
# acesso so vale DENTRO desse intervalo: antes do inicio, negado;
# depois do fim, negado - e quem tenta acessar depois do fim nao
# ve uma tela de bloqueio: o portao pos-beta em app.py devolve
# exige_assinatura (redirect /planos) com a mensagem "Seu periodo
# gratuito terminou - faca a assinatura para continuar". A lista
# fica em testadores.json (JSON local, como familia.json). Cada
# registro tem: email, nome, criado_em (so a data do cadastro,
# para controle - NAO e o inicio da validade), inicio e valido_ate
# (AAAA-MM-DD, inclusive nos dois extremos).
INICIO_PADRAO_TESTADOR = _date(2027, 2, 16)
def _inicio_testador(registro):
    """Data de inicio da validade. Registros antigos (sem 'inicio')
    usam o inicio padrao (16/02/2027)."""
    try:
        return _date.fromisoformat(
            (registro or {}).get("inicio") or
            INICIO_PADRAO_TESTADOR.isoformat())
    except ValueError:
        return INICIO_PADRAO_TESTADOR


def _fim_testador(registro):
    """Data de fim da validade (valido_ate). Sem data valida,
    considera vencido (retorna uma data no passado)."""
    try:
        return _date.fromisoformat((registro or {}).get("valido_ate", ""))
    except ValueError:
        return _date(2000, 1, 1)


def _status_testador(registro, hoje=None):
    """'Ativo' (dentro do intervalo), 'Ainda não começou' (antes
    do inicio) ou 'Vencido' (depois do fim)."""
    hoje = hoje or _hoje_escola()
    if hoje < _inicio_testador(registro):
        return "Ainda não começou"
    if hoje > _fim_testador(registro):
        return "Vencido"
    return "Ativo"


def listar_testadores():
    """Testadores com a validade calculada: cada registro devolve
    tambem 'inicio', 'vigente' (True/False) e 'status' ('Ativo',
    'Ainda não começou' ou 'Vencido'). Os campos guardados em
    testadores.json nao sao alterados."""
    hoje = _hoje_escola()
    saida = []
    for t in _carregar_json(ARQ_TESTADORES, []):
        registro = dict(t)
        registro["inicio"] = _inicio_testador(registro).isoformat()
        registro["vigente"] = _testador_vigente(registro, hoje)
        registro["status"] = _status_testador(registro, hoje)
        saida.append(registro)
    return saida


def _salvar_testadores(testadores):
    _salvar_json(ARQ_TESTADORES, testadores)


def _testador_vigente(registro, hoje=None):
    """True quando a data de hoje esta DENTRO do intervalo de
    validade: inicio <= hoje <= valido_ate (os dois extremos
    valem). Antes do inicio ou depois do fim, False."""
    hoje = hoje or _hoje_escola()
    return (_inicio_testador(registro) <= hoje
            <= _fim_testador(registro))


def testador_expirado(email):
    """True quando o e-mail esta na lista e a validade JA passou
    (hoje > valido_ate). E o que o portao usa para mostrar a
    mensagem 'Seu periodo gratuito terminou - faca a assinatura'."""
    registro = buscar_testador(email)
    if not registro:
        return False
    return _hoje_escola() > _fim_testador(registro)


def testador_ainda_nao_comecou(email):
    """True quando o e-mail esta na lista mas o periodo ainda nao
    comecou (hoje < inicio)."""
    registro = buscar_testador(email)
    if not registro:
        return False
    return _hoje_escola() < _inicio_testador(registro)


def buscar_testador(email):
    """Devolve o registro do testador pelo e-mail, ou None."""
    email = (email or "").strip().lower()
    for t in _carregar_json(ARQ_TESTADORES, []):
        if t.get("email", "").lower() == email:
            return t
    return None


def eh_testador(email):
    """True quando o e-mail esta na lista de testadores E hoje
    esta dentro do intervalo de validade (inicio <= hoje <=
    valido_ate). Antes do inicio ou depois do fim, False."""
    email = (email or "").strip().lower()
    if not email:
        return False
    registro = buscar_testador(email)
    return bool(registro) and _testador_vigente(registro)


def eh_testador_por_id(user_id):
    """True quando a conta (pelo id) e de um testador vigente."""
    usuario = buscar_por_id(user_id)
    if not usuario:
        return False
    return eh_testador(usuario.get("email", ""))


def adicionar_testador(email, nome="", meses=2, inicio=None,
                       valido_ate=None):
    """Cadastra um testador beta/parceiro com acesso gratuito por
    prazo. Devolve (registro, erro). O erro e uma mensagem em
    portugues ou None.
    - inicio: data 'AAAA-MM-DD' do comeco do periodo. Padrao
      16/02/2027 (inicio do periodo letivo). A data do cadastro
      NAO e o inicio: o periodo so comeca na data de inicio.
    - meses: 1, 2 ou 3 (padrao 2). O fim e inicio + meses (ex.:
      16/02/2027 + 2 meses = 16/04/2027).
    - valido_ate: data 'AAAA-MM-DD' do fim, digitada no painel.
      Quando informada, ela vale (e os meses sao ignorados).
    A pessoa precisa ja ter conta no site (cadastro normal): o
    e-mail da lista tem de ser o mesmo e-mail da conta dela."""
    email = (email or "").strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        return None, "Informe um e-mail valido."
    if buscar_testador(email):
        return None, "Esse e-mail ja esta na lista de testadores."
    if inicio:
        try:
            inicio_data = _date.fromisoformat(str(inicio).strip())
        except ValueError:
            return None, "Data de inicio invalida (use AAAA-MM-DD)."
    else:
        inicio_data = INICIO_PADRAO_TESTADOR
    if valido_ate:
        try:
            fim = _date.fromisoformat(str(valido_ate).strip())
        except ValueError:
            return None, "Data de validade invalida (use AAAA-MM-DD)."
        meses_guardado = None
    else:
        try:
            meses = int(meses)
        except (TypeError, ValueError):
            return None, "Escolha 1, 2 ou 3 meses de acesso gratuito."
        if meses < 1 or meses > 12:
            return None, "Escolha de 1 a 12 meses de acesso gratuito."
        fim = _somar_meses(inicio_data, meses)
        meses_guardado = meses
    if fim < inicio_data:
        return None, ("A data de fim nao pode ser antes da data de "
                      "inicio.")
    registro = {
        "email": email,
        "nome": (nome or "").strip(),
        "criado_em": _hoje_escola().isoformat(),
        "inicio": inicio_data.isoformat(),
        "valido_ate": fim.isoformat(),
        "meses": meses_guardado,
    }
    testadores = _carregar_json(ARQ_TESTADORES, [])
    testadores.append(registro)
    _salvar_testadores(testadores)
    hoje = _hoje_escola()
    return dict(registro,
                vigente=_testador_vigente(registro, hoje),
                status=_status_testador(registro, hoje)), None


def editar_testador(email, inicio=None, valido_ate=None, meses=None):
    """Muda as datas de um testador que ja esta na lista (o painel
    usa para corrigir o inicio/fim). Devolve (registro, erro).
    - inicio: nova data de inicio (AAAA-MM-DD) ou None (mantem).
    - valido_ate: nova data de fim (AAAA-MM-DD) ou None.
    - meses: novo prazo em meses; quando informado (e sem
      valido_ate), o fim e recalculado como inicio + meses.
    O fim nunca pode ficar antes do inicio."""
    registro = buscar_testador(email)
    if not registro:
        return None, "Esse e-mail nao esta na lista de testadores."
    inicio_data = _inicio_testador(registro)
    fim = _fim_testador(registro)
    if inicio:
        try:
            inicio_data = _date.fromisoformat(str(inicio).strip())
        except ValueError:
            return None, "Data de inicio invalida (use AAAA-MM-DD)."
    if valido_ate:
        try:
            fim = _date.fromisoformat(str(valido_ate).strip())
        except ValueError:
            return None, "Data de validade invalida (use AAAA-MM-DD)."
    elif meses is not None:
        try:
            meses = int(meses)
        except (TypeError, ValueError):
            return None, "Escolha 1, 2 ou 3 meses de acesso gratuito."
        if meses < 1 or meses > 12:
            return None, "Escolha de 1 a 12 meses de acesso gratuito."
        fim = _somar_meses(inicio_data, meses)
    if fim < inicio_data:
        return None, ("A data de fim nao pode ser antes da data de "
                      "inicio.")
    testadores = _carregar_json(ARQ_TESTADORES, [])
    atualizado = None
    for t in testadores:
        if t.get("email", "").lower() == (email or "").strip().lower():
            t["inicio"] = inicio_data.isoformat()
            t["valido_ate"] = fim.isoformat()
            if meses is not None and not valido_ate:
                t["meses"] = meses
            atualizado = t
    _salvar_testadores(testadores)
    hoje = _hoje_escola()
    return dict(atualizado,
                vigente=_testador_vigente(atualizado, hoje),
                status=_status_testador(atualizado, hoje)), None


def remover_testador(email):
    """Tira um e-mail da lista de testadores. Devolve True quando
    removeu alguem, False quando o e-mail nao estava na lista."""
    email = (email or "").strip().lower()
    testadores = _carregar_json(ARQ_TESTADORES, [])
    nova = [t for t in testadores
            if t.get("email", "").lower() != email]
    if len(nova) == len(testadores):
        return False
    _salvar_testadores(nova)
    return True

# ------------------------------------------------------------------ escolas
# ESCOLAS E CURSINHOS - CODIGO POR ESCOLA (v4, 10/12/2026, SEM criar v5):
# O mesmo padrao da familia (lista em JSON local, cadastro pelo
# painel de admin, sem senha de ninguem no painel), mas com pacote
# fechado: a escola/cursinho paga um valor fechado pelo pacote e
# os professores e alunos dela entram sem pagar individualmente,
# usando um CODIGO (ex.: SERMAIS-2027) e o proprio e-mail.
#
# Como funciona, em 3 passos:
# 1. O Erick cria o codigo no painel (/admin): nome da escola,
#    tipo (escola/cursinho), pacote (Pequeno/Medio/Grande) e prazo
#    (3, 6 ou 12 meses). Os limites (max. professores, max. alunos,
#    max. turmas, redacoes/mes) ja vem preenchidos do pacote, e o
#    Erick pode ajustar se a escola negociar diferente. A validade
#    e calculada sozinha: fim = inicio + prazo.
# 2. A escola manda a lista de e-mails. O Erick cola a lista no
#    painel (um e-mail por linha, com o tipo de cada um: professor
#    ou aluno) e esses e-mails ficam LIBERADOS naquele codigo.
# 3. Cada professor/aluno cria a PROPRIA conta no /cadastro, com a
#    PROPRIA senha, digitando o codigo da escola. A conta so e
#    criada se o e-mail estiver na lista liberada daquele codigo
#    e ainda houver vaga no limite do pacote. O Erick NUNCA cria
#    senha para ninguem e NUNCA ve senha de ninguem no painel.
#
# Depois da beta (a partir de 17/12/2026), quem entrou pelo codigo
# usa o site sem pagar, enquanto o pacote estiver dentro do prazo
# e o e-mail continuar na lista: se o pacote vencer, se o Erick
# desativar o codigo ou se o e-mail for removido da lista, o
# acesso e bloqueado e a pessoa volta a precisar de assinatura
# (o portao pos-beta em app.py confere isso a cada acesso).
# Os dados ficam em escolas.json (JSON local, como familia.json).
# Precos dos pacotes e limites padrao: ver o documento
# pacotes-escola-cursinho.md (08/12/2026). Nenhum dado de escola
# foi inventado aqui: os limites abaixo sao os da tabela.
PACOTES_PADRAO = {
    # (tipo, pacote): limites incluidos no pacote.
    ("escola", "Pequeno"): {"max_professores": 10, "max_alunos": 150,
                            "max_turmas": 6, "redacoes_mes": 150},
    ("escola", "Médio"): {"max_professores": 20, "max_alunos": 400,
                          "max_turmas": 16, "redacoes_mes": 400},
    ("escola", "Grande"): {"max_professores": 40, "max_alunos": 900,
                           "max_turmas": 36, "redacoes_mes": 900},
    ("cursinho", "Pequeno"): {"max_professores": 8, "max_alunos": 120,
                              "max_turmas": 4, "redacoes_mes": 240},
    ("cursinho", "Médio"): {"max_professores": 15, "max_alunos": 300,
                            "max_turmas": 10, "redacoes_mes": 600},
    ("cursinho", "Grande"): {"max_professores": 25, "max_alunos": 600,
                             "max_turmas": 20, "redacoes_mes": 1200},
}
TIPOS_ESCOLA = ("escola", "cursinho")
PACOTES_ESCOLA = ("Pequeno", "Médio", "Grande")
PRAZOS_MESES = (3, 6, 12)
TIPOS_PESSOA = ("professor", "aluno")


def _hoje_escola():
    """Data de hoje. So para TESTE: BETA_HOJE=AAAA-MM-DD simula
    outra data (o mesmo gancho do bloqueio pos-beta em app.py).
    Sem essa variavel, vale a data de verdade."""
    teste = os.getenv("BETA_HOJE", "").strip()
    if teste:
        try:
            return _date.fromisoformat(teste)
        except ValueError:
            pass
    return _date.today()


def _somar_meses(data, meses):
    """Soma meses a uma data (ex.: 10/12/2026 + 6 meses =
    10/06/2027). Se o dia nao existir no mes de destino (ex.: 31
    de janeiro + 1 mes), usa o ultimo dia do mes."""
    mes = data.month - 1 + meses
    ano = data.year + mes // 12
    mes = mes % 12 + 1
    dia = min(data.day, calendar.monthrange(ano, mes)[1])
    return _date(ano, mes, dia)


def listar_escolas():
    """Todas as escolas/cursinhos com codigo criado."""
    return _carregar_json(ARQ_ESCOLAS, [])


def _salvar_escolas(escolas):
    _salvar_json(ARQ_ESCOLAS, escolas)


def _normalizar_codigo(codigo):
    """Codigo em maiusculas, sem espacos. So letras, numeros e
    hifen, de 3 a 30 caracteres (ex.: SERMAIS-2027)."""
    codigo = (codigo or "").strip().upper()
    if not codigo:
        return "", "Informe o codigo da escola (ex.: SERMAIS-2027)."
    if len(codigo) < 3 or len(codigo) > 30:
        return "", "O codigo precisa ter de 3 a 30 caracteres."
    if not all(c.isalnum() or c == "-" for c in codigo):
        return "", ("O codigo so pode ter letras, numeros e hifen "
                    "(ex.: SERMAIS-2027).")
    return codigo, None


def _normalizar_tipo(tipo):
    tipo = (tipo or "").strip().lower()
    return tipo if tipo in TIPOS_ESCOLA else ""


def _normalizar_pacote(pacote):
    pacote = (pacote or "").strip()
    # Aceita "medio"/"Medio" sem acento, mas guarda "Médio".
    if pacote.lower().replace("é", "e") == "medio":
        return "Médio"
    if pacote in PACOTES_ESCOLA:
        return pacote
    return ""


def buscar_escola(codigo):
    """Devolve o registro da escola pelo codigo, ou None."""
    codigo, _erro = _normalizar_codigo(codigo)
    if not codigo:
        return None
    for e in listar_escolas():
        if e.get("codigo", "").upper() == codigo:
            return e
    return None


def criar_escola(nome, tipo, pacote, prazo_meses, limites=None):
    """Cria o codigo de uma escola/cursinho. Devolve
    (registro, erro). O erro e uma mensagem em portugues ou None.
    Os limites (max. professores/alunos/turmas, redacoes/mes) ja
    vem do pacote; `limites` (dicionario) so ajusta algum deles,
    quando a escola negociar diferente."""
    nome = (nome or "").strip()
    if len(nome) < 2:
        return None, "Informe o nome da escola ou do cursinho."
    tipo = _normalizar_tipo(tipo)
    if not tipo:
        return None, "Tipo invalido: escolha escola ou cursinho."
    pacote = _normalizar_pacote(pacote)
    if not pacote:
        return None, "Pacote invalido: escolha Pequeno, Médio ou Grande."
    try:
        prazo_meses = int(prazo_meses)
    except (TypeError, ValueError):
        return None, "Prazo invalido: escolha 3, 6 ou 12 meses."
    if prazo_meses not in PRAZOS_MESES:
        return None, "Prazo invalido: escolha 3, 6 ou 12 meses."
    # O codigo e criado a partir do nome, se o Erick nao digitar
    # um: ex.: "Colégio Ser Mais" -> "SERMAIS-2027". O Erick pode
    # digitar o codigo que quiser no painel.
    codigo = _gerar_codigo_sugerido(nome)
    if buscar_escola(codigo):
        return None, (f"Ja existe uma escola com o codigo {codigo}. "
                      "Escolha outro codigo.")
    limites_padrao = dict(PACOTES_PADRAO[(tipo, pacote)])
    if limites:
        for chave in ("max_professores", "max_alunos", "max_turmas",
                      "redacoes_mes"):
            if chave in limites and limites[chave] is not None:
                try:
                    limites_padrao[chave] = max(0, int(limites[chave]))
                except (TypeError, ValueError):
                    pass
    hoje = _hoje_escola()
    registro = {
        "codigo": codigo,
        "nome": nome,
        "tipo": tipo,
        "pacote": pacote,
        "prazo_meses": prazo_meses,
        "inicio": hoje.isoformat(),
        "fim": _somar_meses(hoje, prazo_meses).isoformat(),
        "max_professores": limites_padrao["max_professores"],
        "max_alunos": limites_padrao["max_alunos"],
        "max_turmas": limites_padrao["max_turmas"],
        "redacoes_mes": limites_padrao["redacoes_mes"],
        "ativo": True,
        "criado_em": time.strftime("%Y-%m-%d %H:%M"),
        "emails": [],
    }
    escolas = listar_escolas()
    escolas.append(registro)
    _salvar_escolas(escolas)
    return registro, None


def _gerar_codigo_sugerido(nome):
    """Codigo sugerido a partir do nome: tira acentos e espacos,
    fica so com letras e numeros, e acrescenta o ano.
    Ex.: 'Colégio Ser Mais' -> 'SERMAIS-2027'."""
    import unicodedata
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFD", nome or "")
        if unicodedata.category(c) != "Mn")
    letras = "".join(c for c in sem_acento if c.isalnum()).upper()
    # Sem o "COLEGIO" no inicio, para o codigo ficar curto.
    for prefixo in ("COLEGIO", "ESCOLA", "CURSINHO", "CURSO"):
        if letras.startswith(prefixo):
            letras = letras[len(prefixo):]
            break
    letras = letras[:20] or "ESCOLA"
    return f"{letras}-{_hoje_escola().year}"


def criar_escola_com_codigo(nome, tipo, pacote, prazo_meses, codigo,
                            limites=None):
    """Igual a criar_escola, mas com o codigo digitado pelo Erick
    no painel (em vez do codigo sugerido pelo nome)."""
    nome = (nome or "").strip()
    if len(nome) < 2:
        return None, "Informe o nome da escola ou do cursinho."
    tipo = _normalizar_tipo(tipo)
    if not tipo:
        return None, "Tipo invalido: escolha escola ou cursinho."
    pacote = _normalizar_pacote(pacote)
    if not pacote:
        return None, "Pacote invalido: escolha Pequeno, Médio ou Grande."
    try:
        prazo_meses = int(prazo_meses)
    except (TypeError, ValueError):
        return None, "Prazo invalido: escolha 3, 6 ou 12 meses."
    if prazo_meses not in PRAZOS_MESES:
        return None, "Prazo invalido: escolha 3, 6 ou 12 meses."
    codigo, erro_codigo = _normalizar_codigo(codigo)
    if erro_codigo:
        return None, erro_codigo
    if buscar_escola(codigo):
        return None, (f"Ja existe uma escola com o codigo {codigo}. "
                      "Escolha outro codigo.")
    limites_padrao = dict(PACOTES_PADRAO[(tipo, pacote)])
    if limites:
        for chave in ("max_professores", "max_alunos", "max_turmas",
                      "redacoes_mes"):
            if chave in limites and limites[chave] is not None:
                try:
                    limites_padrao[chave] = max(0, int(limites[chave]))
                except (TypeError, ValueError):
                    pass
    hoje = _hoje_escola()
    registro = {
        "codigo": codigo,
        "nome": nome,
        "tipo": tipo,
        "pacote": pacote,
        "prazo_meses": prazo_meses,
        "inicio": hoje.isoformat(),
        "fim": _somar_meses(hoje, prazo_meses).isoformat(),
        "max_professores": limites_padrao["max_professores"],
        "max_alunos": limites_padrao["max_alunos"],
        "max_turmas": limites_padrao["max_turmas"],
        "redacoes_mes": limites_padrao["redacoes_mes"],
        "ativo": True,
        "criado_em": time.strftime("%Y-%m-%d %H:%M"),
        "emails": [],
    }
    escolas = listar_escolas()
    escolas.append(registro)
    _salvar_escolas(escolas)
    return registro, None


def _mudar_ativo_escola(codigo, ativo):
    """Ativa ou desativa um codigo. Desativar bloqueia o acesso de
    todo mundo daquela escola (o portao pos-beta confere isso).
    Devolve (registro, erro)."""
    escola = buscar_escola(codigo)
    if not escola:
        return None, "Codigo nao encontrado."
    escolas = listar_escolas()
    for e in escolas:
        if e.get("codigo", "").upper() == escola["codigo"]:
            e["ativo"] = bool(ativo)
            escola = e
    _salvar_escolas(escolas)
    return escola, None


def desativar_escola(codigo):
    return _mudar_ativo_escola(codigo, False)


def ativar_escola(codigo):
    return _mudar_ativo_escola(codigo, True)


def escola_vigente(escola, hoje=None):
    """True quando o codigo esta ativo E dentro do prazo.
    O prazo vale ate a data de fim, inclusive."""
    if not escola or not escola.get("ativo"):
        return False
    hoje = hoje or _hoje_escola()
    fim = escola.get("fim", "")
    try:
        return _date.fromisoformat(fim) >= hoje
    except ValueError:
        return False


def _email_valido(email):
    email = (email or "").strip().lower()
    return "@" in email and "." in email.split("@")[-1]


def _parse_linha_email(linha, tipo_padrao):
    """Uma linha da lista colada pelo Erick: 'email' ou
    'email,tipo' ou 'email;tipo', onde tipo e professor ou aluno.
    Sem tipo na linha, vale o tipo padrao da lista. Devolve
    (email, tipo, erro)."""
    partes = [p.strip() for p in
              (linha or "").replace(";", ",").split(",") if p.strip()]
    if not partes:
        return None, None, "linha vazia"
    email = partes[0].lower()
    if not _email_valido(email):
        return None, None, f"e-mail invalido: {partes[0]}"
    tipo = tipo_padrao
    if len(partes) > 1:
        tipo = partes[1].lower()
        if tipo not in TIPOS_PESSOA:
            return None, None, (f"tipo invalido em {email}: use "
                                "professor ou aluno")
    if tipo not in TIPOS_PESSOA:
        tipo = "aluno"
    return email, tipo, None


def adicionar_emails_escola(codigo, texto, tipo_padrao="aluno"):
    """Cadastra os e-mails liberados de uma escola, de uma vez:
    o Erick cola a lista (um e-mail por linha) no painel. Cada
    linha pode ser 'email' ou 'email,professor' / 'email,aluno'.
    Aceita tambem uma lista de strings ou de dicionarios
    {email, tipo}. Devolve (adicionados, problemas, escola):
    adicionados e a lista de registros novos; problemas e a lista
    de linhas recusadas com o motivo (duplicado, invalido)."""
    escola = buscar_escola(codigo)
    if not escola:
        return [], ["Codigo nao encontrado."], None
    if isinstance(texto, str):
        linhas = texto.splitlines()
    elif isinstance(texto, (list, tuple)):
        linhas = []
        for item in texto:
            if isinstance(item, dict):
                email = (item.get("email") or "").strip()
                tipo = (item.get("tipo") or tipo_padrao).strip()
                linhas.append(f"{email},{tipo}" if email else "")
            else:
                linhas.append(str(item))
    else:
        return [], ["Lista de e-mails invalida."], escola
    tipo_padrao = (tipo_padrao or "aluno").strip().lower()
    if tipo_padrao not in TIPOS_PESSOA:
        tipo_padrao = "aluno"
    ja = {e.get("email", "").lower() for e in escola.get("emails", [])}
    adicionados = []
    problemas = []
    for linha in linhas:
        linha = (linha or "").strip()
        if not linha:
            continue
        email, tipo, erro = _parse_linha_email(linha, tipo_padrao)
        if erro:
            problemas.append(erro)
            continue
        if email in ja:
            problemas.append(f"{email}: ja estava na lista")
            continue
        registro = {
            "email": email,
            "tipo": tipo,
            "adicionado_em": time.strftime("%Y-%m-%d %H:%M"),
        }
        escola.setdefault("emails", []).append(registro)
        ja.add(email)
        adicionados.append(registro)
    if adicionados:
        escolas = listar_escolas()
        for e in escolas:
            if e.get("codigo", "").upper() == escola["codigo"]:
                e["emails"] = escola["emails"]
        _salvar_escolas(escolas)
    return adicionados, problemas, escola


def remover_email_escola(codigo, email):
    """Tira um e-mail da lista liberada da escola. Se a pessoa ja
    tinha criado conta com o codigo, o acesso dela e bloqueado na
    hora (o portao confere se o e-mail continua na lista). Devolve
    True quando removeu alguem, False quando nao estava na lista."""
    escola = buscar_escola(codigo)
    if not escola:
        return False
    email = (email or "").strip().lower()
    nova = [e for e in escola.get("emails", [])
            if e.get("email", "").lower() != email]
    if len(nova) == len(escola.get("emails", [])):
        return False
    escolas = listar_escolas()
    for e in escolas:
        if e.get("codigo", "").upper() == escola["codigo"]:
            e["emails"] = nova
    _salvar_escolas(escolas)
    return True


def usuarios_da_escola(codigo):
    """Contas que entraram com o codigo (publicas, sem senha)."""
    codigo, _erro = _normalizar_codigo(codigo)
    if not codigo:
        return []
    return [_publico(u) for u in _carregar_usuarios()
            if (u.get("codigo_escola") or "").upper() == codigo]


def contar_entradas(escola):
    """Quantos professores e alunos ja entraram com o codigo.
    Devolve (n_professores, n_alunos)."""
    codigo = (escola or {}).get("codigo", "")
    prof = 0
    alunos = 0
    for u in usuarios_da_escola(codigo):
        if u.get("tipo_escola") == "professor":
            prof += 1
        else:
            alunos += 1
    return prof, alunos


def validar_cadastro_escola(codigo, email, tipo):
    """Confere se um e-mail pode criar conta com o codigo.
    Devolve (escola, erro). O erro e uma mensagem em portugues
    ou None quando pode entrar. Recusa quando: o codigo nao
    existe, esta desativado, venceu, o e-mail nao esta na lista
    liberada, o tipo nao bate com o da lista, ou o limite de
    professores/alunos do pacote ja foi atingido."""
    email = (email or "").strip().lower()
    tipo = (tipo or "").strip().lower()
    if tipo not in TIPOS_PESSOA:
        return None, "Escolha se voce e professor ou aluno."
    escola = buscar_escola(codigo)
    if not escola:
        return None, ("Codigo nao encontrado. Confira o codigo com "
                      "a sua escola ou cursinho.")
    if not escola.get("ativo"):
        return None, ("Esse codigo esta desativado. Fale com a sua "
                      "escola ou cursinho.")
    if not escola_vigente(escola):
        return None, ("O pacote dessa escola venceu em "
                      f"{escola.get('fim', '')}. Fale com a sua "
                      "escola ou cursinho para renovar.")
    liberado = None
    for e in escola.get("emails", []):
        if e.get("email", "").lower() == email:
            liberado = e
            break
    if not liberado:
        return None, ("Seu e-mail nao esta na lista liberada dessa "
                      "escola. Fale com a coordenacao para incluir "
                      "o seu e-mail na lista do codigo.")
    if liberado.get("tipo") != tipo:
        return None, (f"Seu e-mail esta liberado como "
                      f"{liberado.get('tipo')} nessa escola. "
                      f"Entre como {liberado.get('tipo')}.")
    n_prof, n_alunos = contar_entradas(escola)
    if tipo == "professor" and n_prof >= escola.get("max_professores", 0):
        return None, ("O pacote dessa escola ja atingiu o limite de "
                      f"{escola.get('max_professores')} professores. "
                      "Fale com a coordenacao.")
    if tipo == "aluno" and n_alunos >= escola.get("max_alunos", 0):
        return None, ("O pacote dessa escola ja atingiu o limite de "
                      f"{escola.get('max_alunos')} alunos. Fale com "
                      "a coordenacao.")
    return escola, None


def vincular_usuario_escola(user_id, codigo, tipo):
    """Grava o codigo e o tipo na conta do usuario (depois do
    cadastro com o codigo, ou da vinculacao de uma conta que ja
    existia). Devolve True quando vinculou."""
    escola = buscar_escola(codigo)
    if not escola:
        return False
    tipo = (tipo or "").strip().lower()
    if tipo not in TIPOS_PESSOA:
        return False
    usuarios = _carregar_usuarios()
    for u in usuarios:
        if u.get("id") == user_id:
            u["codigo_escola"] = escola["codigo"]
            u["tipo_escola"] = tipo
            _salvar_usuarios(usuarios)
            return True
    return False


def escola_do_usuario(usuario):
    """A escola do codigo vinculado a conta, ou None."""
    if not usuario:
        return None
    codigo = (usuario.get("codigo_escola") or "").strip()
    if not codigo:
        return None
    return buscar_escola(codigo)


def acesso_escola_ativo(usuario):
    """True quando a conta entrou por um codigo de escola e o
    acesso ainda vale: codigo ativo, dentro do prazo, e o e-mail
    da conta continua na lista liberada da escola. E o que o
    portao pos-beta confere (junto com admin, familia e
    assinatura ativa)."""
    if not usuario:
        return False
    escola = escola_do_usuario(usuario)
    if not escola:
        return False
    if not escola_vigente(escola):
        return False
    email = (usuario.get("email") or "").strip().lower()
    return any(e.get("email", "").lower() == email
               for e in escola.get("emails", []))


def contar_redacoes_escola_mes(codigo, mes=None):
    """Quantas redacoes a IA ja corrigiu neste mes para os membros
    da escola (soma de todos os professores e alunos do codigo).
    Serve para conferir o limite de redacoes/mes do pacote."""
    mes = mes or time.strftime("%Y-%m")
    ids = {u.get("id") for u in usuarios_da_escola(codigo)}
    if not ids:
        return 0
    corrigidas = _carregar_json(ARQ_REDACOES_CORRIGIDAS, [])
    return len([r for r in corrigidas
                if r.get("mes") == mes and r.get("user_id") in ids])


def resumo_escola(codigo):
    """Tudo que o painel de admin mostra de uma escola: codigo,
    validade, quantos professores/alunos ja entraram e quantos
    faltam no limite, quem entrou, quem esta na lista liberada
    (e se ja entrou), e quantas redacoes do mes ja foram usadas.
    Nunca inclui senha de ninguem."""
    escola = buscar_escola(codigo)
    if not escola:
        return None
    n_prof, n_alunos = contar_entradas(escola)
    entraram = {u.get("email", "").lower(): u
                for u in usuarios_da_escola(escola["codigo"])}
    liberados = []
    for e in escola.get("emails", []):
        quem = entraram.get(e.get("email", "").lower())
        liberados.append({
            "email": e.get("email", ""),
            "tipo": e.get("tipo", ""),
            "adicionado_em": e.get("adicionado_em", ""),
            "entrou": bool(quem),
            "nome": quem.get("nome", "") if quem else "",
        })
    redacoes_usadas = contar_redacoes_escola_mes(escola["codigo"])
    return {
        "codigo": escola["codigo"],
        "nome": escola["nome"],
        "tipo": escola["tipo"],
        "pacote": escola["pacote"],
        "prazo_meses": escola.get("prazo_meses"),
        "inicio": escola.get("inicio"),
        "fim": escola.get("fim"),
        "ativo": bool(escola.get("ativo")),
        "vigente": escola_vigente(escola),
        "max_professores": escola.get("max_professores"),
        "max_alunos": escola.get("max_alunos"),
        "max_turmas": escola.get("max_turmas"),
        "redacoes_mes": escola.get("redacoes_mes"),
        "redacoes_usadas_mes": redacoes_usadas,
        "professores": n_prof,
        "alunos": n_alunos,
        "professores_restantes": max(
            0, escola.get("max_professores", 0) - n_prof),
        "alunos_restantes": max(
            0, escola.get("max_alunos", 0) - n_alunos),
        "emails_liberados": len(escola.get("emails", [])),
        "quem_entrou": sorted(
            usuarios_da_escola(escola["codigo"]),
            key=lambda u: (u.get("tipo_escola", ""), u.get("nome", ""))),
        "lista_liberada": liberados,
        "criado_em": escola.get("criado_em", ""),
    }
