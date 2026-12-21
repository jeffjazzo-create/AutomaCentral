# AutomaCentral 0.6.12
- Cadastro do cliente: a guia Contratos foi substituída pelo agrupamento Contratos e cobranças recorrentes dentro do Financeiro. Um único botão Novo contrato. Mensalidades são lançamentos do contrato, não outro cadastro novo. Os planos anteriores continuam disponíveis sem migração, preservando seus IDs, cobranças e histórico. O menu geral Contratos é um índice de consulta com acesso ao Financeiro do cliente.
- Novos contratos ativos com mesmo título/número ou boleto ativo no mesmo vínculo sistema/terminal são bloqueados. Registros antigos não são mesclados; possíveis conflitos são sinalizados.
- Monitor de licenças: guias de software houses registradas e guias internas por sistema, inclusive sem vencimentos no período. Certificados em guia própria. BI e relatórios agrupados por software house/sistema.
- Regras: formulário ao lado da listagem, edição no mesmo formulário, meses fixos/data manual, vencimento anterior/data da renovação, último dia do mês e sincronização do boleto. Compatibilidade preservada com regras antigas “Data atual”. Tratamento por chave ou boleto permanece conforme fornecedor/regra previamente cadastrada.
- Importação TXT Mobility permanece desabilitada até recebimento de arquivo real.
- Testes HTTP de integração e regressão executados em Linux; instalação Windows e interface gráfica não verificadas neste ambiente.
