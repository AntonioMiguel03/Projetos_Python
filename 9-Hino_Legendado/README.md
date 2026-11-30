# Hino Nacional Brasileiro — GIF legendado

Player de tela cheia que exibe o GIF da bandeira em **1920×1080 (1080p)** e usa o
arquivo `.lrc` para legendar a tela em sincronia com a música (`mp3`).

O projeto já vem pronto para uso: basta dar **duplo clique em
`HinoNacionalBrasileiro.exe`**.

---

## Arquivos do projeto

| Arquivo | O que é |
| --- | --- |
| `HinoNacionalBrasileiro.exe` | programa final (não precisa de Python instalado) |
| `hino_player.py` | código-fonte do programa |
| `Bandeira_Do_Brasil.gif` | animação de fundo (1920×1080, 10 quadros de 200 ms) |
| `Hino_Nacional_BR.lrc` | letra sincronizada (formato LRC: `[mm:ss.xx]texto`) |
| `Hino_Nacional_Brasileiro.mp3` | áudio do hino (3:41) |
| `build.bat` | script que gera o `.exe` novamente |
| `HinoNacionalBrasileiro.spec` | receita do PyInstaller usada no build |
| `requirements.txt` | dependências para rodar/gerar a partir do código |

---

## Como usar

**Forma mais simples:** duplo clique em `HinoNacionalBrasileiro.exe`.

O programa abre em tela cheia, começa a tocar o hino e mostra a bandeira com a
letra aparecendo linha por linha, na hora certa.

### Teclas

| Tecla | Ação |
| --- | --- |
| `ESC` | sair do programa |
| `ESPAÇO` | pausar / continuar (áudio e letra juntos) |
| `F` ou duplo clique | alternar tela cheia / janela |
| `R` | reiniciar do começo |

### Opções de linha de comando

```bat
HinoNacionalBrasileiro.exe                :: tela cheia + áudio (padrão)
HinoNacionalBrasileiro.exe --windowed     :: abre em janela
HinoNacionalBrasileiro.exe --no-audio     :: só GIF + letra, sem som
HinoNacionalBrasileiro.exe --gif "outro.gif" --lrc "outra.lrc" --audio "outra.mp3"
HinoNacionalBrasileiro.exe --snapshot preview.png --at 25
```

`--snapshot` gera uma imagem PNG de um instante da apresentação (útil para
conferir o layout sem abrir a janela) e `--at` escolhe o segundo.

Rodando direto pelo código-fonte:

```bat
pip install -r requirements.txt
python hino_player.py
```

---

## Como o programa funciona

O programa é um único arquivo (`hino_player.py`) dividido em etapas bem
separadas:

### 1. Encontra os arquivos

`app_dir()` / `bundle_dir()` localizam a pasta do `.exe` (ou do `.py`) e a pasta
temporária onde o PyInstaller extrai os arquivos embutidos. A busca tenta, nesta
ordem: caminho informado na linha de comando → pasta do executável → pasta atual
→ recursos embutidos no `.exe`. Se nenhum nome for passado, ele pega o primeiro
`.gif`, `.lrc` e áudio que encontrar. Isso permite tanto editar o `.lrc` do lado
do `.exe` (tem prioridade) quanto levar o `.exe` sozinho para outro PC.

### 2. Lê e interpreta o `.lrc`

`parse_lrc()` lê o arquivo (UTF-8, com fallback para cp1252/latin-1) e entende:

- carimbos de tempo `[mm:ss.xx]` (aceita `.`, `,` ou `:` nos centésimos);
- várias marcações na mesma linha;
- a tag `[offset:+/-ms]`;
- tags de metadados (`[ar:]`, `[ti:]`, `[al:]`, etc.) são ignoradas;
- marcações de tempo internas do tipo `<mm:ss.xx>` são removidas.

O resultado é uma lista ordenada de `(tempo, texto)`. A cada quadro da interface,
`lyric_state()` descobre, por busca linear na lista, qual é a **linha atual** e a
**próxima linha**. A última linha permanece 10 segundos na tela e depois some,
deixando o trecho instrumental final só com a bandeira.

### 3. Carrega e prepara o GIF

`load_animation()` percorre os quadros com o `ImageSequence` do Pillow, converte
cada um para RGB, ajusta para o tamanho do conteúdo (recorte centralizado, 16:9)
e guarda a duração de cada quadro lida do próprio GIF (aqui: 200 ms). A soma das
durações define o ciclo da animação, então o GIF continua em loop
independentemente do tempo da música.

Durante o carregamento, cada quadro recebe uma **camada fixa** (`Compositor`):

- gradiente escuro no topo e, principalmente, na parte de baixo (onde fica a
  letra), para dar contraste sem esconder a bandeira;
- painel translúcido com borda dourada;
- cabeçalho `HINO NACIONAL BRASILEIRO` com espaçamento entre letras e um filete
  dourado.

Essa camada é calculada **uma única vez** e composta nos 10 quadros na memória
(10 × 1920×1080 RGB), evitando recalcular o degradê a cada quadro exibido.

### 4. Relógio de reprodução (sincronia)

`MciAudio` conversa com a API **MCI** do Windows (`winmm.dll`) via `ctypes`:
abre o arquivo com `open ... type mpegvideo`, pede o tempo em milissegundos,
consulta `status <alias> position` e obtém o tamanho com `status <alias> length`.
É assim que o programa toca o `.mp3` sem instalar nenhuma biblioteca de áudio.

