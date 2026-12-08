#!/usr/bin/env python3
"""Robozinho: servidorzinho que roda no próprio celular.

Serve a carinha, faz o login oficial "Continuar com ChatGPT" (Sign in with ChatGPT),
guarda as credenciais num arquivo protegido do aparelho e conversa com o ChatGPT
pelo endereço oficial /v1/responses. Também transforma texto em voz de robô com o
eSpeak NG, sem internet.

Só usa a biblioteca padrão do Python (3.9 ou mais novo).
Uso:  python3 servidor.py        e abra  http://127.0.0.1:8765
"""
import base64
import hashlib
import hmac
import http.server
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

PORTA = int(os.environ.get('ROBOZINHO_PORTA', '8765'))
PASTA_APP = os.path.dirname(os.path.abspath(__file__))
PASTA_DADOS = os.path.expanduser(os.environ.get('ROBOZINHO_DADOS', '~/.robozinho'))
ARQ_CRED = os.path.join(PASTA_DADOS, 'credenciais.json')
ARQ_HOST = os.path.join(PASTA_DADOS, 'aparelho.json')

EMISSOR = 'https://auth.openai.com'
RECURSO = 'https://api.openai.com/v1'
API = os.environ.get('ROBOZINHO_API', 'https://api.openai.com/v1')  # trocar só para testes locais
ESCOPOS = 'openid profile email offline_access resource.invoke chatgpt.tokens.use.direct'
ESCOPO_PLANO = 'chatgpt.tokens.use.direct'
NOME_APP = 'Robozinho'
REDIRECT = 'http://127.0.0.1:%d/auth/callback' % PORTA
ORIGEM = 'http://127.0.0.1:%d' % PORTA

ARQUIVOS = {
    '/': ('index.html', 'text/html; charset=utf-8'),
    '/index.html': ('index.html', 'text/html; charset=utf-8'),
    '/manifest.webmanifest': ('manifest.webmanifest', 'application/manifest+json'),
    '/sw.js': ('sw.js', 'text/javascript; charset=utf-8'),
    '/icon-192.png': ('icon-192.png', 'image/png'),
    '/icon-512.png': ('icon-512.png', 'image/png'),
    '/apple-touch-icon.png': ('apple-touch-icon.png', 'image/png'),
}
# sons de bichos e veículos gravados (pasta sons/, origem e licença em sons/SONS-ORIGEM.md)
for _b in ('gato', 'cachorro', 'vaca', 'pato', 'galinha', 'porco', 'leao', 'sapo', 'ovelha', 'passarinho', 'abelha', 'coruja', 'elefante',
           'policia', 'ambulancia', 'bombeiro', 'aviao', 'helicoptero', 'navio', 'trem', 'carro', 'moto', 'foguete', 'bicicleta'):
    ARQUIVOS['/sons/%s.mp3' % _b] = ('sons/%s.mp3' % _b, 'audio/mpeg')
# músicas das festas (sapo e futebol), colocadas pela família; o .json traz as batidas marcadas.
# Sem a música, o robô usa uma batida própria.
for _m in ('musica-sapo', 'musica-futebol'):
    ARQUIVOS['/sons/%s.mp3' % _m] = ('sons/%s.mp3' % _m, 'audio/mpeg')
    ARQUIVOS['/sons/%s.json' % _m] = ('sons/%s.json' % _m, 'application/json')
# joguinho dos gatinhos: fotos de gatos de verdade (botões) e as gravações de cada um (créditos em sons/SONS-ORIGEM.md)
for _g in ('filhote', 'ninhada', 'branco', 'siames', 'preto', 'cinza', 'ronron', 'comendo', 'dormindo', 'bravo', 'brigando', 'conversando'):
    ARQUIVOS['/fotos/gato-%s.jpg' % _g] = ('fotos/gato-%s.jpg' % _g, 'image/jpeg')
for _g in ('filhote', 'filhote2', 'filhote3', 'filhote4', 'filhote5', 'ninhada', 'ninhada2', 'branco', 'branco2', 'branco3', 'siames', 'siames2', 'preto', 'preto2', 'preto3',
           'cinza', 'cinza2', 'cinza3', 'ronron', 'ronron2', 'ronron3', 'comendo', 'comendo2', 'dormindo', 'dormindo2',
           'bravo', 'bravo2', 'brigando', 'brigando2', 'brigando3', 'conversando', 'conversando2', 'conversando3'):
    ARQUIVOS['/sons/gatinho-%s.mp3' % _g] = ('sons/gatinho-%s.mp3' % _g, 'audio/mpeg')
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data: blob:; media-src 'self' blob: mediastream:; connect-src 'self'; "
       "frame-ancestors 'none'; base-uri 'none'; form-action 'self'")

