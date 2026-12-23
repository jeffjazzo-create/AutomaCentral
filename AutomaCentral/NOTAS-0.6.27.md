# AutomaCentral 0.6.27

- OS faturada imprime chave Pix da empresa, total da OS e QR Code com o valor preenchido. Usa nome e cidade Pix, com fallback para razão social e cidade da sede; aceita CPF/CNPJ formatados e telefone internacional formatado.
- Chave da empresa tem prioridade sobre a cobrança Pix importada; se não houver chave, mantém o Pix importado. OS não faturadas, canceladas ou sem pagamento continuam sem QR Code de cobrança.
- Na própria ficha da OS, seção Checklists da OS lista execuções vinculadas e permite selecionar múltiplos modelos modernos. Salvar cria as execuções para o técnico responsável, sem duplicação; botão Abrir checklist permite preenchimento e consulta.
- Para preservar histórico e vínculos, não troca cliente/técnico de OS com execução vinculada. Modelos antigos continuam disponíveis se existentes.
- Testes de API, transações, código Pix e renderização automatizados. Impressão física e leitura pelo aplicativo bancário pendentes.
