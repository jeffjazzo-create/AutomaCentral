# AutomaCentral 0.6.18

- Corrigido o WinError 32 ao executar ou baixar backups: conexões SQLite da cópia temporária são encerradas explicitamente antes de compactar e limpar os arquivos.
- Validação de integridade da base e gravação atômica do ZIP.
- Incluídos módulos recentes no backup completo.
- Fechamento explícito da base temporária durante a validação de restauração.

Testes automatizados em Linux: fechamento dos handles, backup manual, download, integridade do ZIP, anexos e preparação da restauração. A validação final no Windows deve ser feita após a atualização.
