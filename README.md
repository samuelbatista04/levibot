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
  [GitHub oficial do Termux](https://github.com/termux/termux-app/releases). **O Termux da Play Store
  não serve**: ele parou de ser atualizado e não instala mais nada. Se você já tem ele, desinstale antes.
- Opcional: o app **Termux:Boot** ([F-Droid](https://f-droid.org/packages/com.termux.boot/)), para o
  robô ligar sozinho quando o celular liga. Depois de instalar, abra o Termux:Boot uma vez.

## Instalar

1. Abra o Termux e cole esta linha:

   ```bash
   curl -fsSL https://raw.githubusercontent.com/samuelbatista04/levibot/main/termux/instalar.sh | bash
   ```

   Se o Termux perguntar alguma coisa durante a instalação, aperte Enter.
2. Espere aparecer "Pronto!". A primeira vez leva alguns minutos; o Chrome abre o robô sozinho no fim.
3. No menu do Chrome (os três pontinhos), toque em **Adicionar à tela inicial**. O robô vira um app de
   tela cheia, com ícone próprio.

**Para atualizar**, cole a mesma linha de novo. Da segunda vez em diante leva poucos segundos, e nada
do que você configurou se perde.

## Primeiro uso

Na primeira vez, o **painel dos pais abre sozinho** com três passos:

1. Toque em **Continuar com ChatGPT** e entre com a sua conta.
2. Em **Família**, escreva quem mora na casa e quem é a criança (por exemplo, "Ana, filha, 3 anos,
   adora gatos" numa linha e "João, o papai" na outra). Dá para escolher também o nome do robô e a voz.
3. Toque em **Salvar**, no fim da página. Quando o Chrome pedir o microfone (e a câmera, se você ligar),
   toque em **Permitir**.

Sem o ChatGPT os joguinhos funcionam; só a conversa precisa dele. Para abrir o painel de novo, segure o
canto de cima, à direita, por 3 segundos. Dá para pôr uma senha nele.

## Falar com ele

Toque uma vez no botão do microfone (canto de baixo, à direita) ou segure a carinha. Ele fica escutando
e conversando até alguém tocar de novo. Depois de 90 segundos sem ninguém falar, ele para de escutar
sozinho. No painel dá para trocar para "segurar para falar".

## Joguinhos

O botão de quadradinhos (canto de baixo, à esquerda) mostra ou esconde o palco dos joguinhos. Quando eles
não cabem numa tela só, o menu vira páginas: as setinhas embaixo (ou arrastar o dedo para o lado) trocam
de página. No painel você escolhe quais aparecem.

Gatinhos, cores, contar frutinhas, que número é esse, bolhas, pop it, balões, ovo surpresa, dar frutinha
pro robô, fogos, dança da estátua, dança do sapo, futebol, sons dos bichos, sons dos veículos,
quebra-cabeça de encaixe, piano de cores, piano dos bichos, bateria, imitador de vozes, lápis de cor,
historinha e hora de nanar.

- **Gatinhos:** doze fotos de gatos de verdade (filhote, ninhada, siamês, gato preto, ronronando,
  comendo, dormindo, gato bravo, gatos brigando e outros). Cada foto toca uma gravação real daquele gato,
  sorteada entre várias, e o robô vira um gatinho.
- **Imitador de vozes:** a criança fala e o robô repete com voz de gás hélio, esquilo, ET, robô,
  tartaruga ou eco. Tocar num dos botões repete a última frase naquela voz. A gravação não sai do celular.

Pela voz também funciona: "vamos jogar futebol", "jogo dos carros", "sons dos gatos", "faz voz de ET",
"pop it", "ovo surpresa" e outros.

**Músicas.** A dança do sapo e o futebol tocam uma batida própria. Para usar uma música sua, ponha o MP3
em `~/robozinho/sons/musica-sapo.mp3` ou `~/robozinho/sons/musica-futebol.mp3` dentro do Termux.

## Gestos na carinha

| Gesto | O que o robô faz |
|---|---|
| Tocar na boca | Come |
| Esfregar a tela para lá e para cá | Toma banho |
| Passar o dedo devagar | Carinho |
| Vários toques rápidos | Cócegas: ele ri, se contorce e pede para parar |
| Tocar num olho | "Ai!" |
| Tocar com ele dormindo | Acorda |
| Segurar o canto de cima, à direita | Painel dos pais |

Se ninguém brinca, ele chama a criança, convida para um joguinho e, aos 5 minutos, tira um cochilo.

## Trapalhadas

Sozinho, de vez em quando, ele apronta uma, e a criança pode entrar na brincadeira tocando na tela:

- **Soluço:** dá pulinhos a cada "hic", prende o fôlego e estufa as bochechas, e escapa mesmo assim. Um
  toque é o susto que faz passar.
- **Espirro:** uma peninha cai devagar até o nariz, ele fica vesgo, "a... a..." e espirra tão forte que a
  carinha voa para o canto e volta envergonhada. Tocar com a pena no nariz faz espirrar na hora.
- **Cochilo pescando:** a cabeça cai devagar, levanta num tranco, até despencar; ele acorda assustado e
  disfarça. Um toque acorda.
- **Bola de chiclete:** a bola cresce até estourar na cara e deixar tudo grudado. Um toque estoura antes.
- **Mosca atrevida:** pousa no olho, ele sopra, ela volta no outro olho. Um toque perto dela espanta.

## Visual e voz

No painel dá para escolher o desenho da carinha: tela lisa (o padrão, com movimento suave a 60 quadros),
retrô 8-bit (escuro ou claro) e 16 bits.

A voz é a **Faber** (Piper, português do Brasil), gerada no próprio celular, de graça e sem internet: num
Moto G20 cada frase nova sai em menos de 1 segundo. Não precisa fazer nada. A linha de instalação baixa a
voz sozinha na primeira vez (63 MB; prefira o Wi-Fi) e, se a internet cair no meio, continua de onde parou
quando você colar a linha de novo. Se não der certo, a instalação termina do mesmo jeito e ele fala com a
voz do Google até a próxima tentativa.

Os arquivos não fazem parte deste repositório. Eles vêm das fontes oficiais, na hora de instalar: o modelo
de [rhasspy/piper-voices](https://huggingface.co/rhasspy/piper-voices) e a pronúncia do português do pacote
[piper-tts](https://pypi.org/project/piper-tts/) (GPL-3.0). Ficam em `~/.robozinho/voz-piper/`.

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

| O que acontece | O que fazer |
|---|---|
| A instalação para em "atualizar a lista de pacotes" | O Termux veio da Play Store. Desinstale e instale o do F-Droid ou do GitHub. |
| A página não abre ou diz que o servidorzinho não está ligado | Abra o Termux e cole a linha de instalação de novo. |
| Depois de reiniciar o celular o robô não liga sozinho | Instale o Termux:Boot e abra ele uma vez. |
| Ele fala com a voz do Google em vez da Faber | Confira o Wi-Fi e cole a linha de instalação de novo: ela baixa só o que falta. |
| Ele não escuta | Permita o microfone: no Chrome, toque no cadeado da barra de endereço, Permissões. |
| Não sei onde fica o painel | Segure o canto de cima, à direita, por 3 segundos. |

O registro fica em `~/robozinho/servidor.log`, dentro do Termux, com a hora em que o servidor liga e
para. Se o servidor cair, ele volta sozinho em 3 segundos.

**Sem internet** só param a conversa com o ChatGPT e o reconhecimento de fala (que é do Google). Os
joguinhos, as fotos, os sons e as músicas continuam: o Chrome guarda uma cópia deles na primeira vez que
o robô acorda, e funcionam até se o Termux fechar. Se algo não carregar, a página tenta de novo sozinha.

## Arquivos

- `index.html`: a carinha inteira (desenhos, toques, sons, voz, joguinhos, conversa e painel).
- `servidor.py`: login do ChatGPT, conversa e voz (Faber e eSpeak).
- `sons/`: gravações dos bichos, dos veículos e dos gatinhos. Autor e licença de cada uma em
  `sons/SONS-ORIGEM.md`.
- `fotos/`: as fotos dos gatinhos (Pixabay), com autor em `sons/SONS-ORIGEM.md`.
- `termux/instalar.sh` e `termux/iniciar.sh`: instalação e partida automática no celular.
- `termux/baixar_voz.py`: baixa a voz Faber das fontes oficiais e confere cada arquivo (o instalador chama).
- `fonte-pixel.ttf`: a letra pixelada do visual retrô, desenhada para o robô.
- `manifest.webmanifest`, `sw.js` e os ícones: o que faz virar app.

## Licença

Código sob a licença MIT (arquivo `LICENSE`). Os sons seguem a licença de cada gravação e as fotos a
Pixabay Content License, tudo listado em `sons/SONS-ORIGEM.md`.

Feito por [@samuelbatista.digital](https://www.instagram.com/samuelbatista.digital/).
