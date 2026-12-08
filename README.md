# LeviBot

Um robozinho de tela que conversa por voz com criança pequena e tem joguinhos. O cérebro é o ChatGPT,
ligado pelo login oficial "Continuar com ChatGPT". Roda inteiro num celular Android velho: um
servidorzinho dentro do Termux guarda o login e conversa com o ChatGPT, e a carinha do robô abre no
Chrome do próprio celular.

A ideia é trocar vídeo da internet por brincadeira de verdade: o robô conversa, convida para joguinhos,
puxa brincadeira com o corpo e pede para a criança chamar a família.

Testado num Moto G20 com Android 11.

## O que você precisa

- Um celular Android ligado no Wi-Fi (pode ser um velho, parado na gaveta).
- Uma conta do ChatGPT. O uso conta nos limites do seu plano.
- O app **Termux**, baixado do [F-Droid](https://f-droid.org/packages/com.termux/) ou do
  [GitHub oficial do Termux](https://github.com/termux/termux-app/releases).
- Opcional: o app **Termux:Boot** ([F-Droid](https://f-droid.org/packages/com.termux.boot/)), para o
  robô ligar sozinho quando o celular liga. Depois de instalar, abra o Termux:Boot uma vez.

## Instalar

1. Abra o Termux e cole esta linha:

   ```bash
   curl -fsSL https://raw.githubusercontent.com/samuelbatista04/levibot/main/termux/instalar.sh | bash
   ```

2. Espere aparecer "Pronto!". A primeira vez leva alguns minutos.
3. Abra **http://127.0.0.1:8765** no Chrome do celular.
4. No menu do Chrome, toque em **Adicionar à tela inicial**. O robô vira um app de tela cheia.

Para atualizar, rode a mesma linha de novo.

## Primeiro uso

1. Na carinha do robô, segure o canto de cima, à direita, por 3 segundos. Abre o painel dos pais.
2. Em **Cérebro (ChatGPT)**, toque em **Continuar com ChatGPT** e entre com a sua conta.
3. Escreva quem é a família, o nome do robô e escolha a voz. Toque em **Salvar**.
4. Permita o microfone e a câmera quando o Chrome perguntar.

## Falar com ele

Toque uma vez no botão do microfone (canto de baixo, à direita) ou segure a carinha. Ele fica escutando
e conversando até alguém tocar de novo. Depois de 90 segundos sem ninguém falar, ele para de escutar
sozinho. No painel dá para trocar para "segurar para falar".

## Joguinhos

O botão de quadradinhos (canto de baixo, à esquerda) mostra ou esconde o palco dos joguinhos. No painel
você escolhe quais aparecem.

Cores, contar frutinhas, que número é esse, bolhas, pop it, balões, ovo surpresa, dar frutinha pro robô,
fogos, dança da estátua, dança do sapo, futebol, sons dos bichos, sons dos veículos, quebra-cabeça de
encaixe, piano de cores, piano dos bichos, bateria, robô papagaio, lápis de cor, historinha e hora de
nanar.

Pela voz também funciona: "vamos jogar futebol", "jogo dos carros", "pop it", "ovo surpresa" e outros.

**Músicas.** A dança do sapo e o futebol tocam uma batida própria. Para usar uma música sua, ponha o MP3
em `~/robozinho/sons/musica-sapo.mp3` ou `~/robozinho/sons/musica-futebol.mp3` dentro do Termux.

## Gestos na carinha

| Gesto | O que o robô faz |
|---|---|
| Tocar na boca | Come |
| Esfregar a tela para lá e para cá | Toma banho |
| Passar o dedo devagar | Carinho |
| Três toques rápidos | Gargalhada |
| Tocar num olho | "Ai!" |
| Tocar com ele dormindo | Acorda |
| Segurar o canto de cima, à direita | Painel dos pais |

Se ninguém brinca, ele chama a criança, convida para um joguinho e, aos 5 minutos, tira um cochilo.

## Privacidade

- O login do ChatGPT fica só no celular, numa pasta que só o Termux lê (`~/.robozinho`).
- O servidor só atende o próprio celular (127.0.0.1). Ninguém do Wi-Fi acessa.
- A câmera é processada no próprio celular. Uma foto só vai para o ChatGPT quando alguém pede para ele
  olhar algo.
- O robô não comenta a aparência das pessoas nem tenta reconhecer rostos.
- O que ele anota no caderninho (gostos, palavras novas) fica só no celular. No painel dá para ler,
  corrigir ou apagar.
- A conversa é apagada quando ele dorme.

## Se algo der errado

- O registro fica em `~/robozinho/servidor.log`, dentro do Termux.
- Se o servidor cair, ele volta sozinho em 3 segundos.
- Se a página não abrir, rode a linha de instalação de novo.

## Arquivos

- `index.html`: a carinha inteira (desenhos, toques, sons, voz, joguinhos, conversa e painel).
- `servidor.py`: login do ChatGPT, conversa e voz eSpeak (só a biblioteca padrão do Python).
- `sons/`: gravações dos bichos e dos veículos. Autor e licença de cada uma em `sons/SONS-ORIGEM.md`.
- `termux/instalar.sh` e `termux/iniciar.sh`: instalação e partida automática no celular.
- `manifest.webmanifest`, `sw.js` e os ícones: o que faz virar app.

## Licença

Código sob a licença MIT (arquivo `LICENSE`). Os sons seguem a licença de cada gravação, listada em
`sons/SONS-ORIGEM.md`.

Feito por [@samuelbatista.digital](https://www.instagram.com/samuelbatista.digital/).
