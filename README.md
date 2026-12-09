# Documentação --- Reprodutor de Áudio e Temporizador

Este projeto contém duas aplicações Python com interface gráfica feita
em **Tkinter**:

1.  **Reprodutor (`reprodutor.py`)** --- testa a abertura de um arquivo
    MP3.
2.  **Temporizador (`Temporizador.py`)** --- realiza uma contagem
    regressiva e abre o mesmo MP3 quando o tempo termina.

As duas aplicações foram preparadas para localizar o arquivo de áudio
externo tanto durante a execução do código Python quanto depois da
compilação com **auto-py-to-exe / PyInstaller**.

------------------------------------------------------------------------

## 1. Reprodutor --- `reprodutor.py`

### Objetivo

O reprodutor é uma aplicação simples: ao clicar no botão **Reproduzir
áudio**, o programa verifica se o arquivo MP3 existe e solicita ao
Windows que o abra no reprodutor de áudio padrão.

### Bibliotecas utilizadas

-   `tkinter`: cria a janela, os textos e o botão.
-   `pathlib.Path`: monta e verifica o caminho do arquivo.
-   `os`: disponibiliza `os.startfile()`, usado para abrir o MP3 no
    Windows.
-   `sys`: permite identificar a execução compilada.

### Como o código funciona

**1. Inicialização da janela**

A classe `Reprodutor` recebe a janela principal (`root`), define o
título e o tamanho da janela e impede que ela seja redimensionada.

**2. Localização do arquivo MP3**

O código identifica primeiro a pasta em que deve procurar o áudio:

``` python
if getattr(sys, "frozen", False):
    pasta_programa = Path(sys.executable).parent
else:
    pasta_programa = Path(__file__).resolve().parent
```

-   Ao executar o arquivo `.py`, utiliza a pasta do próprio script
    (`__file__`).
-   Ao executar o `.exe` compilado, utiliza a pasta do executável
    (`sys.executable`).

A condição `sys.frozen` permite reconhecer o modo de execução compilado
pelo PyInstaller. Essa distinção é importante no modo **One File**, pois
o programa pode ser extraído temporariamente para outro diretório
durante a execução.

Depois, o caminho completo do áudio é montado:

``` python
self.arquivo_audio = (
    pasta_programa / "uber_driver_2019_Sound_Effect.mp3"
)
```

**3. Criação da interface**

A aplicação apresenta: - Um título informando que se trata de um teste
de reprodução. - O botão **Reproduzir áudio**, associado ao método
`reproduzir`. - Um texto de status, utilizado para informar o resultado
da operação.

**4. Reprodução do áudio**

Quando o botão é pressionado, o método `reproduzir()` é executado:

1.  `is_file()` verifica se o MP3 existe no caminho definido.
2.  Se o arquivo não existir, o status informa que ele não foi
    encontrado.
3.  Se existir, `os.startfile()` solicita ao Windows que abra o arquivo
    no aplicativo padrão associado a MP3.
4.  Se ocorrer um erro ao abrir o arquivo, o status informa a falha.

> **Importante:** `os.startfile()` não reproduz o áudio diretamente
> dentro da janela Tkinter. Ele abre o arquivo no reprodutor padrão do
> Windows. Por isso, o áudio pode continuar tocando mesmo depois de a
> janela do programa ser fechada.

------------------------------------------------------------------------

## 2. Temporizador --- `Temporizador.py`

### Objetivo

O temporizador permite configurar horas, minutos e segundos, iniciar ou
pausar uma contagem regressiva, consultar uma previsão de término e
acionar o arquivo MP3 quando o tempo chegar a zero.

### Bibliotecas utilizadas

-   `tkinter` e `tkinter.ttk`: criam a interface gráfica e os controles.
-   `pathlib.Path`: localiza o arquivo MP3.
-   `datetime` e `timedelta`: calculam e formatam a previsão de término.
-   `time`: mede o tempo decorrido com `time.monotonic()`.
-   `os`: abre o arquivo MP3 no Windows.
-   `sys`: identifica se o programa está sendo executado como um
    executável compilado.

### Como o código funciona

**1. Inicialização e estados**

