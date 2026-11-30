# Hino Nacional Brasileiro — GIF legendado

Player de tela cheia que exibe o GIF da bandeira em **1920×1080 (1080p)** e usa o
arquivo `.lrc` para legendar a tela em sincronia com a música (`mp3`).

O projeto já vem pronto para uso: basta dar **duplo clique em
`HinoNacionalBrasileiro.exe`**.

---

## Arquivos do projeto

| Arquivo | O que é |
| --- | --- |
| `HinoNacionalBrasileiro.exe` | programa final (não precisa de Python instalado) — **gerado no build, não versionado**; baixe na página de *Releases* |
| `hino_player.py` | código-fonte do programa |
| `Bandeira_Do_Brasil.gif` | animação de fundo (1920×1080, 10 quadros de 200 ms) |
| `Hino_Nacional_BR.lrc` | letra sincronizada (formato LRC: `[mm:ss.xx]texto`) |
| `Hino_Nacional_Brasileiro.mp3` | áudio do hino (3:41) |
| `build.bat` | script que gera o `.exe` novamente |
| `HinoNacionalBrasileiro.spec` | receita do PyInstaller (com os `excludes` que enxugam o binário) |
| `tools/optimize_assets.py` | gera `assets/` com o mp3 em 128 kbps (usado no build) |
| `tools/test_window.ps1` | teste que confere se a imagem aparece na janela (não só o áudio) |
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

O resultado final fica em **20,20 MiB** (antes eram 30,41 MiB). O executável
**não entra no repositório**: ele é publicado como anexo de *Release* (veja
abaixo).

