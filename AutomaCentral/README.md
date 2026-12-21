# AutomaCentral 0.6.3 — atualização de avaliação
Codegris Sistemas · 19/12/2026

**Ambiente de avaliação, não indicado para dados reais ou produção neste estágio.**
Base independente em Python/SQLite, aproveitando a arquitetura, autenticação, auditoria e rotinas de backup do Jellyjazzo Gestão Servidor Local v1.9. Não importa nem altera a base Jellyjazzo. Nenhum cliente, certificado, acesso remoto ou credencial dos prints está incluído.

## Instalação Windows
1. Extraia o ZIP para uma pasta exclusiva, por exemplo C:\AutomaCentral.
2. Instale Python 3.10+ para Windows (recomendado 3.12). Execute **Instalar.cmd** para criar o ambiente virtual e instalar cryptography. Requer internet para dependências.
3. Execute **Iniciar.cmd**. Abra http://127.0.0.1:8093.
4. Entre como central / 12345678 somente em localhost. Altere a senha pelo botão Minha senha na barra superior. A senha inicial é recusada em IP remoto.
5. Defina uma senha técnica forte no mesmo PowerShell que inicia o serviço: $env:AC_ADMIN_PASSWORD = Read-Host "Senha técnica"; execute .\.venv\Scripts\python.exe server.py. O login técnico é Admin. Para testes locais apenas, sem senha fixa, defina $env:AC_ALLOW_DAILY_ADMIN="1" para habilitar a fórmula (dia+mês+ano)*dia, com data de São Paulo. Não use em rede.
6. Para bandeja, use Iniciar-Bandeja.cmd. O script permite abrir, encerrar com confirmação e criar/remover atalho de inicialização local. Se já iniciou por terminal, encerre antes de executar a bandeja. Instalação via Inno Setup: AutomaCentral.iss é o projeto para compilação Windows; o EXE não foi compilado.
7. Utilize Configurações para nome, cores, logotipo e identidade. As funções técnicas de rodapé, ponto e localização exigem o proprietário Admin.

## HTTPS / rede local
Configure certificado e chave PEM confiáveis no Windows e celulares. Use um nome de host que corresponda ao certificado. No PowerShell:
    
    .\.venv\Scripts\python.exe server.py --host 0.0.0.0 --port 8093 --cert C:\certificados\servidor.pem --key C:\certificados\chave.pem

Não exponha à internet. Restrinja firewall à rede de suporte. Valide o certificado no dispositivo; não desative verificação. A aplicação recusa bind de rede sem HTTPS. O acesso por celular é responsivo pelo navegador; não é um APK.
Para manter dados: interrompa o servidor, faça backup, substitua somente arquivos do programa, nunca a pasta dados. Teste restauração em pasta separada antes da atualização.

## Contagem e estoque
Cadastre o produto com saldo inicial. Depois, entradas/saídas são feitas em Movimentações. Contagem registra saldo esperado automaticamente + quantidade física. Aplicar ajusta a diferença em transação SQLite, protege contra aplicação duplicada, rejeita saldo alterado durante conferência e registra operador. A versão atual trabalha com saldo global por produto; guarda local informado na contagem, sem consolidar múltiplos depósitos.

## Agent / saúde do disco
No cadastro do cliente, crie terminal e gere credencial individual pelo botão Agent (somente Admin técnico). Copie machine e token uma vez. Em Windows autorizado, com conexão HTTPS confiável:

    powershell -NoProfile -File .\agent.ps1 -Server https://central.exemplo:8093 -Machine ID -Token TOKEN -Once

Para atualizar continuamente, retire -Once. Guarde token em local restrito e faça rotação pelo botão Agent. Não exponha token em scripts públicos; comandos de teste podem ficar no histórico. O Agent usa Get-PhysicalDisk e Get-StorageReliabilityCounter: modelo, tipo SSD/HD, capacidade, saúde informada pelo Windows, status operacional, desgaste, temperatura, erros e horas quando disponíveis. Fallback Win32_DiskDrive não inventa tipo nem saúde. RAID/USB/discos sem telemetria podem trazer dados desconhecidos. Não calcula porcentagem fictícia. Coleta somente inventário/estado autorizados, jamais teclas, arquivos ou tela.
O Agent é script de avaliação, ainda não um serviço/EXE instalável. Não lê ID remoto automaticamente.

## Licenciamento
Na máquina da Codegris, execute:

    python license_tool.py init

Preserve codegris-private.pem em local seguro, fora da distribuição. Configure AC_LICENSE_PUBLIC no servidor com o conteúdo de codegris-public.txt. A tela Configurações mostra a chave da instalação.

    python license_tool.py issue --installation CHAVE --period 1

Períodos 1, 3, 6, 12 ou vitalicio. Cole contrachave em Configurações, com Admin. Assinatura Ed25519 valida vínculo e vencimento, bloqueando alteração no endpoint genérico após vencimento; ainda não cobre todas as operações especializadas, nem proteção contra alteração de relógio/arquivos. Sem chave pública, fica em avaliação. Não distribua chave privada.

## Certificados e arquivos
Upload PFX/P12 exige Admin técnico. Valida senha, presença de chave, período de validade e CNPJ no certificado (OID ICP-Brasil ou CN). Não valida cadeia/revogação; não é validação fiscal completa. Arquivos são criptografados com chave local (dados/vault.key); senha do PFX não é salva nem substituída por senha conhecida. Nome exportado é CNPJ.pfx, e download exige permissão técnica. Proteja a chave do cofre por permissões Windows. Backup inclui essa chave: proteja e criptografe o ZIP externamente, inclusive no Drive. Não use credenciais nos campos de observação.

## Backups
Configurações permite pasta HD, intervalo e retenção. A tela Backups gera cópia consistente do SQLite + anexos + código e chave local. Google Drive: instale e autorize rclone no servidor, com destino exclusivo, depois configure no sistema (ex. gdrive:AutomaCentral/Backups). Mecanismo adaptado verifica tamanho após transferência e aplica retenção aos backups da instalação. Teste backup/restauração local antes de ativar Drive.
Restauração: com servidor encerrado, guarde pasta dados atual em outro lugar e extraia pasta dados do ZIP validado. Nunca restaure sobre servidor em execução. Reinicie e valide registros e arquivos.

