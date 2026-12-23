# AutomaCentral 0.6.21

- Novo menu Comercial > Vendas, separado do PDV, com pesquisa, cadastro, depósito, importação de pedido, desconto e finalização.
- Pedidos não movimentam estoque. A venda finalizada baixa estoque e registra a cobrança na mesma transação; importação e finalização são idempotentes.
- Ordem de serviço: número de série no equipamento recebido e nas peças/produtos; vínculo com série cadastrada em estoque quando aplicável.
- Etiquetas por equipamento em PDF (60 × 40 ou 80 × 50 mm), cópias individuais, número da OS, cliente, série, entrada, defeito e QR que abre a OS mediante login.
- Informe a URL de rede da Central ao imprimir para leitura pelo celular; a etiqueta não expõe a OS sem autenticação. Defeitos longos podem ser abreviados no papel, permanecendo completos na OS.
