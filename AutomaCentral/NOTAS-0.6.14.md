# AutomaCentral 0.6.14
- Contratos aceitam vários sistemas e terminais do mesmo cliente, com busca, seleção múltipla e resumo dos vínculos. O valor informado é o total da mensalidade, não um valor por instalação.
- Contratos antigos com vínculo único mantêm seus IDs e cobranças. Não há migração destrutiva. A lista valida que todos os vínculos pertencem ao cliente, evita representação duplicada de uma mesma instalação e boleto ativo sobreposto.
- Cada instalação mantém seu próprio vencimento e chave. Em contratos compartilhados, a central mostra o vencimento individual registrado (ou a data do boleto se não houver vencimento próprio); não repete o valor total da mensalidade no relatório. Renovação individual não modifica o boleto compartilhado, que deve ser gerenciado pelo financeiro.
- Testes JS e HTTP executados; não foi possível executar navegador gráfico e Windows neste ambiente.