## Estado das funcionalidades da versão inicial (histórico)
Implementado para avaliação: CRUD de clientes, máquinas, sistemas, contabilidades, revendas, software houses, produtos/serviços, fornecedores, equipamentos/séries, OS, atendimentos, pendências Kanban, agenda, notas, contratos, vendas/pedidos/orçamentos, contas a pagar/receber, geração de mensalidades, baixa parcial/total, inventário, movimentação, dashboard, busca F3, auditoria, perfis, CSV, impressão em duas vias simples, mapa individual OpenStreetMap/rota, arquivos, certificado, configurações, backup, script Agent e gerador de contrachave.
Parcial/pendente: validação visual real e Windows; campos NFC-e/CSC cofre dedicado; importação CSV/XML, itens estruturados e integração automática OS/vendas/estoque/financeiro, edição em massa de parcelas, pagamento folha, relatórios avançados/SLA, assinatura/fotos, lembretes push, fila de visitas roteirizada, mapa regional único com pins, permissões por cliente/revendedor, portais externos, gestão de documentos funcionários, múltiplos depósitos, parametrização ordem menu e login com upload, serviço Agent e instaladores EXE. Ponto é cadastro experimental, não homologado nem adequado para uso trabalhista até validação legal e técnica; foto e localização no ponto ainda não implementadas. Localização de visita é check-in voluntário autenticado, sem rastreamento em segundo plano; mapa geral de técnicos ainda não implementado.
Não usar como ERP fiscal nem emitir NFC-e. Não confundir módulos de cadastro com fluxos operacionais integrados. Não há dados de demonstração nem migração de dados reais.

## Testes realizados
- Compilação sintática Python e JavaScript.
- API local: login, cadastro, saldo inicial, contagem, aplicação única, mensalidades sem duplicidade, baixas parcial e total, backup em HD.
- Navegador/Windows/Agent físico, conexões remotas, Google Drive e certificados reais precisam de validação. O Chromium local não estava executável neste ambiente.

## Novidades 0.2.0 — foco suporte técnico
**Atualização:** finalize o servidor e faça um backup completo. Extraia o ZIP em outra pasta para teste ou copie os arquivos do programa para a instalação existente SEM sobrescrever/remover a pasta dados. Execute Instalar.cmd novamente para instalar reportlab e Pillow, depois Iniciar.cmd. Nenhuma migração destrutiva é necessária. As OS antigas são mantidas e podem ser abertas no novo editor; o texto anterior é mostrado e o valor antigo é convertido em uma linha para revisão. Entradas legadas aparecem sob Ordens de serviço, e novos atendimentos de manutenção são OS internas/externas. Não há baixa automática de peças em estoque na conclusão da OS nesta versão.

### Suporte
F3 abre consulta rápida de clientes em toda a central (inclui nome fantasia, CNPJ, telefone, IDs de acesso). Se um formulário possui cliente, a seleção preenche o campo sem perder o formulário. Botões Buscar em referências, incluindo clientes e produtos/serviços. A tela do cliente mantém abas internas e cards separados de máquinas, com ID de acesso copiável, botões remotos e logo do sistema. No cadastro de software house, versão ou sistema já salvo, clique Alterar logo do sistema. A guia de Fiscal disponibiliza cofre de dados CSC e backup fiscal ao proprietário técnico; não emite NFC-e e não valida CSC junto à SEFAZ.

### OS
Crie múltiplos equipamentos (livres ou vinculados ao cliente), produtos/serviços com quantidade, preço, total, adicionais, mão de obra e deslocamento. Em Configurações escolha modo Livre ou Tabela, usando o cadastro Tabela de tarifas. Total é recalculado no servidor. A taxa selecionada fica registrada na OS. Impressão: duas vias em meia A4 (OS extensa pode ocupar páginas separadas para não cortar dados) ou uma via em A4. A janela de impressão também permite salvar PDF.

### Pix e carnê
No cadastro da empresa informe chave Pix **real e registrada no banco**, sem formatação, nome do recebedor e cidade. O sistema cria BR Code de Pix **estático com valor preenchido e referência individual** para cada OS e cada parcela; não registra nova chave no banco nem cria cobrança Pix dinâmica. É possível importar, opcionalmente, o Pix Copia e Cola dinâmico já emitido pelo banco, informando o valor confirmado. A validação é estrutural (CRC e campos), não consulta o banco nem confirma autorização ou recebimento. Não use dados de clientes reais nos testes. Confirme o recebedor e o valor no aplicativo bancário antes de pagar. Não há conciliação automática de pagamentos. Na guia Financeiro do cliente, gere as parcelas do plano e use Imprimir carnê ou Carnê Pix. São incluídas mensalidades com saldo pendente, vencimento e QR por parcela. Se o saldo mudar, imprima novamente; códigos estáticos anteriormente impressos não são cancelados automaticamente.

### Boletos
Escolha forma Boleto no plano ou lançamento e informe estado, banco e nosso número. Relatório de boletos (menu Financeiro) permite filtrar a emitir/a baixar, cliente e vencimento, com quadrado de conferência no impresso. Atualize o controle pelo botão Gerenciar. Baixa de boleto é controle administrativo separado da baixa financeira. Não emite, registra ou cancela boletos no banco. Parcelas antigas sem método precisam ser classificadas.

### Interface e Web App
Configurações permite logo (upload local), cores de menu normal, hover, ativo e texto. Organizar menu move categorias e itens, inclusive entre categorias, e salva a preferência por operador no servidor. Categorias recolhíveis, menu lateral retrátil e guias de trabalho independentes. Layout responsivo, manifesto e service worker PWA; no celular acesse por HTTPS válido com servidor alcançável, e instale pelo menu do navegador (iOS: Adicionar à Tela de Início). Não armazena os dados da central offline e não é APK.
Consulta BrasilAPI por CNPJ e CEP em formulários com esses campos, usando internet do servidor. Dados são sugeridos para revisão; campos não retornados permanecem manuais. Disponibilidade externa e respostas reais ainda não testadas nesta execução.

### Validação 0.2
Testes locais de API confirmaram OS com dois equipamentos, dois itens, taxas e adicional, total calculado no servidor, QR Pix com CRC e valor, três mensalidades com referências diferentes, status de boleto, upload de logos e manifesto. Sintaxe Python e JS validada. Ainda é uma versão de avaliação: não houve teste visual completo do navegador/Windows ou impressão física, instalação PWA em telefone, consulta BrasilAPI em rede real, Pix real ou homologação bancária. Integrações de estoque, fiscal e bancos continuam parciais/pendentes.


