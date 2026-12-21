# AutomaCentral — Codegris Sistemas

Sistema de gestão e suporte à automação comercial.

## Componentes recuperados
- `AutomaCentral/`: aplicação central 0.6.20 (Python, SQLite, interface web/PWA), scripts de instalação, testes e documentação.
- `AutomaCentral/Agent-Windows/`: fonte do agente (versão identificada 0.6.9); a distribuição assinada 0.6.10 está em `AutomaCentral/agent-release/`.
- `AutomaCentral/Android-Rastreador/`: fonte Android 0.6.8 (técnico/rastreador).
- `winbuild/`: scripts NSIS recuperados (a montagem do payload de build depende dos runtimes e componentes locais).
- O fonte do emissor de licenças não está no ZIP recuperado; `license_tool.py` é o validador, não o emissor.

Consulte [documentação](AutomaCentral/README.md) e [notas da versão 0.6.20](AutomaCentral/NOTAS-0.6.20.md). As versões são de avaliação; valide em ambiente de teste antes de usar em produção.

Nunca envie dados de clientes, backups, chaves privadas, senhas ou certificados de produção ao Git.
