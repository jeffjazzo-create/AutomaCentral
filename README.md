# AutomaCentral — Codegris Sistemas

Sistema de gestão e suporte à automação comercial.

## Componentes recuperados
- `AutomaCentral/`: aplicação central 0.6.20 (Python, SQLite, interface web/PWA), scripts de instalação, testes e documentação.
- `AutomaCentral/Agent-Windows/`: fonte exato do agente 0.6.10 recuperado de seu instalador; a distribuição assinada 0.6.10 está em `AutomaCentral/agent-release/`.
- `AutomaCentral/Android-Rastreador/`: fonte Android 0.6.8 (técnico/rastreador).
- `winbuild/`: scripts NSIS recuperados (a montagem do payload de build depende dos runtimes e componentes locais).
- `Licenciador/`: fonte original do emissor 0.6.8 extraído do instalador; não inclui chaves privadas.
- `Legado/Android-Rastreador/`: fonte separado do rastreador 0.6.1 (versão histórica; APK de teste 0.6.2).

Consulte [documentação](AutomaCentral/README.md) e [notas da versão 0.6.20](AutomaCentral/NOTAS-0.6.20.md). As versões são de avaliação; valide em ambiente de teste antes de usar em produção.

Nunca envie dados de clientes, backups, chaves privadas, senhas ou certificados de produção ao Git.
