
import tkinter as tk
from pathlib import Path
import os
import sys


class Reprodutor:

    def __init__(self, root):

        self.root = root
        self.root.title("Reprodutor de Áudio")
        self.root.geometry("300x150")
        self.root.resizable(False, False)

        # Identifica a pasta do programa
        if getattr(sys, "frozen", False):
            pasta_programa = Path(sys.executable).parent
        else:
            pasta_programa = Path(__file__).resolve().parent

        # Localiza o MP3 na mesma pasta
        self.arquivo_audio = (
            pasta_programa / "uber_driver_2019_Sound_Effect.mp3"
        )

        # Interface
        tk.Label(
            root,
            text="Teste de reprodução de áudio",
            font=("Arial", 12)
        ).pack(pady=20)

        tk.Button(
            root,
            text="▶ Reproduzir áudio",
            font=("Arial", 11),
            command=self.reproduzir
        ).pack(pady=10)

        self.status = tk.Label(
            root,
            text="Pronto",
            font=("Arial", 9)
        )

        self.status.pack()

    def reproduzir(self):

        if not self.arquivo_audio.is_file():

            self.status.config(
                text="Arquivo MP3 não encontrado!"
            )
            return

        try:

            os.startfile(str(self.arquivo_audio))

            self.status.config(
                text="Áudio executado!"
            )

        except OSError:

            self.status.config(
                text="Erro ao executar o áudio!"
            )


if __name__ == "__main__":

    root = tk.Tk()

    app = Reprodutor(root)

    root.mainloop()