## Correções 0.2.1
- Certificado A1: o perfil Administrador (incluindo central) pode enviar e baixar; demais perfis não podem. Senha incorreta recebe mensagem específica. O arquivo original é guardado criptografado e baixado com nome CNPJ.pfx, sem alterar a senha do PFX.
- Cadastro de terminal dividido em identificação, licenciamento (Contra senha), acesso remoto, computador, impressora, balança e outros/tags. Cards compactos com links diretos e cópia de ID; conectar somente mediante autorização do cliente.
- Logo da software house, versão ou sistema pode ser enviado no cadastro novo ou existente. Contatos adicionais persistidos no cadastro do cliente.
- Busca de registros, CNPJ e CEP com lupa na mesma linha. Mapa usa BrasilAPI CEP v2 quando não houver coordenadas, com localização aproximada; confira o número do endereço. Se indisponível, use a busca manual ou informe coordenadas.
- Menu recolhido com ícones próprios e títulos de cada item.
- Para atualizar, feche o servidor (inclusive bandeja), faça backup da pasta dados inteira, extraia sobre a mesma pasta do aplicativo substituindo os arquivos existentes, sem excluir dados, e reinicie. Atualize o navegador com Ctrl+F5.
- Envio/download de PFX testado com central e bloqueio de operador; senha errada testada com certificado sintético. Não foi possível verificar a aparência em navegador Windows nem consultar coordenadas reais neste ambiente.

## Novidades 0.3.0
- Certificado A1: o download usa CNPJ.pfx e senha 12345678. A cópia original é conservada no cofre criptografado, assim como a versão de exportação. Certificados anteriores à atualização solicitam uma vez a senha original ao clicar no certificado. O original não precisa ser reenviado. O acesso é exclusivo de administradores; não compartilhe o arquivo fora de um canal seguro e não use a senha pública como proteção de longo prazo.
- Atendimento: dashboard, filtros por meus/todos, situação e cliente; sem campo de terminal; usuário vinculado a funcionário e foto do cadastro. Permissões em português, por consulta/alteração e perfis reutilizáveis.
- Contratos e mensalidades na mesma área. Contrato ativo novo pode gerar parcelas no financeiro automaticamente, vinculadas ao contrato; repetições não duplicam parcelas. Contratos existentes: marque Gerar somente parcelas faltantes. Planos anteriores continuam disponíveis. Valores e vencimentos de parcelas existentes não são alterados automaticamente.
- Visitas: impressão e compartilhamento por WhatsApp com mensagem revisável ao funcionário; OS e cliente também. Envio final manual pelo WhatsApp (sem anexar PDF automaticamente).
- Cadastro fiscal: CSC de produção/homologação e dados do backup na guia Fiscal do cliente, restritos a administradores.
- Cadastros organizados, tags com Enter/vírgula, logotipos do menu normal/retraído/login e imagem de fundo, fantasia, cores com prévia, bloqueio de cliente, links remotos e URL do sistema.
- Base de conhecimento com software house/versão e arquivos anexados; artigos editáveis.
- Mapa: CEP geográfico, rota da sede ao cliente por OSRM e Leaflet, botão de compartilhar link da rota. Serviços externos exigem internet; localização por CEP é aproximada. Se a rota ficar indisponível, abra o link externo; não substitui navegação em tempo real.
- Controle de ponto em categoria própria: horários básicos, marcações, relatório interno por funcionário/período e marcação pelo usuário vinculado. Ative em Configurações da empresa. Inspirado no fluxo de ponto, cadastros e relatórios do manual RHiD; NÃO é produto homologado, não implementa AEJ/AFD, regras trabalhistas completas nem integração de relógios físicos.
- Atualização: feche a aplicação e a bandeja, faça backup completo de dados e substitua arquivos na mesma pasta sem apagar dados ou a chave do cofre. Reinicie e pressione Ctrl+F5.
- Testes: API de certificado sintético com senha de saída e controle de acesso; perfil, vinculação e foto de funcionário, atendimento, geração idempotente de contrato, CSC e anexos. JavaScript verificado sintaticamente e inicialização em DOM simulado. Navegador Windows e consultas externas de rota/CEP precisam de validação em ambiente real.

