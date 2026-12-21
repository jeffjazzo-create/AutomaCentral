# AutomaCentral 0.6.15
- Cadastro da software house: configure o escopo de cada sistema (por terminal ou CNPJ). A opção também aparece ao editar o sistema em Tipos de versão. Registros anteriores usam Terminal por padrão.
- Licenças por CNPJ são agrupadas pelo CNPJ completo e pelo sistema cadastrado da software house; filiais com CNPJ diferente permanecem separadas. O contrato seleciona uma licença por CNPJ e cobre todas as instalações correspondentes. Licenças por terminal continuam individuais.
- Na central, renovar chave por CNPJ atualiza as fichas relacionadas na mesma transação. Se houver chaves ou datas divergentes, a substituição exige confirmação; CNPJ ausente precisa ser preenchido. O monitor sinaliza conflitos de contratos anteriores, sem excluir registros.
- Contratos novos recebem número sequencial CTR-000001, gerado no servidor ao salvar, preservando números e cobranças anteriores.
- Testes HTTP e JS executados; interface gráfica e instalação Windows não verificadas neste ambiente.
