#!/data/data/com.termux/files/usr/bin/bash
# Instala ou atualiza o LeviBot dentro do Termux, no próprio celular.
# Uso, colado no Termux:
#   curl -fsSL https://raw.githubusercontent.com/samuelbatista04/levibot/main/termux/instalar.sh | bash
REPO="${LEVIBOT_REPO:-samuelbatista04/levibot}"
RAMO="${LEVIBOT_RAMO:-main}"
PASTA="$HOME/robozinho"
PORTA="${ROBOZINHO_PORTA:-8765}"
passo(){ echo; echo "== $1"; }
falhou(){ echo; echo "Deu problema em: $1"; echo "Confira a internet e rode o mesmo comando de novo."; exit 1; }

passo "1/4 Atualizando o Termux (pode levar alguns minutos)"
export DEBIAN_FRONTEND=noninteractive
OPC='-y -o Dpkg::Options::=--force-confnew -o Dpkg::Options::=--force-confdef'
apt-get update || falhou "atualizar a lista de pacotes"
apt-get $OPC full-upgrade || falhou "atualizar o Termux"

passo "2/4 Instalando Python e a voz eSpeak"
apt-get $OPC install python espeak || falhou "instalar Python e eSpeak"

passo "3/4 Baixando o LeviBot"
mkdir -p "$PASTA" "$HOME/.termux/boot"
curl -fsSL "https://github.com/$REPO/archive/refs/heads/$RAMO.tar.gz" \
  | tar -xz --strip-components=1 -C "$PASTA" || falhou "baixar o LeviBot"
chmod +x "$PASTA/termux/"*.sh
# Termux:Boot (opcional): liga o robô sozinho quando o celular liga.
printf '#!/data/data/com.termux/files/usr/bin/bash\nbash "$HOME/robozinho/termux/iniciar.sh"\n' > "$HOME/.termux/boot/robozinho"
chmod +x "$HOME/.termux/boot/robozinho"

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
  echo
  echo "Pronto! Abra no Chrome do celular:  http://127.0.0.1:$PORTA"
  echo "Pode fechar o Termux; o robô continua ligado."
  termux-open-url "http://127.0.0.1:$PORTA" 2>/dev/null || true
else
  echo
  echo "O robô não ligou. Últimas linhas do registro:"
  tail -20 "$PASTA/servidor.log" 2>/dev/null
  exit 1
fi