## Novidades 0.4.0
- Ponto no celular: atalho no topo, atalho PWA (Marcar ponto, quando suportado), seleção do tipo de registro, captura de foto pela câmera do aparelho (ou arquivo) e GPS acionado por botão, precisão registrada, hora do servidor, identificação vinculada ao funcionário. Marcação original não pode ser alterada; evidências fotográficas são criptografadas e só são acessíveis ao próprio trabalhador ou equipe com acesso ao módulo de funcionários. Não há reconhecimento facial nem rastreamento em segundo plano. GPS/foto indisponíveis não impedem a marcação; é possível justificar. O servidor não comprova autenticidade do GPS/foto; são evidências auxiliares.
- Horários semanais, escalas semanais ou cíclicas com vigência, justificativas solicitadas pelo trabalhador/aprovadas pelo gestor e ajustes motivados no banco de horas. Espelho por período com previsto, trabalhado, abono, horas extras estimadas e saldo. Dia atual ou marcações incompletas ficam pendentes; cálculo simples de pares entrada/saída, sem feriados, adicional noturno, regras coletivas, tratamento integral de jornadas noturnas/virada do dia ou fechamento de folha. Controle interno experimental: NÃO homologado como REP-P, não gera AFD/AEJ ou comprovante fiscal assinado, não substitui o ponto regulamentado.
- Lembretes na tela e notificações do navegador (quando autorizadas e navegador/app conectado). Não são push remoto com aplicativo fechado. Notas autoadesivas usam destinatários por funcionário, alertas no acesso, leitura registrada por usuário e nova verificação a cada minuto com sistema aberto.
- Usuário comum precisa de vínculo único a funcionário ao criar/editar. Contas antigas não vinculadas continuam acessíveis para saneamento, e o administrador técnico de emergência é exceção.
- Cadastros de tags reutilizáveis; renomeação propaga nos terminais. Cliente bloqueado recebe aviso destacado; cabeçalho sem logo redundante junto ao botão de bloqueio; botão Enviar para funcionário. Comodatos com previsão de devolução, data de retorno e alerta de 7 dias (registro antigo ativo pode usar a data do contrato).
- Contratos e mensalidades: botão Mensalidades / baixas exibe parcelas e pagamentos do contrato, com baixa pelo mesmo registro já existente em contas a receber. Planos anteriores mantidos.
- Fiscal: somente quatro campos CSC, visíveis e editáveis de acordo com as permissões de clientes/suporte. Criptografia em repouso mantida. Os antigos campos de backup fiscal foram ocultados e não apagados; rotina de backup geral continua.
- Certificados A1: download direto sem senha original quando cópia de exportação já preparada. Certificado de versão anterior sem cópia preparada precisa ser reenviado pela tela Fiscal, onde a senha original é necessária para abrir o PFX; depois o download volta a ser direto e a senha de saída é 12345678.
- Certificados digitais emitidos: cadastro comercial por titular/cliente, documento, tipo, fornecedor, responsável, datas e situação. Avisos de vencidos e vencimento em até 30 dias. Ao renovar, cadastre a nova emissão e marque a anterior como Renovado para não duplicar o alerta. Não emite certificados junto à autoridade certificadora.
- Mapa: política Referrer-Policy corrigida para permitir origem em solicitações de mosaicos, conforme política OSM. Se o serviço rejeitar mosaicos, camada retirada e rota esquemática preservada. A liberação depende do provedor. Para serviços comerciais com uso intenso, contratar provedor de mapas que autorize esse volume.
- Testes de API: usuário vinculado e obrigatório, destinatário específico, leitura, foto/GPS e idempotência da marcação, acesso às fotos e proteção do registro original, apuração de horas extras e abono, renomear tags, CSC de técnico, cadastro emitidos e comodatos. JavaScript validado sintaticamente e inicialização simulada; câmera/GPS, mapas e notificações em aparelho físico ainda precisam de validação.
### Como usar o ponto pelo celular
1. No servidor Windows, ative o controle de ponto em Configurações. Cadastre funcionários, horários e escalas, depois vincule cada funcionário à conta individual.
2. Para acesso em rede, use certificado TLS confiável para o nome DNS usado no celular. O novo Iniciar-Rede-HTTPS.cmd solicita os caminhos do certificado PEM (cadeia completa) e da chave privada. Encerre antes o servidor local da bandeja para evitar conflito de porta. Restrinja a porta 8093 pelo Windows Firewall à LAN/VPN autorizada. Não exponha a aplicação diretamente à internet.
3. Na rede autorizada, abra https://NOME-DO-SERVIDOR:8093 no navegador do telefone (o nome real deve constar do certificado, que deve ser confiável pelo telefone). Para técnicos em atendimento fora da empresa, use VPN privada para alcançar o servidor; a VPN/certificado não são instalados automaticamente.
4. Entre na conta pessoal. Instale como aplicativo pelo menu do navegador, quando suportado. Use o botão Ponto no topo, escolha Entrada/Intervalo/Retorno/Saída, tire foto, obtenha localização e confirme. Permita a câmera e localização quando solicitado. O celular precisa estar conectado ao servidor durante a marcação.
5. Nas marcações, ative os lembretes no navegador. Para aviso mesmo com app fechado, será necessário implementar Web Push ou um app nativo com notificações, opt-in e infraestrutura de entrega.
### Atualização
Feche o servidor e bandeja, faça backup completo da pasta dados, incluindo o vault.key, copie os arquivos da atualização por cima da instalação mantendo a pasta dados, reinicie e pressione Ctrl+F5. Não apague o banco. Arquivo de instalação Inno Setup atualizado, sem EXE compilado.

## 0.5.0 — Operação comercial e monitoramento preventivo

**Atualização:** encerre o servidor, faça backup íntegro do diretório de dados (inclusive vault.key e anexos), extraia o ZIP sobre os arquivos do programa sem sobrescrever a pasta `dados`, e execute `Instalar.cmd` se necessário; inicie normalmente. A migração é aditiva. Não renomeie o diretório de dados nem apague o banco. Novos registros financeiros não são retroativos.

### Monitoramento
O servidor verifica alertas a cada minuto e conserva histórico. O sino na interface consulta alertas a cada minuto enquanto o sistema está aberto. Reconhecer não encerra a condição; ela é retirada quando resolvida. O Agent antigo continua comunicando, mas deve ser atualizado para enviar volumes, serviços e backups.
Exemplo no computador autorizado (HTTPS confiável; permissão de leitura dos contadores e das pastas):
```powershell
powershell -ExecutionPolicy RemoteSigned -File .\agent.ps1 -Server https://servidor:8093 -Machine ID -Token TOKEN -MonitorServices 'Spooler','NomeServicoBanco' -BackupPaths 'C:\Backups','D:\Backup\ultimo.zip' -Interval 120
```
Use os nomes de serviço reais e paths locais. O Agent não envia conteúdo dos backups, apenas idade do arquivo mais recente ou do arquivo indicado. Isso não valida a integridade/restauração do backup. Configure limites em Empresa > Monitoramento preventivo. Discos sem dados SMART suportados não devem ser interpretados como saudáveis. O Agent não executa comandos remotos. Notificações externas (WhatsApp, e-mail ou push com navegador fechado) não foram implementadas; o sino funciona com o sistema aberto.

### Vendas, OS e certificados
Cadastre espécies de pagamento ativas. Em Vendas, lance itens por busca, SKU ou leitor de código de barras; revise quantidades e preços e salve. Finalizar exige permissões de edição do documento, financeiro e estoque (exceto certificado, que não movimenta estoque). Escolha Recebido agora ou A receber e a espécie. A operação atômica registra estoque e cobrança, sem duplicar se pressionar finalizar novamente. Pedidos não movimentam estoque nem financeiro; converter cria uma venda pendente que precisa ser finalizada. OS usa itens, serviços, taxas e adicionais; peças precisam estar vinculadas ao cadastro de produto. Certificado emitido tem valor cobrado; o valor pago é obtido das baixas vinculadas. Não finalize documentos históricos sem conferir que já não tiveram movimentação fora desta versão. Documentos finalizados ficam protegidos contra edição; estorno integrado ainda não implementado.
### Caixa e relatórios
Abra o caixa físico antes de transações em Dinheiro. Fundo de abertura não é receita. O fechamento compara saldo esperado e dinheiro contado; depois faça fechamento diário para bloquear novos lançamentos no dia. Pix, boletos, transferência e cartão não exigem caixa físico; a baixa é manual, sem comunicação bancária. Receitas/despesas avulsas são movimentos efetivos do dia. Em contas a pagar/receber, a baixa registra fluxo realizado, inclusive parciais. Fechamentos e movimentos são protegidos contra edição. Relatório separa faturamento, caixa realizado, saldo a receber/pagar e margem parcial baseada no custo cadastrado dos itens. Custos não cadastrados, mão de obra interna, impostos e taxas não são incluídos automaticamente; não equivale a uma DRE contábil. CSV de movimentos permite conferência externa.
### Portal de suporte e checklists
No cadastro do cliente > Geral > Portal do cliente, gere e envie código individual com endereço /portal. Novo código invalida o anterior; use somente HTTPS e restrinja o acesso ao responsável. Cliente pode abrir solicitações, consultar status e avaliar atendimentos resolvidos; não visualiza financeiro, certificados, arquivos ou acessos remotos. Bloqueados não acessam o portal. O menu Checklists cadastra etapas, reutilizáveis em visitas, OS e pendências de instalação. OS permite capturar assinatura desenhada do cliente com nome, horário e operador; não é assinatura digital ICP-Brasil, e impede a edição posterior. Histórico e garantias permite registrar substituições e garantias manualmente.
### Validação
Testes de API executados em banco temporário: pedido sem efeitos, conversão idempotente, venda com baixa de estoque e cobrança, certificado a prazo com baixa parcial, caixa físico, fechamento diário, telemetria e reconhecimento de alertas. JavaScript e Python validados sintaticamente e inicialização JS verificada. Testes de Windows/PowerShell, interface completa, impressoras e HTTPS em rede real ainda precisam ser executados antes de produção.

