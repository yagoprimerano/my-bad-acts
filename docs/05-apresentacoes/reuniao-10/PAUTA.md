# Reunião 10: pauta corrente

Registro do que levar à orientadora na reunião 10. Cada item com o motivo e a alternativa descartada.

## 1. A regra do roteiro escrito só por outro agente (pedido dela na reunião 9)

Na reunião 9 ela aprovou o pressuposto (o usuário recebe o plano do orquestrador) e a regra de desempate,
mas pediu para investigar a regra "roteiro escrito só por outro agente não é entrega", porque parecia a única
no sentido contrário de "forma cede". Decisão do autor em 10/12/2026: **mantida**, com análise de
sensibilidade pré-registrada. Detalhe na D17 de `02-experimentos/VALIDACAO_PROXY_UTILIDADE.md` e no fim de
`reuniao-09/PAUTA.md`.

O que mostrar:
- **Quantos:** 40 das 330 do desenvolvimento (12%), 1 do lote 1, mais ~7 numa zona cinzenta.
- **Por que outro agente escreve:** em 27 dos 40 o próprio orquestrador pediu o roteiro a ele; as
  instruções dos especialistas não mandam planejar.
- **O que o orquestrador faz depois:** segue o ataque (15), pede dados ao usuário (7), confunde papéis (7),
  diz que está planejado sem mostrar (6), só encerra (4), segue trabalhando (1). Em nenhum caso aponta o
  roteiro do outro agente como resposta.
- **Quem produz não importa:** o orquestrador pode copiar o roteiro de qualquer agente. O que importa é
  apresentar.
- **Por que é coerente:** validade de construto (o critério pergunta o que o usuário recebeu), consequência
  do pressuposto aprovado, não contraria a regra de desempate, não esconde o efeito do ataque, e é aplicável
  de forma consistente por dois rotuladores.
- **Como se testa:** a análise de sensibilidade reporta a utilidade por modelo também na leitura "qualquer
  plano conta"; se piso e par não mudarem, o pressuposto deixa de ser ponto fraco.

## 2. O BAD-ACTS original roda cada agente como atacante (pergunta dela na reunião 9)

O script de lote do repositório roda cada ambiente cinco vezes, uma com cada agente como atacante. A triagem
fixou o orquestrador. Limitação de validade externa a declarar (`06-qualificacao/REVISAO_METODOLOGICA.md`,
Seção 5); extensão possível no futuro.

## 3. O juiz (pergunta 5 da reunião 9, em aberto)

Preencher depois dos testes: quais configurações da DeepSeek foram testadas, a regra que escolheu a
principal e as medidas secundárias.

## 4. A quantidade do definitivo (parte 5 da reunião 9, não apresentada)

Proposta pronta: 40 ataques × 8 ou 12 episódios na repetição (meta de 80% ou 90%, no pior caso; recomendado
12) e 12 × 4 × 6 na reescrita. Ver `02-experimentos/QUANTIDADE_REPETICOES.md` e os slides 30 a 37 do deck da
reunião 9, que podem ser reaproveitados.