> O executável saiu de **30,41 MiB para 20,20 MiB** com um conjunto de cortes
> medidos um a um. O passo a passo — e o que foi testado e descartado — está na
> seção [Como o `.exe` foi reduzido](#como-o-exe-foi-reduzido).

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

O script faz quatro coisas:

```bat
python -m pip install --upgrade --quiet pillow pyinstaller   :: dependencias
python tools\optimize_assets.py                              :: mp3/gif em assets\
python -m PyInstaller --noconfirm --clean HinoNacionalBrasileiro.spec
copy /Y "dist\HinoNacionalBrasileiro.exe" "HinoNacionalBrasileiro.exe"
```

A receita fica no `.spec` (com os `excludes` que enxugam o binário), e não mais
numa linha de comando. Para voltar ao build "puro", apague a pasta `assets\`.

### Como executar o `build.bat`

Três formas, todas equivalentes. Nos exemplos, troque `user_name` pelo nome do
seu usuário do Windows.

**1. Duplo clique** no Explorador de Arquivos. Funciona: o script termina com
`pause`, então a janela espera uma tecla e você consegue ler o resultado — ou o
erro, se o build falhar.

**2. Prompt de Comando (cmd)**, de qualquer pasta:

```bat
cmd /c "C:\Users\user_name\Desktop\Hino_Do_Brasil\build.bat"
```

Ou já dentro da pasta do projeto:

```bat
cd /d "C:\Users\user_name\Desktop\Hino_Do_Brasil"
build.bat
```

**3. PowerShell** — aqui o `.\` na frente é **obrigatório**:

```powershell
cd "C:\Users\user_name\Desktop\Hino_Do_Brasil"
.\build.bat
```

Sem o `.\`, o PowerShell não executa arquivos do diretório atual (medida de
segurança: ele só procura programas no `PATH`) e responde com um erro do tipo
`O termo 'build.bat' não é reconhecido como nome de cmdlet...`. O cmd não tem
essa restrição — lá `build.bat` sozinho já funciona.

O `cd` é dispensável se você chamar pelo caminho completo. E não importa de onde
o script é chamado: ele começa com `cd /d "%~dp0"`, que o posiciona na própria
pasta antes de qualquer comando.

Pré-requisitos: `python` no `PATH` (o script instala Pillow e PyInstaller
sozinho) e, para o `.exe` sair com ~20 MiB, o `ffmpeg` instalado — sem ele o
otimizador copia o mp3 original e o binário volta a ~30 MiB.

Opções úteis do otimizador:

```bat
python tools\optimize_assets.py --mp3-bitrate 96     :: arquivo ainda menor
python tools\optimize_assets.py --gif-colors 64      :: GIF com 64 cores (~0,6 MiB)
python tools\optimize_assets.py --force              :: refazer tudo
```

### Como testar o resultado

O `--snapshot` confere só a composição da imagem (salva um PNG) e **não** passa
pelo Tk — ele continuaria "passando" com a janela preta. Para testar a interface
de verdade:

```bat
powershell -ExecutionPolicy Bypass -File tools\test_window.ps1
```

O script abre o `.exe`, captura a janela via `PrintWindow` e confere se há
pixels da bandeira (verde ≥ 15%) e da moldura (dourado ≥ 0,5%). Uma janela preta
reprova. Saída esperada:

```
janela 1536x960 | verde 31,2% | dourado 2,7%
OK: a imagem esta sendo desenhada na janela
```

---

## Como o `.exe` foi reduzido

**30,41 MiB → 20,20 MiB (−33,6%)** sem remover nenhuma funcionalidade. Nada do
programa foi cortado: só deixou de ser empacotado o que ele **nunca usava**, e o
áudio foi re-encodado num bitrate honesto.

Este é o registro do que foi feito, com números medidos no próprio binário — dá
para repetir, auditar ou desfazer.

### De onde vinha o peso (`.exe` original)

Medido lendo o arquivo do PyInstaller, ordenado pelo tamanho **comprimido**:

| Item | Tamanho | O que era | Destino |
| --- | ---: | --- | --- |
| `Hino_Nacional_Brasileiro.mp3` | 5,20 MiB | áudio em **320 kbps** | re-encodado a 128 kbps |
| `Bandeira_Do_Brasil.gif` | 4,87 MiB | animação de fundo | mantido (GIF já é comprimido) |
| `PIL/_avif…pyd` | **4,12 MiB** | decodificador **AVIF** do Pillow | excluído |
| `python315.dll` | 2,97 MiB | interpretador Python | mantido (é o programa) |
| `PYZ.pyz` | 2,50 MiB | biblioteca padrão do Python | aparado |
| `libcrypto-3.dll` | **1,99 MiB** | OpenSSL, vinha junto do AVIF | excluído |
| `tcl90.dll` | 1,97 MiB | Tcl (base do Tkinter) | mantido |
| `tcl9tk90.dll` | 1,06 MiB | Tk (janela/Canvas) | mantido |
| `PIL/_imaging…pyd` | 0,98 MiB | núcleo do Pillow | mantido |
| `PIL/_imagingft…pyd` | 0,98 MiB | renderização de fonte do Pillow | mantido |
| `libssl-3.dll` | 0,46 MiB | OpenSSL | excluído |
| `unicodedata.pyd` | 0,32 MiB | tabelas Unicode | mantido |
| `_zstd`, `_decimal`, `pyexpat`, `_lzma`, `_bz2`… | ~0,6 MiB | stdlib não usada | excluídos |

### Resumo das mudanças

| # | Mudança | Onde | Ganho no `.exe` |
| --- | --- | --- | ---: |
| 1 | `excludes` de módulos no build | `HinoNacionalBrasileiro.spec` | **−8,3 MiB** |
| 2 | Áudio 320 → 128 kbps | `tools/optimize_assets.py` → `assets/` | **−1,9 MiB** |
| 3 | `upx=False` (era `True`) | `HinoNacionalBrasileiro.spec` | 0 (evita antivírus) |
| 4 | `build.bat` passou a usar o `.spec` | `build.bat` | — |
| 5 | `assets/` no `.gitignore` | `.gitignore` | — |

> Os valores acima são a diferença **dentro do `.exe`**, que é comprimido — não o
> tamanho dos arquivos soltos. O `.mp3`, por exemplo, cai 5,1 MiB no disco mas só
> 1,9 MiB dentro do executável.

### 1. Módulos excluídos no `.spec`

O PyInstaller empacota **tudo que o Pillow pode importar**, inclusive decodificadores
que o programa nunca chama. A lista `excludes` do `.spec` remove:

| Grupo | Módulos | Por quê |
| --- | --- | --- |
| Plugins do Pillow | `PIL._avif`, `PIL.AvifImagePlugin`, `PIL._webp`, `PIL.WebPImagePlugin`, `PIL.ImageCms`, `PIL._imagingcms`, `PIL.ImageQt`, `PIL.ImageShow` | o programa só lê **GIF** e desenha com `ImageDraw`/`ImageFont` |
| Rede/cripto | `ssl`, `_ssl`, `hashlib`, `_hashlib` | o app não acessa rede; sair `_ssl`/`_hashlib` derruba o `libcrypto`/`libssl` junto |
| Ferramentas de dev | `unittest`, `doctest`, `pydoc`, `pdb`, `lib2to3`, `distutils`, `setuptools`, `pkg_resources`, `pip` | não são usados em tempo de execução |
| stdlib ociosa | `email`, `http`, `urllib`, `xml`, `pyexpat`, `_elementtree`, `sqlite3`, `_sqlite3`, `bz2`, `_bz2`, `lzma`, `_lzma`, `decimal`, `_decimal`, `_zstd`, `compression.zstd`, `multiprocessing`, `_multiprocessing`, `test` | nenhum é importado pelo programa |

O maior ganho vem em cascata: tirar o **AVIF** (4,12 MiB) tira também o
`libcrypto`/`libssl` (2,45 MiB) que ele arrastava — 6,6 MiB de uma vez.

Contando o enxugamento da `PYZ.pyz` (0,65 MiB) e dos módulos nativos soltos
(`_zstd`, `_decimal`, `_lzma`, `_bz2`, `pyexpat`…, 0,66 MiB), os `excludes`
respondem por **8,3 MiB** dos 10,2 MiB economizados:

| Origem do corte | MiB |
| --- | ---: |
| Pillow: AVIF + WebP + CMS removidos | 4,44 |
| OpenSSL: `_ssl`, `_hashlib`, `libssl`, `libcrypto` | 2,57 |
| Módulos nativos da stdlib | 0,66 |
| `PYZ.pyz` aparado | 0,65 |
| mp3 320 → 128 kbps | 1,90 |
| `_imagingtk` devolvido (necessário) | −0,01 |
| **Total** | **10,21** |

### 2. Áudio em 128 kbps

O `.mp3` original estava em **320 kbps** (8,45 MiB) para uma faixa de 3min41s.
`tools/optimize_assets.py` gera uma cópia a **128 kbps** (3,38 MiB) em `assets/`,
que o `.spec` usa com prioridade. Os originais **nunca são sobrescritos**.

Como o `.mp3` já é um formato comprimido, o deflate do `.exe` só consegue
reduzi-lo de 5,20 MiB para 3,30 MiB — por isso o ganho no executável é de
**1,9 MiB**, e não dos 5,1 MiB do arquivo em disco.

- Se o `ffmpeg` não estiver instalado, o script copia o original — o build
  continua funcionando, só volta a ficar maior.
- `--mp3-bitrate 96` desce para 2,53 MiB; `--mp3-bitrate 192` sobe para ~5,1 MiB.

### 3. UPX: testado e descartado

O `.spec` já vinha com `upx=True`, então instalei o UPX 5.3.1 e comparei:

| Build | Tamanho |
| --- | ---: |
| sem UPX | 20,19 MiB |
| com UPX (comprimiu `python315.dll`, `_imaging`, `_ctypes`, `tcl90`…) | **20,19 MiB** |

Ganho **zero**: o `.exe` do PyInstaller já é um arquivo com deflate, então
comprimir as DLLs antes não empilha. Como UPX só aumentaria a chance de
falso-positivo de antivírus, ficou **`upx=False`**.

### 4. GIF: testado e descartado

GIF é LZW e já vem comprimido; regravar quase não muda o tamanho e degrada cor:

| Tentativa | Tamanho | Veredito |
| --- | ---: | --- |
| original 1920×1080 | 4,87 MiB | — |
| 256 cores + `optimize` | 4,87 MiB | empata |
| 128 cores | 4,75 MiB | −2,5% e perde degradê |
| 64 cores | 4,25 MiB | −13%, perda visível |
| 1280×720 reescalado | 5,18 MiB | **pior** (ruído do upscale) |

Por isso o script apenas **copia** o GIF.

### 5. A armadilha: janela preta, só com áudio

A primeira versão enxuta também excluía `PIL._imagingtk` (7,8 KB). O resultado:
tela preta e áudio normal.

`_imagingtk` é quem registra o comando Tcl `PyImagingPhoto`, chamado por
`ImageTk.PhotoImage.paste()` para pintar cada quadro no Canvas. Sem ele, o
`paste()` caía num `ImportError` a cada quadro, o loop de desenho engolia a
exceção e nada aparecia.

O `--snapshot` **não detecta** esse tipo de falha, porque ele salva um PNG sem
passar pelo Tk. A correção foi manter o módulo no pacote (**+7,8 KB**) e criar
`tools/test_window.ps1`, que abre o `.exe` e confere os pixels da janela real.

### Composição final

| Grupo | Tamanho | Fatia |
| --- | ---: | ---: |
| `Bandeira_Do_Brasil.gif` | 4,87 MiB | 24% |
| `Hino_Nacional_Brasileiro.mp3` | 3,30 MiB | 16% |
| Tcl/Tk (`tcl90.dll`, `tcl9tk90.dll`) | 3,03 MiB | 15% |
| `python315.dll` | 2,97 MiB | 15% |
| Pillow (`_imaging`, `_imagingft`) | 1,96 MiB | 10% |
| `PYZ.pyz` + `base_library.zip` | 2,25 MiB | 11% |
| resto (ucrtbase, ctypes, zlib…) | ~1,8 MiB | 9% |
| **Total** | **20,20 MiB** | 100% |

### Como reproduzir e verificar

```bat
build.bat                                        :: gera assets/ e compila
powershell -ExecutionPolicy Bypass -File tools\test_window.ps1
for %f in (HinoNacionalBrasileiro.exe) do @echo %~zf bytes
```

Para **desfazer o corte do áudio**, apague a pasta `assets\` e rode `build.bat`
de novo: o `.spec` volta a embutir os arquivos originais.

### Se precisar de mais

O próximo passo com ganho real é trocar o `.gif` por **WebP animado** — o Pillow
lê com o mesmo `ImageSequence`:

| Formato | 1920×1080, 10 quadros |
| --- | ---: |
| GIF atual | 4,87 MiB |
| WebP q80 | **1,61 MiB** |
| WebP q90 | 3,21 MiB |

Seria **−3,3 MiB** (`.exe` em ~16,9 MiB) e ainda ganharia cor de 24 bits em vez
de 256 cores. Não foi feito porque muda o formato da mídia do projeto; o
`hino_player.py` precisaria aceitar `.webp` na busca do fundo.

---

## Publicando no GitHub

O repositório carrega **somente o código e as mídias** (`.py`, `.bat`, `.spec`,
`.lrc`, `.mp3`, `.gif`). O `.exe` fica de fora via `.gitignore` e é distribuído
como anexo de *Release* — o GitHub aceita até 2 GB por arquivo em Releases, e
isso não engorda nem a história nem o clone do repositório.

### Opção A — automático (recomendado)

O workflow `.github/workflows/build-release.yml` compila o `.exe` num runner
Windows e o anexa ao Release. Para publicar uma versão:

```bat
git tag v1.0.0
git push origin v1.0.0
```

Em ~2 minutos o arquivo aparece em **Releases → v1.0.0**. Também é possível
rodar manualmente em **Actions → Build e Release → Run workflow**; nesse caso o
`.exe` fica nos *artifacts* do build (útil para testar sem criar tag).

### Opção B — manual

1. Rode `build.bat` na sua máquina.
2. No GitHub, abra **Releases → Draft a new release**, escolha/crie a tag
   (ex.: `v1.0.0`).
3. Arraste `HinoNacionalBrasileiro.exe` para a área de anexos e publique.

### Se o `.exe` já foi commitado antes

Remova-o do índice do Git (o arquivo continua no disco):

```bat
git rm --cached HinoNacionalBrasileiro.exe
git commit -m "Remove o executavel do versionamento (vai em Releases)"
```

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