TRAVA = threading.Lock()
PENDENTES = {}          # state -> tentativa de login em andamento
_cache = {}             # descoberta OIDC e chaves públicas

ERROS_REFRESH = {'invalid_grant', 'invalid_refresh_token', 'token_expired', 'refresh_token_expired',
                 'refresh_token_invalidated', 'refresh_token_reused'}
ERROS_API = {
    'subscription_sharing_usage_limit_exceeded': 'limite',
    'subscription_sharing_user_not_eligible': 'sem_plano',
    'subscription_sharing_usage_unavailable': 'indisponivel',
    'subscription_sharing_user_unavailable': 'indisponivel',
    'subscription_sharing_invalid_user': 'sem_login',
    'subscription_sharing_unsupported_capability': 'nao_suportado',
    'subscription_sharing_route_not_supported': 'nao_suportado',
}


class SemLogin(Exception):
    pass


class ErroHttp(Exception):
    def __init__(self, status, codigo, msg):
        super().__init__(msg)
        self.status, self.codigo, self.msg = status, codigo, msg


# ---------------------------------------------------------------- arquivos protegidos
def _garantir_pasta():
    os.makedirs(PASTA_DADOS, mode=0o700, exist_ok=True)
    try:
        os.chmod(PASTA_DADOS, 0o700)
    except OSError:
        pass


