@echo off
cd /d "%~dp0"
echo AutomaCentral - Acesso seguro pela rede / celular
echo Use um certificado TLS PEM valido para o endereco acessado pelo telefone.
echo Configure o firewall para permitir somente a rede autorizada ou VPN.
set "CERT="
set "KEY="
set /p "CERT=Caminho do certificado PEM (cadeia completa): "
set /p "KEY=Caminho da chave privada PEM: "
if not exist "%CERT%" (echo Certificado nao encontrado.& pause & exit /b 1)
if not exist "%KEY%" (echo Chave nao encontrada.& pause & exit /b 1)
echo Acesse https://NOME-DO-SERVIDOR:8093 no telefone.
if exist .venv\Scripts\python.exe (
 .venv\Scripts\python.exe server.py --host 0.0.0.0 --port 8093 --cert "%CERT%" --key "%KEY%"
) else (
 py -3 server.py --host 0.0.0.0 --port 8093 --cert "%CERT%" --key "%KEY%"
)
pause
