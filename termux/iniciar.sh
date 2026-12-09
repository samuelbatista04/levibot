#!/data/data/com.termux/files/usr/bin/bash
# Liga o Robozinho no celular. O Termux:Boot chama este arquivo sozinho quando o celular liga.
# Se o servidor cair, ele volta em 3 segundos.
termux-wake-lock
cd "$HOME/robozinho" || exit 1
mv -f servidor.log servidor.log.1 2>/dev/null
while true; do
  echo "== $(date '+%d/%m/%Y %H:%M:%S') ligando o servidor" >> servidor.log
  python "$HOME/robozinho/servidor.py" >> servidor.log 2>&1
  echo "== $(date '+%d/%m/%Y %H:%M:%S') o servidor parou (código $?)" >> servidor.log
  sleep 3
done