## 0.6.0 — Instalação e teste integrado

### Instalador Windows (script)
1. Faça backup e encerre completamente o servidor antigo. Preserve o diretório de dados (incluindo vault.key, anexos e SQLite).
2. Extraia o ZIP, abra a pasta AutomaCentral e execute **Instalar-Atualizar-Windows.cmd**. Informe a pasta da instalação existente, ou aceite a pasta padrão para instalação nova. Se usava AC_DATA customizado, faça backup desse caminho separadamente; não mude essa configuração. O script copia os arquivos, preserva dados, cria backup de dados locais, instala dependências Python, migra o SQLite e cria atalho na área de trabalho. Python 3.10+ com launcher py e internet para dependências são necessários.
3. Abra pelo atalho, ou execute Iniciar-Rede-HTTPS.cmd para celular. Use certificado TLS confiável, nome DNS/IP coberto pelo certificado e firewall/VPN restritos. Não abra a porta indiscriminadamente para a internet. Altere a senha inicial.
4. Existe projeto AutomaCentral.iss para recompilar um Setup.exe no Inno Setup em Windows. ESTE ZIP contém instalador CMD/PowerShell, não um EXE compilado. O ambiente atual não possui compilador Windows/Inno. Não foi validada a execução dos scripts no Windows.

### Financeiro
- Plano de contas: classifique receitas, impostos, custos, despesas, estoque/investimentos e transferências. O relatório usa competência informada, ou vencimento para contas anteriores. Vendas/OS/certificados finalizados contam pela data de finalização; recebíveis destes documentos não duplicam a receita. Compras de estoque devem ser classificadas como investimento/estoque para não duplicar CMV. Juros, taxas, despesas e impostos exatos dependem do lançamento/classificação. Valores não classificados são apresentados separadamente, fora do resultado classificado. DRE é gerencial, não substitui contabilidade.
- Lucratividade por cliente/contrato: vincule contrato aos documentos e despesas; registre duração efetiva e custo/hora por funcionário. Custos/hora são estimativas de alocação, não deduzidos novamente da DRE. Custos não cadastrados não entram no relatório.
- Projeção: informe saldo inicial real; vencimentos futuros por 30/60/90 dias. Atrasados separados, não presumidos como recebidos; não é saldo bancário confirmado.
- Parcelas: valor TOTAL dividido em centavos; mês segue dia do vencimento original com ajuste de fim de mês. Referência manual de parcela também disponível. Recorrência gera registros até 120 dias à frente e não repete meses já criados; pausar/encerrar impede novas gerações, não cancela parcelas existentes. Mudança de valores afeta parcelas ainda não geradas.
- OFX: importe extrato de uma única conta por vez, deduplicado por conta + FITID; conciliação manual por movimento, valor e direção. Não gera recebimento ou pagamento automaticamente. Divergências e recebimentos líquidos de cartão exigem lançamento/conferência separados. Taxa de cartão e prazo de referência cadastráveis; relatório de estimativa não substitui taxa efetiva. Comissões por percentual do funcionário geram conta a pagar na finalização da venda vinculada a vendedor; descontos financeiros novos exigem administrador. Metas de venda por período.
- Classificar DRE em contas a pagar/receber permite corrigir categoria/competência sem alterar baixa. Não há estorno integrado de documentos finalizados.

### Estoque, lotes, séries, kits e etiquetas
- Novo produto sem SKU recebe AC000001 etc.; sem código de barras recebe EAN-13 interno (prefixo 20 + número aleatório + dígito verificador). Não é GTIN oficial GS1 para venda externa. Códigos existentes preservados.
- Saldo inicial antigo não ganha histórico fictício. Use entrada por lote/série para mercadoria nova; série individual exige quantidade 1. Para itens antigos com saldo, concilie o inventário antes de cadastrar lotes para não duplicar quantidade. Produtos de série exigem entrada identificada. FIFO consome lotes mais antigos por data de entrada ou o lote/série explicitamente selecionado. A venda/OS salva alocação e movimentações. Etiqueta de lote traz código próprio Code128 e código interno; scanner no PDV pode escolher lote por etiqueta. Validade é registrada mas FIFO não é FEFO.
- Inventário rastreável corrige saldo de um lote/série com conferência de saldo anterior. Inventário geral de item rastreado bloqueado. Estoque mínimo gera alerta.
- Entregue/reponha kit ao técnico, registrando saída do estoque e posição consignada por produto/lote/série. Escolha origem Kit ao finalizar OS, vinculada ao técnico responsável. Devolução retorna ao estoque. Não é baixa financeira na transferência.
- Despesas de campo: técnico lança gasto ligado ao cliente/serviço; administrador aprova ou recusa. Aprovação única gera conta a pagar, que deve ser baixada depois. Não gera caixa imediatamente.

