#!/data/data/com.termux/files/usr/bin/bash
# Instala ou atualiza o LeviBot dentro do Termux, no próprio celular.
# Uso, colado no Termux:
#   curl -fsSL https://raw.githubusercontent.com/samuelbatista04/levibot/main/termux/instalar.sh | bash
# Rodar a mesma linha de novo atualiza o robô em poucos segundos: o Termux só é atualizado por inteiro
# na primeira vez (para forçar, cole COMPLETO=1 antes do bash: ... | COMPLETO=1 bash).
# Para quem desenvolve: com ORIGEM=http://endereço, o pacote robozinho.tar.gz vem desse endereço em vez
# do GitHub (por exemplo, um computador ligado pelo cabo USB com adb reverse), cada passo é avisado em
# ORIGEM/passo/<nome> e nenhuma aba nova é aberta no Chrome.
REPO="${LEVIBOT_REPO:-samuelbatista04/levibot}"
RAMO="${LEVIBOT_RAMO:-main}"
PASTA="$HOME/robozinho"
PORTA="${ROBOZINHO_PORTA:-8765}"
passo(){ echo; echo "== $1"; }
avisa(){ [ -n "$ORIGEM" ] && curl -fsS -o /dev/null "$ORIGEM/passo/$1" 2>/dev/null; true; }
falhou(){ avisa "falhou-$2"; echo; echo "Deu problema em: $1"; echo "Confira a internet e rode o mesmo comando de novo."; exit 1; }

avisa comecou
export DEBIAN_FRONTEND=noninteractive
OPC='-y -o Dpkg::Options::=--force-confnew -o Dpkg::Options::=--force-confdef'
if command -v python > /dev/null && command -v espeak-ng > /dev/null && [ -z "$COMPLETO" ]; then
  passo "1/4 Python e a voz já estão instalados: atualizando só o robô"
  avisa pacotes-ja-instalados
else
  passo "1/4 Atualizando o Termux e instalando Python e a voz (na primeira vez leva alguns minutos)"
  apt-get update || falhou "atualizar a lista de pacotes. Se o Termux veio da Play Store, ele não funciona mais: instale o Termux do F-Droid ou do GitHub" atualizar-lista
  apt-get $OPC full-upgrade || falhou "atualizar o Termux" atualizar-termux
  avisa termux-atualizado
  apt-get $OPC install python espeak || falhou "instalar Python e a voz eSpeak" instalar-pacotes
  avisa pacotes-ok
fi
if espeak-ng --voices=variant 2>/dev/null | grep -qi anika; then avisa voz-ok; else avisa voz-sem-anika; fi
# voz Faber (grátis, gerada no próprio celular): o motor precisa do onnxruntime e do numpy do repositório do Termux.
# Se não der para instalar, o robô funciona do mesmo jeito, com a voz do Google.
tem_motor(){ python -c "import onnxruntime, numpy" 2>/dev/null; }
tem_motor || { apt-get update; apt-get $OPC install python-onnxruntime python-numpy; } || avisa voz-livre-sem-pacote

passo "2/4 Baixando o LeviBot"
mkdir -p "$PASTA" "$HOME/.termux/boot"
if [ -n "$ORIGEM" ]; then
  curl -fsS "$ORIGEM/robozinho.tar.gz" | tar -xz -C "$PASTA" || falhou "copiar o robô" copiar-robo
else
  curl -fsSL "https://github.com/$REPO/archive/refs/heads/$RAMO.tar.gz" \
    | tar -xz --strip-components=1 -C "$PASTA" || falhou "baixar o LeviBot" baixar
fi
chmod +x "$PASTA/termux/"*.sh
# Termux:Boot (opcional): liga o robô sozinho quando o celular liga.
printf '#!/data/data/com.termux/files/usr/bin/bash\nbash "$HOME/robozinho/termux/iniciar.sh"\n' > "$HOME/.termux/boot/robozinho"
chmod +x "$HOME/.termux/boot/robozinho"
avisa copiou

passo "3/4 Preparando a voz do robô"
# Os arquivos da voz (modelo e pronúncia) vêm das fontes oficiais e ficam em ~/.robozinho/voz-piper. Depois da primeira
# vez este passo só confere. Se algo der errado aqui, a instalação segue.
if ! tem_motor; then
  VOZ=falta; avisa voz-faber-sem-motor
  echo "   Este celular não aceitou o motor da voz Faber."
elif python "$PASTA/termux/baixar_voz.py" < /dev/null; then
  VOZ=ok; avisa voz-faber-ok
else
  VOZ=falta; avisa voz-faber-falhou
fi

passo "4/4 Ligando o robô"
pkill -f 'robozinho/termux/iniciar.sh' 2>/dev/null
pkill -f 'robozinho/servidor.py' 2>/dev/null
sleep 1
nohup bash "$PASTA/termux/iniciar.sh" > /dev/null 2>&1 &
for i in 1 2 3 4 5 6 7 8 9 10; do
  sleep 1
  curl -fsS -o /dev/null "http://127.0.0.1:$PORTA/" 2>/dev/null && break
done
if curl -fsS -o /dev/null "http://127.0.0.1:$PORTA/" 2>/dev/null; then
  avisa servidor-ligado
  echo
  echo "Pronto! Abra no Chrome do celular:  http://127.0.0.1:$PORTA"
  echo "Na primeira vez, o painel dos pais abre sozinho e mostra os três passos para configurar."
  echo "Pode fechar o Termux; o robô continua ligado."
  if [ "$VOZ" != ok ]; then
    echo
    echo "Por enquanto ele fala com a voz do Google. Para tentar a voz Faber outra vez, cole a mesma linha de novo."
  fi
  [ -z "$ORIGEM" ] && { termux-open-url "http://127.0.0.1:$PORTA" 2>/dev/null || true; }
else
  avisa falhou-servidor
  echo
  echo "O robô não ligou. Últimas linhas do registro:"
  tail -20 "$PASTA/servidor.log" 2>/dev/null
  exit 1
fi
