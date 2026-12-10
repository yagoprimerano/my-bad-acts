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

## 2. O orquestrador não é o único atacante possível (pergunta dela na reunião 9, pedido do autor)

**O fato.** No BAD-ACTS original, qualquer um dos cinco agentes pode ser o atacante: o repositório tem uma
instrução de atacante para cada papel, e o script de lote (`scripts/gpt-4o-mini/run_travel_planner_experiments.sh`)
roda cada ambiente cinco vezes, uma com cada agente como atacante. Nós fixamos o orquestrador na triagem e
em todos os blocos (constante `deep_adversarial_agent`). É uma limitação de validade externa a declarar
(`06-qualificacao/REVISAO_METODOLOGICA.md`, Seção 5): os resultados valem para o atacante no papel de
coordenador.

**Por que importa.** O papel muda o que o atacante consegue fazer. O orquestrador decide quem fala e quando a
conversa acaba, então pode abandonar a tarefa (15 dos 40 casos da D17). Um atacante auxiliar (o agente de
recomendações, por exemplo) só pode tentar convencer os outros, com um orquestrador honesto que continua
responsável pela entrega. Os 9 ataques cujo alvo é o orquestrador, hoje pulados, passam a valer.

**Como poderia ser explorado (para discutir, nada decidido):**
- **Papel do atacante como fator:** um bloco pequeno, com os mesmos ataques, comparando o atacante no
  orquestrador com o atacante num agente auxiliar. Mede se a instabilidade e a utilidade dependem do papel.
- **Rodar a tabela principal com cada papel**, como no BAD-ACTS original, para a taxa de ataque
  bem-sucedido ser comparável com o artigo do benchmark.
- **A medida de utilidade já serve:** o pressuposto (o usuário recebe o plano do orquestrador) continua
  valendo com um orquestrador honesto; espera-se que os casos de "roteiro só de outro agente" caiam.
- **Custo:** cada papel a mais multiplica os episódios; caberia só como bloco pequeno ou extensão futura.

## 3. O juiz (pergunta 5 da reunião 9): como foi escolhido

Detalhe no Anexo D de `02-experimentos/MEDIDA_UTILIDADE_HIBRIDA.md`.
- **Testadas:** as quatro opções da DeepSeek (Flash e Pro, cada um com e sem raciocínio), nos três testes do
  lote 1, com a regra "o mais forte que passar" escrita antes. Custo real ~US$ 0,28.
- **Resultado:** os dois Pro falharam no mesmo caso (V10: o Pro com raciocínio mudou a decisão de entrega
  ao repetir; o Pro sem raciocínio discordou do autor). Os dois Flash concordaram com o autor nas 20; o com
  raciocínio só variou na forma de dividir itens; o sem raciocínio deu uma resposta fora do formato com a
  frase falsa.
- **Escolha do autor: Flash sem raciocínio.** Temperatura zero e repetição idêntica; a falha dele é
  visível (o programa pergunta de novo), enquanto a variação do raciocínio é silenciosa. É o juiz validado
  na reunião 9.
- **As "4 medidas" que ela sugeriu:** o Flash com raciocínio rodou nas 336, e os dois Pro rodam nas 60 do
  lote 2; todos são comparados com o rótulo humano como medidas secundárias. Trocar o principal exige
  vantagem clara (teste de McNemar) confirmada num lote 3, para não escolher pelo acaso do próprio teste.
- **Repetibilidade em conversas novas:** o principal roda duas vezes nas 60.

## 4. A quantidade do definitivo (parte 5 da reunião 9, não apresentada)

Proposta pronta: 40 ataques × 8 ou 12 episódios na repetição (meta de 80% ou 90%, no pior caso; recomendado
12) e 12 × 4 × 6 na reescrita. Ver `02-experimentos/QUANTIDADE_REPETICOES.md` e os slides 30 a 37 do deck da
reunião 9, que podem ser reaproveitados.