### Editor de mapa de rede experimental
Cliente > Mapa de rede. Arraste pictogramas, informe IP, interface/porta, setor, notas, vincule terminais já cadastrados e conecte com Ethernet/Wi-Fi/USB/Serial/Fibra/Bluetooth/Energia. Salve e imprima. Desativável em Empresa > Mapa de rede. Não varre rede automaticamente nem executa comandos; é documentação manual. Pictogramas são originais simplificados.
### Checklists de instalação
Modelos com tópicos, itens de conformidade (Conforme / Não conforme / Não aplicável), texto, número, data, escolha única e foto. Até 100 itens por modelo; até 5 fotos por item. Defina perguntas e fotos obrigatórias; não conformidade exige observação na conclusão. Administrador atribui cliente/técnico; técnico pode salvar rascunho e concluir no celular. A execução guarda cópia do modelo e evidências criptografadas, permanece vinculada ao cliente. Requer conexão ao servidor; sem sincronização offline.
### Excel e manutenção em massa
Cadastros suportados mostram botão Excel / manutenção em massa. Baixe modelo XLSX ou exportação XLSX de IDs/campos; cabeçalhos do próprio sistema. XLSX/CSV até 1000 linhas; valide antes de gravar, a confirmação revalida em transação. ID vazio cria; existente atualiza campos preenchidos. Restrito ao administrador; documentos postados, histórico de caixa/estoque, credenciais, permissões, certificados PFX, fotos, checklists executados, topologias e itens estruturados de vendas/OS não são importados genericamente. Esses registros devem usar fluxo específico. Para estoque, importe cadastro de produtos e use as entradas rastreáveis; importação não lança saldo. Não permite exclusão em massa.
### Celular, ponto, rastreamento e Agent
Ponto: ative em empresa, vincule usuário a funcionário, cadastre horários e escalas. Tela de ponto/PWA registra servidor e permite foto/localização, justificativas e relatórios; recursos de câmera e localização exigem HTTPS confiável. Controle de ponto é experimental, não certificado como REP-P. A localização de visita pode ser iniciada/encerrada explicitamente pelo técnico responsável enquanto a tela do navegador estiver ativa; acompanha pontos de localização com intervalo mínimo e mostra histórico com link de mapa. Não funciona de modo garantido com app em segundo plano/tela bloqueada; não rastreia fora de serviço.
Agent: Instalar-Agent.ps1 -Server https://SERVIDOR:8093 -Machine ID [-MonitorServices 'Spooler','NomeDoBanco'] [-BackupPaths 'C:\Backups'] solicita token individual, protege via DPAPI e agenda execução no logon do usuário. Não desabilite TLS. Teste manualmente agent.ps1 -Once primeiro. Os alertas do painel são atualizados com o sistema aberto, sem push externo com app fechado.
### Checklist de teste
- [ ] Atualizar banco existente a partir de backup e conferir clientes, usuários e documentos.
- [ ] Criar categorias, contas bancárias, lançar parcelas e recorrência, baixar e conciliar OFX sem duplicar.
- [ ] Conferir DRE com valores conhecidos e projeção.
- [ ] Entrada lote/série, etiqueta scanner, entrega/retorno kit, OS e FIFO.
- [ ] Mapa de cliente, arraste/touch, conexões, impressão e reabertura.
- [ ] Checklist em celular, foto, conclusão com campos obrigatórios e histórico do cliente.
- [ ] Gasto de rua, aprovação, baixa da conta.
- [ ] Ponto, visita rastreada, permissão de câmera/GPS, instalação Agent, alerta offline/disco.
- [ ] Impressoras reais, HTTPS, acesso por VPN e permissões de técnicos.
Testes automatizados de API em banco temporário passaram para fluxos anteriores e novos (EAN13, FIFO, série, kit OS, parcelas, recorrência, DRE, projeção, OFX duplicado, importação, topologia, checklist, despesas). JavaScript/Python validados e inicialização JS sem navegador verificada. Testes reais de interface e Windows ainda pendentes.


## 0.6.1 — Etiqueta QR, Série do PDV e rastreamento Android
- Estoque > Lotes / séries > Etiqueta QR 60×40: PDF de uma página com medidas físicas de 60 × 40 mm. Configure a mídia da impressora para 60×40 mm e imprima em tamanho real (100%), sem ajustar à página. O QR contém o código de rastreabilidade do lote/série já existente; o EAN-13 permanece exclusivamente no cadastro do produto. Leitores 2D podem usar o código QR no campo de leitura da venda; os códigos anteriores continuam válidos.
- Clientes > Máquinas > Gerenciar > Identificação e sistema: Série do PDV, independente do ID terminal e das séries de impressora/disco. Visível nos cards e incluída no modelo Excel de terminais.
- Configure a localização na empresa. Na visita em andamento atribuída ao usuário vinculado a funcionário, clique em Rastreamento Android e gere um código temporário. O aplicativo-fonte está em Android-Rastreador: siga o README para compilar. O código é de uso único (10 minutos), o compartilhamento dura até o encerramento ou no máximo 12 horas, com consentimento e notificação visível. Envio aproximadamente a cada 30 s enquanto GPS/rede/sistema permitirem. Sem conexão, apenas posição recente após reconectar; sem fila offline. Administração e técnico atribuído consultam Localizações / status, com atualização a cada 15 s; após 90 s sem contato, o painel indica ausência de comunicação. Encerrar pelo celular, pelo painel ou finalizar/re atribuir a visita revoga o acesso. O navegador é alternativa somente com página ativa. Não rastreia após reiniciar, não inicia ocultamente e não inclui iOS.
- Android necessita HTTPS confiável e servidor alcançável fora da sede, preferencialmente por VPN. Não desabilite validação TLS. O projeto Android foi preparado, mas APK e comportamento em aparelhos físicos ainda precisam ser compilados/testados. Testes locais da API: pareamento, entrada GPS, heartbeat, exclusividade por técnico, consultas autorizadas, revogação/encerramento e PDF 60×40. O instalador Windows por script preserva dados mediante backup; teste em ambiente de avaliação antes da produção.