`PlaybackClock` usa essa posição como **relógio mestre**:

- com áudio: o tempo da letra é exatamente a posição do arquivo tocando, então
  pausar o áudio (`pause`) congela a letra e retomar (`play`) continua de onde
  parou; a diferença entre som e legenda fica na casa de poucos milissegundos;
- sem áudio (ou se o MCI falhar): usa `time.perf_counter()` como relógio,
  começando quando a tela aparece.

Ao chegar no fim do áudio, o programa volta ao início automaticamente (`seek`
para 0) e recomeça o ciclo.

### 5. Desenha a legenda

`Compositor.render()` copia o quadro já preparado e desenha, com o Pillow:

- a **linha atual** em branco, negrito, tamanho proporcional à altura da tela
  (≈ 50 px em 1080p), com sombra preta para garantir leitura;
- a **próxima linha** menor, em cinza-azulado, como prévia;
- um aviso discreto no canto superior direito nos primeiros 15 segundos
  (`ESC sair • ESPAÇO pausar • F tela cheia`) e o estado `PAUSADO`.

As fontes são carregadas de `C:\Windows\Fonts` (Segoe UI Bold, com fallback para
Arial/Calibri e, no limite, para a fonte interna do Pillow), com cache por
tamanho. `_fit()` reduz o tamanho em passos de 2 px se a linha passar de 86% da
largura, para nenhuma frase vazar do painel.

O texto é desenhado **dentro da imagem** (não como widget do Tk), o que garante
tipografia consistente, sombra suave e nenhum "piscar" de fonte ao trocar de
linha.

### 6. Exibe na tela

A interface é um `tkinter.Canvas` preto:

- a imagem 16:9 é colocada no centro, em no máximo **1920×1080** — em telas
  menores ela é reduzida proporcionalmente e sobram faixas pretas (letterbox);
- uma barra de progresso dourada de 4–5 px corre no rodapé;
- o loop de atualização roda a 20 fps (`--fps` ajusta). Para economizar CPU, a
  imagem só é recomposta quando muda o quadro do GIF, a linha da letra ou o
  aviso; a barra de progresso é atualizada separadamente (é um item do Canvas,
  não exige redesenhar a imagem);
- o cursor do mouse se esconde depois de 2,5 s parado.

### 7. Empacotamento

O `.exe` é gerado pelo **PyInstaller** em modo `--onefile --noconsole`: o
interpretador Python, o Pillow, o Tkinter e os três arquivos de mídia vão
embutidos em um único executável. Na inicialização, o PyInstaller extrai essa
mídia para uma pasta temporária. Se existir um `.gif` / `.lrc` / `.mp3` ao lado
do `.exe`, esse arquivo tem prioridade (bom para trocar a letra sem recompilar).

---

## Bibliotecas usadas

| Biblioteca | Versão usada | Para que serve |
| --- | --- | --- |
| **Pillow** (`PIL`) | 13.0.0 | ler os quadros do GIF (`ImageSequence`), redimensionar (`ImageOps`), desenhar degradê, painel, texto e sombra (`ImageDraw`, `ImageFont`) e converter a imagem para o Tk (`ImageTk`) |
| **Tkinter** | 9.0 (vem com o Python) | janela, tela cheia, Canvas, eventos de teclado e barra de progresso |
| **ctypes + winmm (MCI)** | stdlib + `winmm.dll` | tocar o `.mp3` e consultar a posição/tamanho do áudio nativamente no Windows, sem dependência externa |
| **PyInstaller** | 6.22.3 | gerar o `.exe` (não é usado em tempo de execução) |

Também são usados módulos da biblioteca padrão: `argparse` (linha de comando),
`re` (parser do LRC), `time` (relógio), `dataclasses`, `pathlib`, `os` e `sys`.

Versões de referência: Python 3.15, Pillow 13.0.0, PyInstaller 6.22.3, Windows
10/11.

---

## Como gerar o `.exe` novamente

```bat
pip install -r requirements.txt
build.bat
```

O script roda:

```bat
python -m PyInstaller --noconfirm --clean --onefile --noconsole ^
  --name HinoNacionalBrasileiro ^
  --add-data "Bandeira_Do_Brasil.gif;." ^
  --add-data "Hino_Nacional_BR.lrc;." ^
  --add-data "Hino_Nacional_Brasileiro.mp3;." ^
  hino_player.py
```

e copia `dist\HinoNacionalBrasileiro.exe` para a pasta do projeto.

---

## Observações e limitações

- A sincronia depende do `.lrc` estar ajustado ao `.mp3`; o arquivo atual já
  está (primeira linha em 18 s, última em 2:40).
- O áudio usa o MCI do Windows: funciona com os formatos que o sistema toca
  (`.mp3`, `.wav`, `.wma`, ...). Se o áudio não abrir, o programa continua
  mostrando GIF + letra com relógio interno.
- O conteúdo é limitado a 1080p: em monitores 1440p/4K a imagem fica nítida no
  tamanho nativo, centralizada. Em telas menores o conjunto é reduzido mantendo
  a proporção 16:9.
- Se você trocar o `.gif` por um com outra proporção, ele é recortado no centro
  para preencher o quadro 16:9.
- `--snapshot` gera a imagem de conferência sem abrir janela:
  `HinoNacionalBrasileiro.exe --snapshot preview.png --at 24.5`.
