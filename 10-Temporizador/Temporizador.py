
import tkinter as tk
from tkinter import ttk
from pathlib import Path
from datetime import datetime, timedelta
import time
import os
import sys


class Temporizador:

    def __init__(self, root):
        self.root = root
        self.root.title("Temporizador")
        self.root.geometry("430x370")
        self.root.resizable(False, False)

        # Estados
        self.executando = False
        self.alarme_ativo = False

        self.tempo_inicial = 0
        self.tempo_restante = 0.0

        self.ultimo_tick = None
        self.callback = None
        self.callback_alarme = None

        self.mostrar_estimativa = False

        # Localiza a pasta do programa
        if getattr(sys, "frozen", False):
            pasta_programa = Path(sys.executable).parent
        else:
            pasta_programa = Path(__file__).resolve().parent

        # MP3 na mesma pasta do programa ou executável
        self.arquivo_alarme = (
            pasta_programa / "uber_driver_2019_Sound_Effect.mp3"
        )

        self.criar_interface()

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.fechar
        )

    # ==========================================
    # INTERFACE
    # ==========================================

    def criar_interface(self):

        ttk.Label(
            self.root,
            text="TEMPORIZADOR",
            font=("Arial", 17, "bold")
        ).pack(pady=(20, 15))

        # Seletores de tempo
        frame_tempo = ttk.Frame(self.root)
        frame_tempo.pack(pady=10)

        def criar_seletor(pai, limite, unidade):

            coluna = ttk.Frame(pai)

            seletor = tk.Spinbox(
                coluna,
                from_=0,
                to=limite,
                width=3,
                format="%02.0f",
                font=("Arial", 25),
                justify="center",
                wrap=True
            )

            seletor.pack()

            ttk.Label(
                coluna,
                text=unidade,
                font=("Arial", 9),
                anchor="e"
            ).pack(fill="x", padx=3)

            return coluna, seletor

        coluna_horas, self.horas = criar_seletor(
            frame_tempo, 99, "h"
        )

        coluna_minutos, self.minutos = criar_seletor(
            frame_tempo, 59, "m"
        )

        coluna_segundos, self.segundos = criar_seletor(
            frame_tempo, 59, "s"
        )

        coluna_horas.pack(side="left")

        ttk.Label(
            frame_tempo,
            text=":",
            font=("Arial", 25)
        ).pack(side="left", padx=2)

        coluna_minutos.pack(side="left")

        ttk.Label(
            frame_tempo,
            text=":",
            font=("Arial", 25)
        ).pack(side="left", padx=2)

        coluna_segundos.pack(side="left")

        # Botões principais
        frame_botoes = ttk.Frame(self.root)
        frame_botoes.pack(pady=20)

        self.botao_play = ttk.Button(
            frame_botoes,
            text="▶ Play",
            command=self.alternar
        )

        self.botao_play.pack(
            side="left",
            padx=(0, 12)
        )

        self.botao_reset = ttk.Button(
            frame_botoes,
            text="↻ Reset",
            command=self.resetar
        )

        self.botao_reset.pack(
            side="left",
            padx=(12, 0)
        )

        # Estimativa
        self.botao_estimativa = ttk.Button(
            self.root,
            text="Mostrar prazo estimado",
            command=self.alternar_estimativa
        )

        self.botao_estimativa.pack(pady=5)

        self.label_estimativa = ttk.Label(
            self.root,
            text="",
            font=("Arial", 10)
        )

        self.label_estimativa.pack(pady=5)

        # Status
        self.label_status = ttk.Label(
            self.root,
            text="Pronto",
            font=("Arial", 9)
        )

        self.label_status.pack(pady=5)

    # ==========================================
    # LEITURA DO TEMPO
    # ==========================================

    def ler_tempo(self):

        try:
            h = int(self.horas.get())
            m = int(self.minutos.get())
            s = int(self.segundos.get())

            if not (0 <= h <= 99):
                return None

            if not (0 <= m <= 59):
                return None

            if not (0 <= s <= 59):
                return None

            return h * 3600 + m * 60 + s

        except (ValueError, tk.TclError):
            return None

    # ==========================================
    # PLAY / PAUSE
    # ==========================================

    def alternar(self):

        if self.alarme_ativo:
            return

        if self.executando:
            self.pausar()
        else:
            self.iniciar()

    def iniciar(self):

        if self.executando or self.alarme_ativo:
            return

        tempo = self.ler_tempo()

        if tempo is None:
            self.label_status.config(
                text="Tempo inválido!"
            )
            return

        if tempo <= 0:
            self.label_status.config(
                text="Configure um tempo maior que zero."
            )
            return

        self.tempo_inicial = tempo
        self.tempo_restante = float(tempo)

        self.executando = True
        self.ultimo_tick = time.monotonic()

        self.botao_play.config(
            text="⏸ Pausar"
        )

        self.bloquear_campos(True)

        self.label_status.config(
            text="Temporizador em execução"
        )

        self.atualizar()

    def pausar(self):

        if not self.executando:
            return

        self.calcular_tempo()
        self.atualizar_exibicao()

        self.executando = False
        self.ultimo_tick = None

        if self.callback is not None:
            self.root.after_cancel(self.callback)
            self.callback = None

        self.botao_play.config(
            text="▶ Play"
        )

        self.bloquear_campos(False)

        self.label_status.config(
            text="Temporizador pausado"
        )

        if self.tempo_restante <= 0:
            self.tempo_restante = 0
            self.ativar_alarme()

    # ==========================================
    # CONTAGEM REGRESSIVA
    # ==========================================

    def calcular_tempo(self):

        agora = time.monotonic()

        if self.ultimo_tick is not None:

            decorrido = agora - self.ultimo_tick

            self.tempo_restante = max(
                0.0,
                self.tempo_restante - decorrido
            )

        self.ultimo_tick = agora

    def atualizar(self):

        if not self.executando:
            return

        self.calcular_tempo()
        self.atualizar_exibicao()

        if self.tempo_restante <= 0:

            self.tempo_restante = 0
            self.executando = False
            self.callback = None

            self.ativar_alarme()
            return

        # Atualização visual a cada 100 ms
        self.callback = self.root.after(
            100,
            self.atualizar
        )

    # ==========================================
    # ATUALIZAÇÃO VISUAL DOS NÚMEROS
    # ==========================================

    def atualizar_exibicao(self):

        total = int(self.tempo_restante + 0.999999)

        h = total // 3600
        m = (total % 3600) // 60
        s = total % 60

        valores = [
            (self.horas, h),
            (self.minutos, m),
            (self.segundos, s)
        ]

        for campo, valor in valores:

            campo.config(state="normal")

            campo.delete(0, "end")
            campo.insert(0, f"{valor:02d}")

            if self.executando or self.alarme_ativo:
                campo.config(state="disabled")

    def bloquear_campos(self, bloquear):

        estado = "disabled" if bloquear else "normal"

        self.horas.config(state=estado)
        self.minutos.config(state=estado)
        self.segundos.config(state=estado)

    # ==========================================
    # ALARME
    # ==========================================

    def ativar_alarme(self):

        if self.alarme_ativo:
            return

        self.executando = False
        self.alarme_ativo = True

        self.tempo_restante = 0
        self.ultimo_tick = None
        self.callback = None

        self.atualizar_exibicao()
        self.bloquear_campos(True)

        self.botao_play.config(
            state="disabled"
        )

        self.botao_reset.config(
            state="disabled"
        )

        self.botao_estimativa.config(
            state="disabled",
            text="Mostrar prazo estimado"
        )

        self.mostrar_estimativa = False

        self.label_estimativa.config(text="")

        self.label_status.config(
            text="TEMPO ESGOTADO!"
        )

        # Executa o MP3 na pasta do executável
        if not self.arquivo_alarme.is_file():

            self.label_status.config(
                text="Arquivo MP3 não encontrado!"
            )

        else:

            try:
                os.startfile(str(self.arquivo_alarme))

            except OSError:
                self.label_status.config(
                    text="Erro ao abrir o arquivo de áudio!"
                )

        # Restaura o temporizador após 1,5 segundo
        self.callback_alarme = self.root.after(
            1500,
            self.finalizar_alarme
        )

    # ==========================================
    # RESTAURAÇÃO APÓS O ALARME
    # ==========================================

    def finalizar_alarme(self):

        if not self.alarme_ativo:
            return

        self.alarme_ativo = False
        self.callback_alarme = None

        self.tempo_inicial = 0
        self.tempo_restante = 0
        self.ultimo_tick = None

        self.mostrar_estimativa = False

        self.label_estimativa.config(text="")

        self.botao_estimativa.config(
            text="Mostrar prazo estimado",
            state="normal"
        )

        self.bloquear_campos(False)

        self.atualizar_exibicao()

        self.botao_play.config(
            text="▶ Play",
            state="normal"
        )

        self.botao_reset.config(
            state="normal"
        )

        self.label_status.config(
            text="Pronto"
        )

    # ==========================================
    # RESET
    # ==========================================

    def resetar(self):

        # Não permite reset durante execução ou alarme
        if self.executando or self.alarme_ativo:
            return

        # Cancela atualização pendente
        if self.callback is not None:
            self.root.after_cancel(self.callback)
            self.callback = None

        # Zera completamente
        self.tempo_inicial = 0
        self.tempo_restante = 0
        self.ultimo_tick = None

        # Remove estimativa
        self.mostrar_estimativa = False

        self.label_estimativa.config(text="")

        self.botao_estimativa.config(
            text="Mostrar prazo estimado"
        )

        self.atualizar_exibicao()
        self.bloquear_campos(False)

        self.botao_play.config(
            text="▶ Play",
            state="normal"
        )

        self.label_status.config(
            text="Temporizador resetado"
        )

    # ==========================================
    # ESTIMATIVA CORRIGIDA
    # ==========================================

    def alternar_estimativa(self):

        if self.alarme_ativo:
            return

        # Se já estiver mostrando, oculta
        if self.mostrar_estimativa:

            self.mostrar_estimativa = False

            self.botao_estimativa.config(
                text="Mostrar prazo estimado"
            )

            self.label_estimativa.config(text="")
            return

        # Se estiver executando, atualiza o tempo
        # restante antes de calcular a previsão.
        if self.executando:

            self.calcular_tempo()
            self.atualizar_exibicao()

            # Se terminou nesse instante, dispara o alarme
            if self.tempo_restante <= 0:

                self.tempo_restante = 0
                self.executando = False

                if self.callback is not None:
                    self.root.after_cancel(self.callback)
                    self.callback = None

                self.ativar_alarme()
                return

            restante = self.tempo_restante

        else:

            # Se estiver pausado ou ainda não iniciado,
            # utiliza o valor atualmente configurado.
            tempo = self.ler_tempo()

            if tempo is None:

                self.label_status.config(
                    text="Tempo inválido!"
                )
                return

            restante = tempo

        # Validação: não estima se estiver zerado
        if restante <= 0:

            self.label_status.config(
                text="Configure um tempo maior que zero."
            )
            return

        # Obtém a hora atual do computador
        hora_atual = datetime.now()

        # Soma o tempo restante à hora atual
        horario_final = hora_atual + timedelta(
            seconds=restante
        )

        # Exibe a previsão
        self.label_estimativa.config(
            text="Previsão de término: "
            + horario_final.strftime(
                "%d/%m/%Y às %H:%M:%S"
            )
        )

        self.mostrar_estimativa = True

        self.botao_estimativa.config(
            text="Ocultar estimativa"
        )

    # ==========================================
    # FECHAR PROGRAMA
    # ==========================================

    def fechar(self):

        if self.callback is not None:
            self.root.after_cancel(self.callback)
            self.callback = None

        if self.callback_alarme is not None:
            self.root.after_cancel(self.callback_alarme)
            self.callback_alarme = None

        self.root.destroy()


# ==========================================
# INICIALIZAÇÃO
# ==========================================

if __name__ == "__main__":

    root = tk.Tk()

    app = Temporizador(root)

    root.mainloop()