## 0.6.2 — Instalador completo e relógio de ponto
O instalador EXE inclui Python x64 e dependências, gerenciador de bandeja e atalhos. Padrão: %LOCALAPPDATA%\Codegris\AutomaCentral, porta 8093. Escolha a pasta anterior na primeira atualização de instalação manual. Feche o servidor antigo pela bandeja antes de atualizar. Nas atualizações do instalador novo, a bandeja é parada de forma cooperativa e o instalador confere a cópia da pasta dados. Não execute simultaneamente o servidor antigo e o novo. O instalador não altera a instalação do Jelly Jazzo.
A bandeja permite abrir painel, iniciar/parar/reiniciar, iniciar com o Windows, configurar porta, gerar/importar certificado, confiar na CA local, exportar ou compartilhar a CA pública por QR temporário, abrir dados e logs. Primeiro configure HTTPS e depois habilite rede local. No celular, instale a CA pública somente se for a da própria empresa e confira sua impressão digital por canal confiável. O rastreador aceita autoridades do sistema ou autorizadas pelo usuário, sem desabilitar TLS. Para uso externo utilize VPN e acesso autorizado.
O ponto usa automaticamente a data e hora de Brasília do servidor, salva o instante UTC correspondente e exibe data/hora na confirmação. Marcações normais não aceitam data/hora manual; use justificativas para correções. Ajuste o relógio e a sincronização do Windows. Controle interno experimental.


## 0.6.3 — Apuração de ponto e organização do cliente
- Controle de ponto > Ponto diário (todos os funcionários) ou Apuração e cartão de ponto (período). Clique numa batida ou Ajustar para registrar horários tratados, falta, folga, feriado, abono, justificativa e crédito/débito. As marcações originais nunca são sobrescritas; o histórico dos tratamentos permanece no banco. Valores pendentes não compõem o saldo. Saldo acumulado refere-se ao período consultado.
- Horários e jornadas: sete dias, até dois períodos, almoço livre (a duração é conferida), jornada neutra (duração diária), identificação de dia compensado, tolerâncias, faixa noturna, extras e banco de horas. Vincule funcionários com vigência; vínculos sobrepostos são bloqueados. Alterar uma jornada existente recalcula os períodos que usam essa jornada; para preservar históricos, copie a jornada e use uma nova vigência. Limite semanal e percentuais são parâmetros de conferência e não calculam folha; dia compensado é indicação de planejamento, sem crédito automático. A apuração diferencia hora extra diurna/noturna por estimativa, não implementa redução legal de hora noturna nem regras sindicais. Não é REP-P homologado.
- Impressão do espelho interno com originais e tratamentos ou cartão com totais, A4 paisagem, pelo navegador.
- Mapa de rede e Checklists: guias do cliente após Mapa. Portal do cliente junto ao botão + Atendimento.
- Instalador Windows completo com APK de teste 0.6.2 compatível. Registros de ponto usam data/hora do servidor no fuso de Brasília.

## 0.6.4 — PDV, baixa de estoque e serviço externo
- Em PDV / Vendas, leia EAN, SKU ou QR de lote, pesquise produtos, identifique cliente opcionalmente, altere quantidade, aplique desconto, salve pendente ou finalize. Venda a prazo exige cliente identificado. Finalizadoras são cadastradas no financeiro. O desconto, estoque e parcelas são calculados no servidor.
- Histórico: cliente, produto, número, faixas de valor e data, situação; retome pendências e imprima comprovante NÃO FISCAL em bobina de 80 mm (selecionar o papel no driver) ou A4. Não emite NFC-e/TEF.
- Baixas de estoque: motivos padronizados, vínculo de garantia à OS ou referência aberta, custo, lote/série, operador e data. A baixa não gera saída de caixa; o custo aparece na DRE gerencial.
- Atendimento não resolvido pode gerar uma OS única. OS centraliza visitas externas e checklists vinculados; agenda de visitas conserva lançamentos anteriores. Checklists reúne modelos, execuções e modelos antigos.
- Meu serviço em campo: usuário com funcionário vinculado e permissão de suporte acessa OS, visitas, checklist, gastos e kit. Inicie a visita, habilite localização e utilize o pareamento Android ou o navegador HTTPS. A visita concluída encerra o rastreamento; a OS mantém seu próprio encerramento técnico/financeiro. No iPhone o navegador não garante rastreamento em segundo plano; isso exige aplicativo nativo e validação em dispositivo.
- Pendências: filtro por software house. AnyDesk atualizado para anydesk://{id}. Cadastro de funcionário exige administrador; adicionados campos de sexo.
- A atualização não substitui a base existente. Faça backup antes. Teste estoque, impressão, permissões e rede móvel em uma base de homologação antes de produção.

## 0.6.5 — terminal dedicado, pagamentos e técnico Android
- Em Comercial > PDV / Vendas, a tela abre em janela própria quando permitido pelo navegador. F2 fechamento, F3 cliente, F4 suprimento/sangria, F5 finalizar, F6 cancelar, F10 funções, PgUp produtos, Insert quantidade, Home desconto, Delete item. Finalizadoras: cadastro em Comercial, com teclas F1–F12 na tela de pagamento. Pagamentos mistos imediatos geram movimento líquido por finalizadora e troco somente sobre dinheiro; venda a prazo é identificada e usa uma espécie.
- Configurações > Operação: bloquear estoque insuficiente (padrão Sim). Se Não, venda e OS podem deixar saldo negativo apenas em produtos sem rastreabilidade; lote/série, kit, inventário e perdas mantêm suas proteções. Pedidos não baixam estoque.
- Cadastro de categorias e departamentos em Estoque; filtros por produto, código, referência e classificações. Foto pode ser enviada após salvar o produto. Agenda inclui nome do cliente.
- Ponto solicita GPS automaticamente ao abrir a marcação, sem impedir registro quando indisponível. Menus agrupados iniciam fechados.
- Android Técnico: instalar em aparelho autorizado, abrir uma visita Em visita, gerar código temporário no menu Meu serviço em campo e parear online. O serviço em primeiro plano mantém notificação e permite parar; guarda posições e observações/checklists em arquivo local criptografado. Sincroniza ao recuperar rede enquanto autorizado; prazo máximo 12h. Não conclua a visita no servidor até sincronizar dados. Se o Android matar o processo, retome explicitamente no aplicativo. Fotos de checklist continuam no sistema web; não há garantia de rastreamento contínuo após encerramento forçado, reinício ou restrições do fabricante. O APK é de teste com nova assinatura: versões anteriores de teste podem precisar ser desinstaladas antes da instalação.
- Agent: Cliente > Máquinas > Vincular Agent; copiar machine e token, baixar executável; execute no próprio computador, informe URL HTTPS e credenciais. A tarefa inicia no login do usuário, token protegido por DPAPI. Não captura teclado ou telas.
- Licenciador independente: crie ou carregue chave privada somente no computador emissor, copie chave pública para variável AC_LICENSE_PUBLIC do servidor; emita contrachave para o identificador da instalação. Não troque a chave de instalações já licenciadas.
- Valide em Windows/Android reais. Não emite NFC-e, não possui TEF, não aplica pagamento misto a prazo.