def _ler(caminho):
    try:
        with open(caminho, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _gravar(caminho, dados):
    """Grava de forma atômica, legível só pelo dono (0600)."""
    _garantir_pasta()
    fd, tmp = tempfile.mkstemp(dir=PASTA_DADOS, prefix='.tmp-')
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(dados, f, ensure_ascii=False, indent=1)
        os.replace(tmp, caminho)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def ler_aparelho():
    a = _ler(ARQ_HOST) or {}
    if not a.get('ext_agent_host_id'):
        a['ext_agent_host_id'] = 'urn:uuid:' + str(uuid.uuid4())
        _gravar(ARQ_HOST, a)
    return a


def ler_cred():
    return _ler(ARQ_CRED)


def apagar_cred():
    try:
        os.unlink(ARQ_CRED)
    except OSError:
        pass


# ---------------------------------------------------------------- utilidades
def b64url(s):
    return base64.urlsafe_b64decode(s + '=' * (-len(s) % 4))


def b64url_cod(b):
    return base64.urlsafe_b64encode(b).rstrip(b'=').decode('ascii')


def _json_req(url, dados=None, form=None, token=None, timeout=30):
    cab = {'Accept': 'application/json', 'User-Agent': 'Robozinho/1.0'}
    corpo = None
    if form is not None:
        corpo = urllib.parse.urlencode(form).encode()
        cab['Content-Type'] = 'application/x-www-form-urlencoded'
    elif dados is not None:
        corpo = json.dumps(dados).encode()
        cab['Content-Type'] = 'application/json'
    if token:
        cab['Authorization'] = 'Bearer ' + token
    req = urllib.request.Request(url, data=corpo, headers=cab, method='POST' if corpo is not None else 'GET')
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            txt = r.read().decode('utf-8')
            return json.loads(txt) if txt else {}
    except urllib.error.HTTPError as e:
        raise _erro_de(e)


def _erro_de(e):
    codigo, msg = '', ''
    try:
        j = json.loads(e.read().decode('utf-8'))
        er = j.get('error')
        if isinstance(er, dict):
            codigo, msg = er.get('code') or er.get('type') or '', er.get('message') or ''
        else:
            codigo, msg = er or '', j.get('error_description') or ''
    except Exception:
        pass
    return ErroHttp(e.code, str(codigo or ''), str(msg or ('HTTP %d' % e.code)))


def descoberta():
    if 'oidc' not in _cache:
        try:
            _cache['oidc'] = _json_req(EMISSOR + '/.well-known/openid-configuration')
        except Exception:
            _cache['oidc'] = {}
    d = _cache['oidc']
    return {
        'authorize': d.get('authorization_endpoint') or EMISSOR + '/api/accounts/authorize',
        'token': d.get('token_endpoint') or EMISSOR + '/api/accounts/oauth/token',
        'revoke': d.get('revocation_endpoint') or EMISSOR + '/api/accounts/oauth/revoke',
        'jwks': d.get('jwks_uri') or EMISSOR + '/.well-known/jwks.json',
    }


# ---------------------------------------------------------------- validação do ID token (RS256)
_PREFIXO_SHA256 = bytes.fromhex('3031300d060960864801650304020105000420')


def _chave_publica(kid, jwks_url):
    for tentativa in (0, 1):
        if tentativa or 'jwks' not in _cache:
            _cache['jwks'] = _json_req(jwks_url)
        for k in _cache['jwks'].get('keys', []):
            if k.get('kid') == kid and k.get('kty') == 'RSA':
                return k
    raise ValueError('chave do token não encontrada')


def verificar_rs256(token, chave):
    cab_b64, corpo_b64, ass_b64 = token.split('.')
    n = int.from_bytes(b64url(chave['n']), 'big')
    e = int.from_bytes(b64url(chave['e']), 'big')
    k = (n.bit_length() + 7) // 8
    ass = b64url(ass_b64)
    if len(ass) != k:
        return False
    m = pow(int.from_bytes(ass, 'big'), e, n).to_bytes(k, 'big')
    dig = hashlib.sha256((cab_b64 + '.' + corpo_b64).encode('ascii')).digest()
    t = _PREFIXO_SHA256 + dig
    if k < len(t) + 11:
        return False
    esperado = b'\x00\x01' + b'\xff' * (k - len(t) - 3) + b'\x00' + t
    return hmac.compare_digest(m, esperado)


def validar_id_token(token, client_id, nonce, jwks_url, chave=None):
    cab_b64, corpo_b64, _ = token.split('.')
    cab = json.loads(b64url(cab_b64))
    corpo = json.loads(b64url(corpo_b64))
    if cab.get('alg') != 'RS256':
        raise ValueError('algoritmo inesperado')
    if chave is None:
        chave = _chave_publica(cab.get('kid'), jwks_url)
    if not verificar_rs256(token, chave):
        raise ValueError('assinatura inválida')
    if corpo.get('iss') != EMISSOR:
        raise ValueError('emissor inválido')
    aud = corpo.get('aud')
    if client_id not in (aud if isinstance(aud, list) else [aud]):
        raise ValueError('audiência inválida')
    if float(corpo.get('exp', 0)) < time.time() - 60:
        raise ValueError('token vencido')
    if not nonce or corpo.get('nonce') != nonce:
        raise ValueError('nonce não confere')
    if not corpo.get('sub'):
        raise ValueError('token sem identidade')
    return corpo


# ---------------------------------------------------------------- login
def iniciar_login(nova):
    agora = time.time()
    for st in [s for s, p in PENDENTES.items() if agora - p['criado'] > 600]:
        PENDENTES.pop(st, None)
    ap = ler_aparelho()
    reg = ap.get('registro') if not nova else None
    verif = b64url_cod(secrets.token_bytes(48))
    st, nonce = secrets.token_urlsafe(24), secrets.token_urlsafe(24)
    p = {
        'response_type': 'code', 'redirect_uri': REDIRECT, 'scope': ESCOPOS, 'resource': RECURSO,
        'state': st, 'nonce': nonce, 'code_challenge_method': 'S256',
        'code_challenge': b64url_cod(hashlib.sha256(verif.encode('ascii')).digest()),
        'ext_agent_host_id': ap['ext_agent_host_id'],
    }
    if reg:
        p['client_id'] = reg['client_id']
        if reg.get('email'):
            p['login_hint'] = reg['email']
        cred = ler_cred()
        if cred and cred.get('id_token') and cred.get('client_id') == reg['client_id']:
            p['id_token_hint'] = cred['id_token']
    else:
        p['client_id'] = 'dynamic_agent_client'
        p['agent_name_hint'] = NOME_APP
    PENDENTES[st] = {'verif': verif, 'nonce': nonce, 'criado': agora,
                     'client_id': reg['client_id'] if reg else None, 'registro': reg}
    return descoberta()['authorize'] + '?' + urllib.parse.urlencode(p)


def concluir_login(q):
    """Devolve um código curto de resultado para a página (nunca tokens)."""
    p = PENDENTES.pop(q.get('state', ''), None)
    if not p or time.time() - p['criado'] > 600:
        return 'expirou'
    if q.get('error'):
        return 'negado' if q.get('error') == 'access_denied' else 'erro'
    code = q.get('code')
    if not code:
        return 'erro'
    cid_volta = q.get('client_id')
    if p['client_id']:
        client_id = p['client_id']
        if cid_volta and cid_volta != client_id:
            return 'cliente'
    else:
        if not cid_volta or cid_volta == 'dynamic_agent_client':
            return 'registro'
        client_id = cid_volta
    end = descoberta()
    try:
        tok = _json_req(end['token'], form={
            'grant_type': 'authorization_code', 'client_id': client_id, 'code': code,
            'code_verifier': p['verif'], 'redirect_uri': REDIRECT, 'resource': RECURSO})
        ident = validar_id_token(tok.get('id_token', ''), client_id, p['nonce'], end['jwks'])
    except ErroHttp as e:
        print('  login recusado na troca do código: %s %s' % (e.status, e.codigo))
        return 'erro'
    except Exception as e:
        print('  login inválido: %s' % e)
        return 'invalido'
    reg = p.get('registro')
    if reg and reg.get('subject') and reg['subject'] != ident['sub']:
        return 'outra_conta'
    escopos = sorted(set((tok.get('scope') or q.get('scope') or '').split()))
    cred = {
        'email': ident.get('email', ''), 'issuer': EMISSOR, 'subject': ident['sub'],
        'client_id': client_id, 'ext_agent_host_id': ler_aparelho()['ext_agent_host_id'],
        'id_token': tok.get('id_token'), 'access_token': tok.get('access_token'),
        'refresh_token': tok.get('refresh_token'), 'token_type': tok.get('token_type', 'Bearer'),
        'expires_in': tok.get('expires_in', 3600), 'expires_at': time.time() + float(tok.get('expires_in', 3600)),
        'scopes': escopos, 'saved_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
    }
    with TRAVA:
        _gravar(ARQ_CRED, cred)
        ap = ler_aparelho()
        ap['registro'] = {'client_id': client_id, 'subject': ident['sub'], 'email': ident.get('email', '')}
        _gravar(ARQ_HOST, ap)
    return 'ok' if ESCOPO_PLANO in escopos else 'sem_plano'


def sair():
    with TRAVA:
        c = ler_cred()
        if c and c.get('refresh_token'):
            try:
                _json_req(descoberta()['revoke'], form={
                    'token': c['refresh_token'], 'token_type_hint': 'refresh_token', 'client_id': c['client_id']})
            except Exception as e:
                print('  aviso: não consegui revogar o acesso (%s)' % e)
        apagar_cred()


def token_valido(forcar=False):
    with TRAVA:
        c = ler_cred()
        if not c or not c.get('access_token'):
            raise SemLogin()
        if ESCOPO_PLANO not in c.get('scopes', []):
            raise ErroHttp(403, 'sem_plano', 'O login não liberou o uso do plano do ChatGPT.')
        if not forcar and float(c.get('expires_at', 0)) - time.time() > 120:
            return c['access_token']
        if not c.get('refresh_token'):
            apagar_cred()
            raise SemLogin()
        try:
            r = _json_req(descoberta()['token'], form={
                'grant_type': 'refresh_token', 'client_id': c['client_id'],
                'refresh_token': c['refresh_token'], 'resource': RECURSO})
        except ErroHttp as e:
            if e.codigo in ERROS_REFRESH or e.status in (400, 401):
                apagar_cred()
                raise SemLogin()
            raise
        c['access_token'] = r['access_token']
        c['refresh_token'] = r.get('refresh_token') or c['refresh_token']
        c['expires_in'] = r.get('expires_in', 3600)
        c['expires_at'] = time.time() + float(c['expires_in'])
        if r.get('scope'):
            c['scopes'] = sorted(set(r['scope'].split()))
        if r.get('id_token'):
            c['id_token'] = r['id_token']
        c['saved_at'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
        _gravar(ARQ_CRED, c)
        return c['access_token']


# ---------------------------------------------------------------- voz (eSpeak NG)
# nomes exatos dos arquivos de variante (no Android maiúscula e minúscula fazem diferença)
VARIANTES = {'helio': 'anika', 'helioRobo': 'anikaRobot', 'esquilo': 'anika',
             'fofo': 'anikaRobot', 'fininho': 'anika', 'metalico': 'anikaRobot'}


def motor_voz():
    for b in ('espeak-ng', 'espeak'):
        caminho = shutil.which(b)
        if caminho:
            return ('espeak', caminho)
    if sys.platform == 'darwin' and shutil.which('say'):
        return ('say', shutil.which('say'))
    return (None, None)


def sintetizar(texto, variante, velocidade, tom, pausa=0):
    """pausa: silêncio entre as palavras (eSpeak -g), para a fala acelerada continuar devagar."""
    tipo, binario = motor_voz()
    texto = ' '.join(texto.split())[:700]
    if not tipo or not texto:
        return None
    if tipo == 'espeak':
        v = VARIANTES.get(variante, 'anikaRobot')
        voz = 'pt-br' + ('+' + v if v else '')
        r = subprocess.run([binario, '-v', voz, '-s', str(velocidade), '-p', str(tom), '-g', str(pausa), '-a', '170',
                            '-b', '1', '--stdout', '--stdin'],
                           input=texto.encode('utf-8'), capture_output=True, timeout=20)
        return r.stdout if r.returncode == 0 and r.stdout[:4] == b'RIFF' else None
    with tempfile.TemporaryDirectory() as d:  # say, só para testar no Mac
        ent, sai = os.path.join(d, 'f.txt'), os.path.join(d, 'f.wav')
        with open(ent, 'w', encoding='utf-8') as f:
            f.write(texto)
        r = subprocess.run([binario, '-v', 'Luciana', '-r', str(int(velocidade * 1.2)), '-f', ent, '-o', sai,
                            '--file-format=WAVE', '--data-format=LEI16@22050'], capture_output=True, timeout=30)
        if r.returncode != 0:
            return None
        with open(sai, 'rb') as f:
            return f.read()


# ---------------------------------------------------------------- conversa com o ChatGPT
def montar_entrada(entrada):
    itens = []
    for m in entrada[-40:]:
        texto = str(m.get('texto') or '')[:4000]
        if m.get('papel') == 'assistant':
            if texto:
                itens.append({'role': 'assistant', 'content': texto})
            continue
        conteudo = [{'type': 'input_text', 'text': texto or '(silêncio)'}]
        img = m.get('imagem')
        if isinstance(img, str) and img.startswith('data:image/jpeg;base64,') and len(img) < 3_000_000:
            conteudo.append({'type': 'input_image', 'image_url': img, 'detail': 'low'})
        itens.append({'role': 'user', 'content': conteudo})
    return itens


def modelos():
    for tentativa in (0, 1):
        tok = token_valido(forcar=bool(tentativa))
        try:
            j = _json_req(API + '/models', token=tok)
            break
        except ErroHttp as e:
            if e.status == 401 and not tentativa:
                continue
            raise
    lista = j.get('models') or j.get('data') or []
    saida = []
    for m in lista:
        if m.get('visibility', 'list') != 'list':
            continue
        slug = m.get('slug') or m.get('id')
        if slug:
            saida.append({'slug': slug, 'nome': m.get('display_name') or slug})
    return saida


# ---------------------------------------------------------------- servidor HTTP
class Robo(http.server.BaseHTTPRequestHandler):
    server_version = 'Robozinho/1.0'
    sys_version = ''

    def log_message(self, fmt, *args):  # nunca registra a parte "?..." (tem código de login)
        caminho = self.path.split('?', 1)[0]
        sys.stdout.write('  %s %s %s\n' % (time.strftime('%H:%M:%S'), self.command, caminho))

    # ---- respostas
    def _cabecalhos(self, status, tipo, tamanho=None, extra=None):
        self.send_response(status)
        self.send_header('Content-Type', tipo)
        if tamanho is not None:
            self.send_header('Content-Length', str(tamanho))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()

    def _json(self, status, obj):
        b = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self._cabecalhos(status, 'application/json; charset=utf-8', len(b))
        self.wfile.write(b)

    def _redirecionar(self, url):
        self._cabecalhos(302, 'text/plain; charset=utf-8', 0, {'Location': url})

    # ---- proteções: só o próprio aparelho, só a própria página
    def _host_ok(self):
        host = self.headers.get('Host', '')
        if host == '127.0.0.1:%d' % PORTA:
            return True
        if self.command == 'GET' and host in ('localhost:%d' % PORTA, '[::1]:%d' % PORTA):
            self._redirecionar(ORIGEM + self.path)  # o login exige 127.0.0.1
        else:
            self._json(403, {'erro': 'host'})
        return False

    def _api_ok(self):
        origem = self.headers.get('Origin')
        if origem and origem != ORIGEM:
            self._json(403, {'erro': 'origem'})
            return False
        if self.headers.get('X-Robozinho') != '1':
            self._json(403, {'erro': 'cabecalho'})
            return False
        return True

    def _corpo(self, limite=12_000_000):
        n = int(self.headers.get('Content-Length') or 0)
        if n <= 0 or n > limite:
            return None
        try:
            return json.loads(self.rfile.read(n).decode('utf-8'))
        except ValueError:
            return None

    # ---- GET
    def do_GET(self):
        if not self._host_ok():
            return
        url = urllib.parse.urlsplit(self.path)
        rota, q = url.path, dict(urllib.parse.parse_qsl(url.query))
        if rota in ARQUIVOS:
            nome, tipo = ARQUIVOS[rota]
            try:
                with open(os.path.join(PASTA_APP, nome), 'rb') as f:
                    b = f.read()
            except OSError:
                self._json(404, {'erro': 'arquivo'})
                return
            extra = {'Content-Security-Policy': CSP} if nome == 'index.html' else {}
            extra['Permissions-Policy'] = 'camera=(self), microphone=(self)'
            self._cabecalhos(200, tipo, len(b), extra)
            self.wfile.write(b)
        elif rota == '/auth/login':
            try:
                self._redirecionar(iniciar_login(q.get('nova') == '1'))
            except Exception as e:
                print('  erro ao iniciar login: %s' % e)
                self._redirecionar('/?login=erro')
        elif rota == '/auth/callback':
            res = concluir_login(q)
            print('  login: %s' % res)
            self._redirecionar('/?login=' + res)
        elif rota == '/api/status':
            if not self._api_ok():
                return
            c = ler_cred() or {}
            tipo, _ = motor_voz()
            self._json(200, {'servidor': True, 'logado': bool(c.get('access_token')), 'email': c.get('email', ''),
                             'plano': ESCOPO_PLANO in c.get('scopes', []), 'voz': tipo or ''})
        elif rota == '/api/modelos':
            if not self._api_ok():
                return
            try:
                self._json(200, {'modelos': modelos()})
            except SemLogin:
                self._json(401, {'erro': 'sem_login'})
            except ErroHttp as e:
                self._json(502, {'erro': ERROS_API.get(e.codigo, 'api'), 'msg': e.msg[:200]})
            except Exception as e:
                self._json(502, {'erro': 'rede', 'msg': str(e)[:200]})
        else:
            self._json(404, {'erro': 'rota'})

    # ---- POST
    def do_POST(self):
        if not self._host_ok() or not self._api_ok():
            return
        rota = urllib.parse.urlsplit(self.path).path
        if rota == '/auth/sair':
            sair()
            self._json(200, {'ok': True})
        elif rota == '/api/falar':
            d = self._corpo(20_000) or {}
            try:
                vel = max(80, min(260, int(d.get('velocidade', 150))))
                tom = max(0, min(99, int(d.get('tom', 60))))
                pausa = max(0, min(30, int(d.get('pausa', 0))))
            except (TypeError, ValueError):
                vel, tom, pausa = 150, 60, 0
            try:
                wav = sintetizar(str(d.get('texto') or ''), str(d.get('variante') or 'robo'), vel, tom, pausa)
            except Exception as e:
                print('  erro na voz: %s' % e)
                wav = None
            if not wav:
                self._json(501, {'erro': 'sem_voz'})
                return
            self._cabecalhos(200, 'audio/wav', len(wav))
            self.wfile.write(wav)
        elif rota == '/api/pensar':
            d = self._corpo()
            if not d or not isinstance(d.get('entrada'), list):
                self._json(400, {'erro': 'pedido'})
                return
            self._pensar(d)
        else:
            self._json(404, {'erro': 'rota'})

    def _pensar(self, d):
        corpo = {
            'model': str(d.get('modelo') or '')[:80],
            'instructions': str(d.get('instrucoes') or '')[:24000],
            'input': montar_entrada(d['entrada']),
            'store': False, 'stream': True,
        }
        esforco = str(d.get('esforco') or '')
        if esforco in ('low', 'medium', 'high'):
            corpo['reasoning'] = {'effort': esforco}
        resp, renovar, renovou = None, False, False
        for _ in range(3):
            try:
                tok = token_valido(forcar=renovar)
                renovar = False
            except SemLogin:
                self._json(401, {'erro': 'sem_login'})
                return
            except ErroHttp as e:
                self._json(403, {'erro': 'sem_plano', 'msg': e.msg})
                return
            except Exception as e:
                self._json(502, {'erro': 'rede', 'msg': str(e)[:200]})
                return
            req = urllib.request.Request(API + '/responses', data=json.dumps(corpo).encode('utf-8'), method='POST',
                                         headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json',
                                                  'Accept': 'text/event-stream', 'User-Agent': 'Robozinho/1.0'})
            try:
                resp = urllib.request.urlopen(req, timeout=90)
                break
            except urllib.error.HTTPError as e:
                er = _erro_de(e)
                if er.status == 401 and not renovou:
                    renovar = renovou = True
                    continue
                if er.status == 400 and 'reasoning' in corpo and 'reasoning' in (str(er.msg or '') + str(er.codigo or '')).lower():
                    print('  modelo nao aceita nivel de raciocinio: tentando sem')
                    corpo.pop('reasoning')
                    continue
                print('  ChatGPT recusou: %s %s' % (er.status, er.codigo))
                self._json(502, {'erro': ERROS_API.get(er.codigo, 'sem_login' if er.status == 401 else 'api'),
                                 'codigo': er.codigo, 'msg': er.msg[:300]})
                return
            except Exception as e:
                self._json(502, {'erro': 'rede', 'msg': str(e)[:200]})
                return
        if resp is None:
            self._json(502, {'erro': 'sem_login'})
            return

        self.close_connection = True
        self._cabecalhos(200, 'application/x-ndjson; charset=utf-8')

        def mandar(obj):
            self.wfile.write((json.dumps(obj, ensure_ascii=False) + '\n').encode('utf-8'))
            self.wfile.flush()

        terminou, dados = False, []
        try:
            with resp:
                for bruta in resp:
                    linha = bruta.decode('utf-8', 'replace').rstrip('\r\n')
                    if linha.startswith('data:'):
                        dados.append(linha[5:].lstrip())
                        continue
                    if linha or not dados:
                        continue
                    texto, dados = '\n'.join(dados), []
                    if texto == '[DONE]':
                        continue
                    try:
                        ev = json.loads(texto)
                    except ValueError:
                        continue
                    t = ev.get('type', '')
                    if t == 'response.output_text.delta':
                        mandar({'d': ev.get('delta', '')})
                    elif t == 'response.completed':
                        terminou = True
                        mandar({'fim': True})
                    elif t in ('response.failed', 'error'):
                        er = (ev.get('response') or {}).get('error') or ev.get('error') or ev
                        cod = str(er.get('code') or '')
                        terminou = True
                        mandar({'erro': ERROS_API.get(cod, 'api'), 'codigo': cod, 'msg': str(er.get('message') or '')[:300]})
                    elif t == 'response.incomplete':
                        terminou = True
                        motivo = ((ev.get('response') or {}).get('incomplete_details') or {}).get('reason', '')
                        mandar({'erro': 'incompleto', 'msg': str(motivo)})
            if not terminou:
                mandar({'erro': 'interrompido'})
        except (BrokenPipeError, ConnectionResetError):
            pass  # a página cancelou (a criança interrompeu)
        except Exception as e:
            try:
                mandar({'erro': 'rede', 'msg': str(e)[:200]})
            except Exception:
                pass


class Servidor(http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    _garantir_pasta()
    ler_aparelho()
    tipo, binario = motor_voz()
    srv = Servidor(('127.0.0.1', PORTA), Robo)
    print('\n  Robozinho ligado!  Abra no navegador:  %s\n' % ORIGEM)
    print('  Voz de robô: %s' % (binario if tipo == 'espeak' else ('say do Mac (só teste)' if tipo else
                                  'não achei o eSpeak; instale com  pkg install espeak')))
    c = ler_cred()
    print('  ChatGPT: %s' % ('conectado (%s)' % c.get('email', '') if c else 'ainda não conectado'))
    print('  Para desligar: Ctrl+C\n')
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print('\n  Até logo!')


if __name__ == '__main__':
    main()
