# Instale pelo AutomaCentral-Agent-Setup-0.6.6.exe. O instalador compila o serviço
# .NET Framework no Windows, registra o painel gráfico e solicita o vínculo.
$exe=Join-Path $PSScriptRoot 'AutomaCentral-Agent-Setup-0.6.6.exe'
if(Test-Path $exe){Start-Process $exe -Verb RunAs}else{Add-Type -AssemblyName System.Windows.Forms;[Windows.Forms.MessageBox]::Show('Execute AutomaCentral-Agent-Setup-0.6.6.exe para instalar o serviço.','AutomaCentral Agent')|Out-Null}