A classe `Temporizador` recebe a janela principal e configura seu
título, tamanho e comportamento.

Durante a inicialização, são definidos os principais estados:

  -----------------------------------------------------------------------
  Variável                            Função
  ----------------------------------- -----------------------------------
  `executando`                        Indica se a contagem regressiva
                                      está em andamento.

  `alarme_ativo`                      Indica se o alarme está no período
                                      de ativação.

  `tempo_inicial`                     Guarda o tempo configurado no
                                      início da contagem.

  `tempo_restante`                    Guarda o tempo que ainda falta.

  `ultimo_tick`                       Registra a última referência usada
                                      no cálculo do tempo decorrido.

  `callback`                          Guarda o identificador da
                                      atualização agendada da contagem.

  `callback_alarme`                   Guarda o identificador do
                                      agendamento para restaurar a
                                      interface.

  `mostrar_estimativa`                Indica se a previsão de término
                                      está visível.
  -----------------------------------------------------------------------

O programa também localiza o MP3 usando a mesma lógica do reprodutor:
`sys.executable` quando compilado e `__file__` quando executado como
script.

**2. Construção da interface --- `criar_interface()`**

A interface é organizada em elementos:

-   **Seletores de tempo:** três `Spinbox` permitem configurar horas (0
    a 99), minutos (0 a 59) e segundos (0 a 59).
-   **Play/Pause:** o botão chama `alternar()`, que decide se deve
    iniciar ou pausar.
-   **Reset:** o botão chama `resetar()` e zera o temporizador quando
    ele não está em execução nem com o alarme ativo.
-   **Estimativa:** o botão chama `alternar_estimativa()` para mostrar
    ou ocultar a previsão de término.
-   **Status:** o rótulo informa situações como "Pronto", "Temporizador
    em execução" e "TEMPO ESGOTADO!".

**3. Leitura e validação --- `ler_tempo()`**

O método lê os valores dos três seletores e converte cada um para
inteiro.

Ele verifica se as horas estão entre 0 e 99 e se minutos e segundos
estão entre 0 e 59. Se algum valor for inválido, retorna `None`. Caso
contrário, converte tudo para segundos:

``` python
return h * 3600 + m * 60 + s
```

**4. Controle da contagem --- `alternar()`, `iniciar()` e `pausar()`**

O método `alternar()` verifica o estado atual:

-   Se o temporizador estiver parado, chama `iniciar()`.
-   Se estiver em execução, chama `pausar()`.

O método `iniciar()` valida o tempo, guarda o valor inicial, define o
tempo restante e registra o instante inicial com `time.monotonic()`. Em
seguida, altera o texto do botão, bloqueia os seletores e inicia as
atualizações.

O método `pausar()` calcula o tempo decorrido antes de interromper a
contagem. Depois, cancela a atualização agendada, libera os seletores e
altera o status. Se o tempo tiver chegado a zero durante essa operação,
ativa o alarme.

**5. Contagem regressiva --- `calcular_tempo()` e `atualizar()`**

O método `calcular_tempo()` usa `time.monotonic()` para medir quanto
tempo passou desde a última atualização. Esse relógio é apropriado para
medir intervalos, pois não depende de alterações no relógio do sistema.

O tempo decorrido é subtraído de `tempo_restante`, sem permitir que o
resultado fique negativo.

O método `atualizar()`: 1. Confere se o temporizador ainda está em
execução. 2. Atualiza o tempo restante. 3. Atualiza os números exibidos.
4. Se o tempo chegar a zero, interrompe a contagem e chama
`ativar_alarme()`. 5. Caso contrário, agenda uma nova atualização após
100 milissegundos usando `root.after()`.

**6. Atualização dos números --- `atualizar_exibicao()`**

O tempo restante é convertido novamente para horas, minutos e segundos.
Os valores são escritos nos seletores, que ficam bloqueados enquanto a
contagem está em execução ou o alarme está ativo.

O método `bloquear_campos()` centraliza o bloqueio e a liberação desses
três campos.

**7. Ativação do alarme --- `ativar_alarme()`**

Quando a contagem chega a zero, esse método:

1.  Marca o alarme como ativo e garante que a contagem esteja parada.
2.  Zera o tempo restante e atualiza a interface.
3.  Bloqueia os seletores e desabilita os botões Play, Reset e
    Estimativa.
4.  Verifica se o MP3 existe.
5.  Se o arquivo existir, executa `os.startfile()` para abri-lo no
    reprodutor padrão do Windows.
6.  Se não existir ou ocorrer um erro, apresenta uma mensagem no status.
7.  Agenda `finalizar_alarme()` para ocorrer após 1,5 segundo.

**Observação sobre a duração do áudio:** o intervalo de 1,5 segundo
controla apenas quando a interface do temporizador será restaurada. Ele
não interrompe a reprodução do MP3. Como o áudio é aberto em um
aplicativo externo, sua reprodução segue o comportamento desse
aplicativo.

**8. Restauração --- `finalizar_alarme()`**

Após o intervalo programado, o método desativa o estado de alarme, zera
as variáveis de tempo, limpa a estimativa, libera os seletores e
reabilita os botões. Por fim, o status volta para "Pronto".

**9. Reset --- `resetar()`**

O reset só é permitido quando o temporizador não está executando e o
alarme não está ativo. Ele cancela uma atualização pendente, zera os
tempos, remove a estimativa e restaura os controles.

**10. Previsão de término --- `alternar_estimativa()`**

Esse método alterna entre mostrar e ocultar a previsão:

-   Se o temporizador estiver em execução, atualiza primeiro o tempo
    restante.
-   Se estiver pausado ou ainda não tiver começado, utiliza o tempo
    configurado nos seletores.
-   Valida se há um tempo positivo.
-   Soma os segundos restantes ao horário atual, obtido com
    `datetime.now()`.
-   Exibe a data e a hora previstas usando `strftime()`.

**11. Fechamento --- `fechar()`**

Antes de fechar a janela, o método cancela os callbacks que ainda
estiverem agendados (`callback` e `callback_alarme`). Depois, destrói a
janela principal. Isso evita que atualizações pendentes tentem executar
após o encerramento.

### Fluxo geral do temporizador

``` text
Configurar horas, minutos e segundos
                 |
                 v
             Clicar Play
                 |
                 v
          Validar o tempo
                 |
                 v
          Iniciar contagem
                 |
          Atualizar a cada 100 ms
                 |
          +------+------+
          |             |
       Pausar       Chegou a zero?
          |             |
          v             Sim
     Pode retomar        |
                        v
                  Ativar alarme
                        |
                 Verificar arquivo MP3
                        |
                 Abrir no Windows
                        |
                 Aguardar 1,5 segundo
                        |
                        v
               Restaurar a interface
```

------------------------------------------------------------------------

## Organização dos arquivos e compilação

O MP3 deve permanecer na mesma pasta do script Python durante a execução
em modo `.py` ou na mesma pasta do executável após a compilação.

Exemplo da estrutura final:

``` text
Projeto/
│
├── reprodutor.py
├── Temporizador.py
├── uber_driver_2019_Sound_Effect.mp3
│
└── dist/
    └── Temporizador/
        ├── Temporizador.exe
        └── uber_driver_2019_Sound_Effect.mp3
```

A estrutura dentro de `dist` pode variar conforme as opções de
compilação escolhidas no auto-py-to-exe. O ponto essencial é manter o
MP3 ao lado do `.exe`.

**O MP3 não deve ser incorporado ao executável:** os programas procuram
o arquivo externamente pelo nome `uber_driver_2019_Sound_Effect.mp3`.

### Resumo

  -----------------------------------------------------------------------
  Aplicação                           Responsabilidade principal
  ----------------------------------- -----------------------------------
  `reprodutor.py`                     Testar a localização e a abertura
                                      do arquivo MP3.

  `Temporizador.py`                   Controlar a contagem regressiva,
                                      estimar o término e acionar o MP3
                                      ao chegar a zero.
  -----------------------------------------------------------------------

As duas aplicações utilizam a mesma estratégia para localizar o áudio,
permitindo que o arquivo permaneça externo e junto ao executável
compilado.
