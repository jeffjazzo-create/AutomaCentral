# AutomaCentral 0.6.13
- Campo Sistema vinculado dos contratos: lista sistemas explicitamente cadastrados e sistemas registrados nas máquinas do cliente. O nome inclui software house, sistema/versão e terminal, quando disponíveis. A pesquisa consulta a mesma lista filtrada.
- A representação duplicada do mesmo sistema/terminal é ocultada; vínculos legados continuam editáveis pelo terminal original. Sem migração dos dados. A troca de cliente atualiza as opções.
- Um único sistema instalado é selecionado automaticamente em novos contratos. Equipamentos sem informação de software são identificados à parte.
- O sistema mantém um vínculo por contrato (sistema ou terminal), conforme o modelo financeiro vigente.
- Testes automatizados de listagem e regressão HTTP. O ambiente não possui navegador executável para verificar a interface gráfica nem Windows para executar o instalador.