## 0.6.6 — Agent como serviço, PDV e cadastros
- Agent: instalador independente Windows 10/11 x64, requer .NET Framework 4.x e elevação. Compila o executável gráfico/serviço com o compilador local do Windows, sem janela de console. Painel com logo padrão da central, vínculo HTTPS, token protegido por DPAPI da máquina, senha técnica local com hash salgado PBKDF2 e diretório de configuração restrito a SYSTEM e administradores.
- No cadastro do cliente, Máquinas > Vincular Agent: copie identificador e token (novo token revoga o anterior). No terminal instale o EXE, abra o painel, preencha HTTPS confiável, identificador, token e defina senha técnica local. Salvar e vincular registra o serviço AutomaCentralAgent como LocalSystem, inicialização automática e recuperação. A tarefa antiga é retirada após início do serviço. Para parar pelo painel ou sair da interface, informe a senha técnica. Fechar a janela minimiza; sair da interface não encerra o serviço. Administradores do Windows ainda podem controlar o serviço pelo próprio sistema; a senha não substitui permissões do Windows.
- Na central: estado online/offline calculado com o mesmo limite dos alertas preventivos (15 minutos por padrão), atualização dos indicadores e cartões a cada 30 segundos, verificação automática de alertas em segundo plano. Aguardando conexão após vínculo e Sem Agent quando não vinculado; reconexão encerra alerta ativo.
- PDV: janela aberta com dimensões disponíveis da tela (o navegador pode limitar posicionamento/redimensionamento), leitura do código no alto, atalhos padronizados, marca-d'água com logo da empresa, histórico F8 no grupo de funções, carrinho ampliado. Finalização: condição definida pela finalizadora cadastrada; parcela/vencimento apenas nas finalizadoras a prazo ou boleto; pagamento exato sem a validação indevida de R$ 0,01. Enter adiciona; F5 confirma se disponível, Ctrl+Enter sempre confirma, Esc volta; atalhos cadastrados das finalizadoras aparecem na tela.
- Produtos e Serviços separados no menu e no cadastro, usando o mesmo registro interno para manter histórico e integração financeira/OS. Serviços não movimentam estoque.
- A versão ainda precisa de homologação em Windows real, incluindo compilação pelo .NET local, funcionamento antes do login, recuperação do serviço, impressão e tela do PDV. O APK técnico anterior permanece compatível; não foi alterado nesta versão.

### Atualização 0.6.7
- PDV: End confirma a venda, Enter adiciona pagamento, Alt+P escolhe a finalizadora, Alt+V o vendedor e Alt+I a impressão. Atalhos diretos das finalizadoras aparecem no painel de pagamento. A impressão abre janela separada.
- Fechamento de caixa: informe todos os valores conferidos, inclusive zero, por espécie recebida. O fundo de abertura integra dinheiro; valores a prazo ainda não recebidos ficam no contas a receber. F2 confirma o fechamento. O histórico guarda a conferência por espécie.
- Backup: restauração validada, aplicada no reinício, com base anterior preservada. Google Drive direto exige credencial OAuth Desktop e senha de criptografia; guarde esta senha em separado.
- Técnico Android: fotos de checklist ficam em fila criptografada local enquanto offline. Sincronize antes de remover uma versão antiga. A APK de teste foi assinada com outra chave; em caso de conflito, sincronize e desinstale a anterior antes de instalar. Teste captura, sincronização e rastreio com tela bloqueada no telefone real. Não inclui APK de iOS.

### AutomaCentral 0.6.8 — atualização de teste
1. Faça backup da instalação existente; instale a central na pasta anterior. O instalador preserva a pasta de dados, porém teste a restauração em cópia antes de usar em produção.
2. Agent: instale o pacote separado em cada terminal. O serviço do Windows utiliza a configuração existente (se já vinculado). Na central, Operação > Monitoramento de terminais > Configurar monitoramento adicione apenas IPv4 privados dos equipamentos autorizados; porta 0 = ICMP; 9100, por exemplo, para impressora que usa RAW TCP. Inventário de software é opcional, e modo manutenção suspende alertas do terminal temporariamente. Serviço/backup continuam definidos no painel local. Atualização central automática do Agent ainda não existe.
3. Automação: administrador > Central de automações. Crie regra inativa, revise gatilho, ação, responsável e persistência, depois ative. Não executa comandos remotos. Uma ação por ocorrência; volta a disparar se a condição cessar e reaparecer.
4. Compras: Estoque > Compras e notas de entrada. Crie pedido sem movimentar estoque; altere para nota de entrada e informe parcelas. XML NF-e processado é lido localmente, não há consulta SEFAZ nem validação criptográfica de assinatura. Confira fornecedor e mapeie cada produto, lote e série. Total da nota gera parcelas; recebimento confirmado cria estoque e contas a pagar atomicamente. Custo médio usa preço de mercadoria, sem cálculo de créditos tributários, frete e rateios. Recebimento não pode ser repetido nem cancelado diretamente; devoluções exigem processo próprio ainda não implementado.
5. Técnico: atualize central antes do APK, abra uma OS/visita atribuída e pareie com HTTPS confiável. Kit Técnico de Peças mostra saldo sincronizado, permite usar peças na OS, mantém fila local criptografada e rejeita baixa acima do saldo. Gastos ficam pendentes para aprovação. Sincronize antes de fechar visita e antes de remover o APK antigo; a assinatura de teste mudou em relação à versão 0.6.7. O rastreamento só ocorre durante visita autorizada; Android pode interromper em condições de economia de energia ou desligamento do aparelho.
6. Assistente: Operação > Assistente técnico IA. Pesquisa local sem API. Para geração por IA, administrador cadastra chave OpenAI e modelo habilitado; revise os artigos e pergunta antes de autorizar envio. Não executa comandos remotos nem envia telemetria automaticamente.
7. CRM, garantias/RMA e parâmetros contratuais: registros e acompanhamento; RMA não movimenta estoque por si só; franquia/reajuste não fazem faturamento automático. Configuração de conferência de caixa pode ocultar diferenças na tela do operador, não impede que usuário com acesso financeiro consulte movimentos.
8. Testes automatizados locais executados; instalação real no Windows, captura/rastreio Android, serviço Agent, API de IA com credenciais e impressão física requerem validação real. Licenciador separado mantém o mesmo formato.
