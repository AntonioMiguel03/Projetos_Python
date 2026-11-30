# Testa se o .exe REALMENTE desenha a imagem na janela (nao so toca o audio).
#
# Motivo: o --snapshot salva um PNG e nunca passa pelo Tk, entao ele continua
# "passando" mesmo quando a janela fica preta (ex.: PIL._imagingtk excluido).
# Este script abre o .exe, captura a janela via PrintWindow e confere se ha
# pixels da bandeira (verde) e da moldura (dourado).
#
# Uso:  powershell -ExecutionPolicy Bypass -File tools\test_window.ps1

param(
    [string]$Exe = "$PSScriptRoot\..\HinoNacionalBrasileiro.exe",
    [int]$Espera = 7
)

Add-Type -AssemblyName System.Drawing
Add-Type @'
using System;using System.Runtime.InteropServices;
public class Win {
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint flags);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
}
'@

Get-Process HinoNacionalBrasileiro -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Milliseconds 800

$null = Start-Process $Exe -PassThru
Start-Sleep -Seconds $Espera

# O PyInstaller --onefile tem dois processos: o pai (extrai) e o filho (janela).
$alvo = @(Get-Process HinoNacionalBrasileiro -ErrorAction SilentlyContinue) |
        Where-Object { $_.Refresh(); $_.MainWindowHandle -ne 0 } |
        Select-Object -First 1

if (-not $alvo) {
    Get-Process HinoNacionalBrasileiro -ErrorAction SilentlyContinue | Stop-Process -Force
    Write-Host "FALHOU: o processo nao abriu janela (travou na inicializacao?)" -ForegroundColor Red
    exit 1
}

$r = New-Object Win+RECT
[void][Win]::GetWindowRect($alvo.MainWindowHandle, [ref]$r)
$w = $r.Right - $r.Left; $h = $r.Bottom - $r.Top

$bmp = New-Object System.Drawing.Bitmap $w, $h
$g = [System.Drawing.Graphics]::FromImage($bmp)
$dc = $g.GetHdc()
$ok = [Win]::PrintWindow($alvo.MainWindowHandle, $dc, 2)
$g.ReleaseHdc($dc); $g.Dispose()

Get-Process HinoNacionalBrasileiro -ErrorAction SilentlyContinue | Stop-Process -Force

if (-not $ok) { Write-Host "FALHOU: PrintWindow nao capturou a janela" -ForegroundColor Red; exit 1 }

$passo = 6
$total = 0; $verde = 0; $dourado = 0
for ($y = 0; $y -lt $h; $y += $passo) {
    for ($x = 0; $x -lt $w; $x += $passo) {
        $c = $bmp.GetPixel($x, $y); $total++
        if ($c.G -gt $c.R + 25 -and $c.G -gt $c.B + 25) { $verde++ }
        if ($c.R -gt 170 -and $c.G -gt 140 -and $c.B -lt 130) { $dourado++ }
    }
}
$bmp.Dispose()

$pv = 100.0 * $verde / $total
$pd = 100.0 * $dourado / $total
"janela ${w}x${h} | verde {0:N1}% | dourado {1:N1}%" -f $pv, $pd

if ($pv -ge 15 -and $pd -ge 0.5) {
    Write-Host "OK: a imagem esta sendo desenhada na janela" -ForegroundColor Green
    exit 0
}

Write-Host "FALHOU: a janela parece preta/vazia (so o audio estaria tocando)" -ForegroundColor Red
exit 1
