#!/usr/bin/env python3
"""Baixa a voz Faber (grátis, gerada no próprio celular) para ~/.robozinho/voz-piper. O instalar.sh chama sozinho.

Nada disso vem no repositório: cada arquivo é buscado na fonte oficial, na hora de instalar, e só entra se a impressão
digital (sha256) bater.
  - modelo da voz: huggingface.co/rhasspy/piper-voices (63 MB)
  - dados de pronúncia do português: de dentro do pacote piper-tts no PyPI, lendo só o pedaço necessário (850 KB)
O que já está certo no celular não é baixado de novo, e um download interrompido continua de onde parou.
Sai com 0 se a voz ficou pronta e com 1 se não deu; sem ela o robô fala com a voz do Google.
Usa só a biblioteca padrão do Python.
"""
import hashlib
import http.client
import io
import os
import shutil
import sys
import time
import urllib.error
import urllib.request
import zipfile

DADOS = os.path.expanduser(os.environ.get('ROBOZINHO_DADOS', '~/.robozinho'))
PASTA = os.path.expanduser(os.environ.get('ROBOZINHO_PIPER', os.path.join(DADOS, 'voz-piper')))
TENTATIVAS, ESPERA = 4, 30

MODELO = os.environ.get('LEVIBOT_VOZ_MODELO', 'https://huggingface.co/rhasspy/piper-voices/resolve/'
                        '5e5cbfd83ff2692b1220d72e3effc4a4a62c6dd7/pt/pt_BR/faber/medium/')
ARQUIVOS = (  # nome, tamanho, sha256
    ('pt_BR-faber-medium.onnx.json', 6257, '6b6801319e5a70aa4d75c63343515f55d1cd671ecd1ac511586bc16216812261'),
    ('pt_BR-faber-medium.onnx', 63221984, '75e913eb463db0b6ac7ddf68d3e4c9ac19ace36dc3b710a81039b448352b8ffc'),
)
PACOTE = os.environ.get('LEVIBOT_VOZ_PACOTE', 'https://files.pythonhosted.org/packages/64/ec/5864493bed0eedda9c362ea0c14f0'
                        '6301f72c8ca51dbf5ac020fe364741b/piper_tts-1.9.0-cp39-abi3-manylinux_2_17_aarch64.manylinux2014_aarch64'
                        '.manylinux_2_28_aarch64.whl')
PRONUNCIA = {  # o que o português usa de espeak-ng-data
    'pt_dict': 'ba6655f595d14de610eaa954e5f87bf6da914e622763f92a3d987be4fb9a7125',
    'phontab': '37d4ac19d889676ff6e48f10e1ca3d285c6ac59a923419c3a565af963a14b426',
    'phondata': 'e4e698524686da9e207c79c1e6c896a024b0b4412741cdd28f059ebae0a78112',
    'phonindex': '228460a9c89e0b9bf2439d5cc19b4a4799b096696c3a95d1dbcfe637582d205b',
    'intonations': 'c4ff28c76c30cf7d9f07643e08ec39e68769ef648098269b5c0ab7731218e219',
    'lang/roa/pt': 'a44060072f790e41912c57b7d52f7b6438c4383e0dabdb052f6fdb7aacc23493',
    'lang/roa/pt-BR': '66f6b3c65bcd8cc9d1f90d0862e60fe9da8cab8fc49af1b1680a2e6f2b2ef8cc',
}


def diz(texto):
    print('   ' + texto, flush=True)


def sha(caminho):
    h = hashlib.sha256()
    with open(caminho, 'rb') as f:
        for bloco in iter(lambda: f.read(1 << 20), b''):
            h.update(bloco)
    return h.hexdigest()


def certo(caminho, esperado):
    return os.path.isfile(caminho) and sha(caminho) == esperado


def abrir(url, inicio=None, fim=None):
    pedido = urllib.request.Request(url, headers={'User-Agent': 'levibot-instalador'})
    if inicio is not None:
        pedido.add_header('Range', 'bytes=%d-%s' % (inicio, '' if fim is None else fim))
    return urllib.request.urlopen(pedido, timeout=ESPERA)


def insistir(fazer):
    """Repete quando a internet falha. Erro definitivo (404 e parecidos) não adianta repetir."""
    for n in range(1, TENTATIVAS + 1):
        try:
            return fazer()
        except urllib.error.HTTPError as e:
            if n == TENTATIVAS or (400 <= e.code < 500 and e.code not in (408, 429)):
                raise
        except (OSError, http.client.HTTPException):
            if n == TENTATIVAS:
                raise
        diz('A internet falhou; tentando de novo (%d de %d)...' % (n + 1, TENTATIVAS))
        time.sleep(2 * n)


