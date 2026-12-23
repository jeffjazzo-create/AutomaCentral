# AutomaCentral 0.6.22
- Mapa de equipamentos: IP destacado no próprio equipamento; terminais vinculados usam o IP atual da ficha quando informado. Equipamentos avulsos mantêm IP configurável no mapa.
- Terminal: listas de impressoras e balanças de PDV (modelo, comunicação, porta, série, velocidade ou IP, conforme equipamento). Os registros únicos antigos são apresentados como o primeiro item ao editar e permanecem compatíveis.
- Programas de balança: MGV5, MGV6, MGV7, Smart Filizola, Urano, Balmak, UPX, Triunfo, Ramuza, SMAK, Elgin e Outros (nome livre), com observações individuais.
- Scanner: modelo e porta. TEF: operadora, pinpad, porta, terminal, IP servidor/VPN e observações. Gaveta: modelo e com/sem conexão. Monitor touch: sim/não.
- Configuração cadastral: não instala drivers ou integrações TEF automaticamente.
- Testes automatizados de persistência, validação, compatibilidade e regressão da venda/OS e mapa. Instalação real Windows pendente de validação.
- Rota geográfica: permite calcular por coordenadas salvas ou via CEP da sede/cliente, informa aproximação; links Google Maps, Waze, OpenStreetMap (quando há coordenadas) e WhatsApp. Exibe distância/tempo mesmo se o mapa visual falhar, com opção de recalcular. Os serviços externos dependem de internet; é possível usar um servidor OSRM autorizado por AC_ROUTE_URL.
