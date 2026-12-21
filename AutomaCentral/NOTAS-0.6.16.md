# AutomaCentral 0.6.16
- Guia Sistemas no cliente: seção Licenças por CNPJ, com cadastro de chave e vencimento único por CNPJ completo e sistema da software house, inclusive sem terminal instalado.
- A licença compartilhada usa um registro próprio; as fichas dos terminais consultam esse registro e os campos de chave e vencimento individual ficam desabilitados quando o sistema é por CNPJ.
- Novos terminais do mesmo CNPJ e sistema herdam automaticamente a data; o contrato pode vincular a licença diretamente. A central de licenciamento e os alertas passam a consultar a fonte única. Matriz e filial com CNPJs diferentes permanecem separadas.
- Dados antigos permanecem preservados. Se houver chave e data antigas, elas são sugeridas ao centralizar; divergências exigem confirmação. Depois da centralização, os dados antigos não são atualizados/repetidos: prevalece a licença única.
- Licenças por terminal e cobranças existentes continuam funcionando. Testes JS/HTTP executados; não foi possível validar a interface gráfica nem executar o instalador no Windows.