def baixar(url, destino, tamanho, esperado):
    parte = destino + '.parte'

    def uma_vez():
        tem = os.path.getsize(parte) if os.path.isfile(parte) else 0
        if tem > tamanho:
            os.remove(parte)
            tem = 0
        if tem == tamanho:
            return
        with abrir(url, tem if tem else None) as r:
            if tem and r.status != 206:  # o endereço não continua do meio: recomeça
                tem = 0
            with open(parte, 'ab' if tem else 'wb') as f:
                tela, avisado = sys.stdout.isatty(), tem * 4 // tamanho
                for bloco in iter(lambda: r.read(1 << 18), b''):
                    f.write(bloco)
                    tem += len(bloco)
                    if tamanho < 1 << 20:
                        continue
                    if tela:
                        print('\r   %d de %d MB (%d%%) ' % (tem // 10**6, tamanho // 10**6, tem * 100 // tamanho), end='', flush=True)
                    elif tem * 4 // tamanho > avisado:
                        avisado = tem * 4 // tamanho
                        diz('%d%%' % (tem * 100 // tamanho))
                if tela and tamanho >= 1 << 20:
                    print(flush=True)
        if tem < tamanho:
            raise OSError('a ligação caiu no meio')

    continuando = os.path.isfile(parte)
    insistir(uma_vez)
    if continuando and not certo(parte, esperado):  # o pedaço guardado de antes estava ruim: baixa do começo
        os.remove(parte)
        insistir(uma_vez)
    if not certo(parte, esperado):
        os.remove(parte)
        raise OSError('o arquivo %s veio diferente do esperado' % os.path.basename(destino))
    os.replace(parte, destino)


class PacoteRemoto(io.RawIOBase):
    """Um .whl (zip) na internet lido aos pedaços, para não baixar os 35 MB inteiros."""
    BLOCO = 1 << 18

    def __init__(self, url):
        self.url, self.pos, self.blocos, self.baixado = url, 0, {}, 0
        def medir():
            with abrir(url, 0, 0) as r:
                if r.status != 206:
                    raise ValueError('o endereço não entrega pedaços do pacote')
                return int(r.headers['Content-Range'].rsplit('/', 1)[1])
        self.tamanho = insistir(medir)

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, desvio, de=0):
        self.pos = desvio + (0 if de == 0 else self.pos if de == 1 else self.tamanho)
        return self.pos

    def _bloco(self, n):
        if n not in self.blocos:
            ini = n * self.BLOCO
            fim = min(ini + self.BLOCO, self.tamanho) - 1

            def pegar():
                with abrir(self.url, ini, fim) as r:
                    dados = r.read()
                if r.status != 206 or len(dados) != fim - ini + 1:
                    raise OSError('a ligação caiu no meio')
                return dados
            self.blocos[n] = insistir(pegar)
            self.baixado += len(self.blocos[n])
        return self.blocos[n]

    def readinto(self, destino):
        if self.pos >= self.tamanho:
            return 0
        n, desvio = divmod(self.pos, self.BLOCO)
        dados = self._bloco(n)[desvio:desvio + len(destino)]
        destino[:len(dados)] = dados
        self.pos += len(dados)
        return len(dados)


def trocar_pasta(nova, final):
    """Põe a pasta pronta no lugar de uma vez: nunca fica uma pronúncia pela metade."""
    velha = final + '.velha'
    shutil.rmtree(velha, ignore_errors=True)
    if os.path.isdir(final):
        os.rename(final, velha)
    os.rename(nova, final)
    shutil.rmtree(velha, ignore_errors=True)


def pronuncia():
    final = os.path.join(PASTA, 'espeak-ng-data')
    if all(certo(os.path.join(final, n), s) for n, s in PRONUNCIA.items()):
        return
    nova = final + '.nova'
    shutil.rmtree(nova, ignore_errors=True)
    try:
        diz('Baixando a pronúncia do português (menos de 2 MB)...')
        remoto = PacoteRemoto(PACOTE)
        with zipfile.ZipFile(io.BufferedReader(remoto)) as z:
            for nome, esperado in PRONUNCIA.items():
                dados = z.read('piper_tts/espeak-ng-data/' + nome)
                if hashlib.sha256(dados).hexdigest() != esperado:
                    raise ValueError('a pronúncia (%s) veio diferente do esperado' % nome)
                caminho = os.path.join(nova, *nome.split('/'))
                os.makedirs(os.path.dirname(caminho), exist_ok=True)
                with open(caminho, 'wb') as f:
                    f.write(dados)
        trocar_pasta(nova, final)
    except (OSError, ValueError, KeyError, http.client.HTTPException, zipfile.BadZipFile) as e:
        shutil.rmtree(nova, ignore_errors=True)
        if os.path.isfile(os.path.join(final, 'phontab')) and os.path.isfile(os.path.join(final, 'pt_dict')):
            diz('Não deu para atualizar a pronúncia (%s); fica a que já estava.' % e)
            return
        termux = os.path.join(os.environ.get('PREFIX', '/nao-existe'), 'share', 'espeak-ng-data')
        if not os.path.isfile(os.path.join(termux, 'pt_dict')):
            raise OSError('não consegui baixar a pronúncia: %s' % e)
        diz('Não deu para baixar a pronúncia (%s); usando a que vem no Termux.' % e)
        shutil.copytree(termux, nova)
        trocar_pasta(nova, final)


def principal():
    try:
        os.makedirs(PASTA, exist_ok=True)
        faltam = [a for a in ARQUIVOS if not certo(os.path.join(PASTA, a[0]), a[2])]
        if any(a[1] > 1 << 20 for a in faltam):
            if shutil.disk_usage(PASTA).free < 150 * 10**6:
                raise OSError('falta espaço no celular: a voz precisa de uns 150 MB livres')
            diz('Baixando a voz Faber: 63 MB, só na primeira vez.')
        for nome, tamanho, esperado in faltam:
            baixar(MODELO + nome, os.path.join(PASTA, nome), tamanho, esperado)
        pronuncia()
    except (OSError, ValueError, http.client.HTTPException) as e:
        diz('A voz Faber não ficou pronta: %s.' % e)
        return 1
    diz('Voz Faber pronta.')
    return 0


if __name__ == '__main__':
    sys.exit(principal())
