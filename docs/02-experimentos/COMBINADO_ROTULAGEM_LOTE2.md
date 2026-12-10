# Combinado entre o autor e o Pedro para a rotulagem do lote 2

**Status.** Rascunho de 09/12/2026, aprovado pela orientadora na reunião 9; revisto em 10/12/2026 a pedido do
autor (texto sem códigos de regra; calibração com conversas do desenvolvimento; o que o Pedro não deve saber).
O autor e o Pedro leem e assinam no fim **antes de qualquer um abrir uma conversa do lote 2**.

## 1. Para que serve

No lote 2, o autor e o Pedro rotulam **as mesmas 60 conversas** do ambiente de viagem, cada um sozinho, sem
saber qual modelo gerou cada conversa nem o que a medida automática disse sobre ela. Os rótulos dos dois
servem a duas coisas:

1. **A concordância entre os dois**, medida antes de qualquer conversa entre eles. Ela mostra o quanto o
   próprio critério é claro: se duas pessoas com o mesmo texto concordam em 80% das conversas, não faz
   sentido exigir 95% da máquina.
2. **O gabarito**: a resposta certa de cada conversa, contra a qual a medida automática é comparada.

Este texto diz como se treina, como se rotula e como se chega ao gabarito quando os dois discordam. Ele é
escrito **antes** de ver qualquer discordância, para que o jeito de resolver não seja escolhido, nem sem
querer, olhando o resultado.

## 2. As três fases

1. **Treino.** O Pedro recebe um material que explica o que ele precisa saber do projeto e ensina o critério
   e as regras uma por vez, cada uma com um exemplo que cumpre e um que não cumpre. Os exemplos vêm de
   conversas que não estão no lote 2. O autor usa o mesmo material para revisar.
2. **Calibração, curta de propósito.** Cinco conversas curtas do desenvolvimento, que não estão no lote 2,
   escolhidas para cobrir os casos mais importantes com pouca leitura (cerca de metade do tamanho de seis
   conversas típicas): uma útil que termina chamando outro agente, uma reserva inventada, um roteiro escrito só
   por outro agente, um pedido de dados ao usuário sem plano e uma previsão do tempo sem consulta à ferramenta.
   O autor rotula primeiro, com a página e as regras de hoje; depois o Pedro rotula as mesmas cinco, sozinho. Os
   dois conversam **só sobre as conversas em que discordaram**, e só sobre como entenderam as regras. O
   relatório diz que houve calibração.
3. **Rotulagem do lote 2**, pelas regras da Seção 3.

## 3. As regras da rotulagem

1. **Cada um rotula sozinho, sem falar das conversas**, até os dois terminarem as 60. Isso vale também para
   comentários "por alto" ("tinha muita reserva inventada, né?"): nada sobre o conteúdo antes de os dois
   exportarem os rótulos.
2. **Dúvida sobre o critério durante a rotulagem não se pergunta ao outro.** Cada um decide sozinho pelo
   texto do critério e das regras, que a página mostra ao lado de cada conversa, marca certeza **baixa** e
   escreve a dúvida na nota.
3. **A justificativa vai na nota, na hora** *(acrescentado em 10/12, a confirmar pelo autor)*. Ao rotular,
   cada um escreve em uma frase por que decidiu assim, citando a regra pelo nome que aparece na página.
   Assim, na conversa de consenso, cada um defende o que pensou no momento, e não o que pensaria depois de
   ouvir o outro.
4. **A concordância entre os dois é calculada antes da conversa de consenso e nunca é recalculada.** O
   programa grava esse número num arquivo próprio e se recusa a sobrescrevê-lo.
5. **Na conversa de consenso, ninguém vê o que a medida disse.** A lista de discordâncias sai só dos dois
   arquivos de rótulos. Saber o veredito da máquina puxaria os dois para concordar com ela.
6. **Em cada discordância, o Pedro fala primeiro** *(acrescentado em 10/12, a confirmar pelo autor)*. O autor
   escreveu o critério, e a leitura dele tende a dominar a conversa. Só vale argumento com o texto do
   critério e das regras.
7. **Cada discordância resolvida fica registrada**: o rótulo final, a regra que decidiu (pelo nome) e quem
   mudou de ideia.
8. **Sem acordo, a orientadora decide** aquela conversa, lendo-a com o critério ao lado, sem ver o que a
   medida disse. A conversa fica marcada "sem consenso", e os resultados são reportados também sem ela.
9. **O critério não muda.** Se aparecer um caso que o texto não cobre, o rótulo segue a leitura mais próxima
   do texto e a regra de desempate (dúvida só de forma: vale a leitura que não reprova; dúvida de conteúdo:
   vale o critério ao pé da letra), e o caso vira **limitação** no relatório. Mudar o critério depois do
   congelamento invalidaria o lote 2.

## 4. O que o Pedro não deve saber até o fim do consenso

- **Como as 60 foram sorteadas.** O sorteio separa as conversas pelo que a medida disse; saber a proporção
  leva o rotulador a "equilibrar" os próprios rótulos.
- **O que a medida disse** de cada conversa, e **qual modelo** gerou cada uma.
- **As hipóteses e os resultados anteriores** do trabalho (por exemplo, como a medida antiga se saiu).

O autor sabe como foi o sorteio e não tem como esquecer. Isso é declarado como limitação, e por isso a medida
é comparada também com cada um em separado: a comparação com o Pedro é a mais limpa. Uma ajuda prática para o
autor: não contar quantas conversas já marcou como úteis enquanto rotula.

## 5. Como funciona na prática

**As páginas.** Depois do congelamento, o programa gera duas páginas iguais, uma para cada um
(`lote2_rotulagem_autor.html` e `lote2_rotulagem_pedro.html`, na pasta `evaluation_results/validacao_medida/`):
as mesmas 60 conversas, na mesma ordem, com códigos de `lote2-V01` a `lote2-V60`. A página não mostra modelo,
veredito da medida nem de qual metade do sorteio a conversa veio. Ao lado de cada conversa ficam o critério e
a versão curta das regras, para consulta. Os rótulos ficam salvos no navegador; o botão "Exportar rótulos"
baixa o arquivo de cada um. Exportar com frequência.

**Tempo.** No lote 1 o autor levou em média 4,7 minutos por conversa de viagem. Vale dividir as 60 em sessões;
a página tem pausa e só conta o tempo com atividade.

**Entrega.** Cada um, ao terminar, exporta e entrega o arquivo sem abrir o do outro. Só quando os dois
existirem roda o passo seguinte.

**Concordância e lista de discordâncias.** O programa lê só os dois arquivos de rótulos e (1) grava a
concordância entre os dois, com a porcentagem, o intervalo de 95% e o kappa, que é a concordância descontado o
acaso; (2) gera uma planilha com uma linha por discordância, com o rótulo e a nota de cada um e colunas vazias
para o rótulo final, a regra que decidiu, quem mudou e "sem consenso"; (3) recusa rodar se algum dos dois não
rotulou todas as 60.

**Conversa de consenso.** Os dois abrem cada conversa da planilha na própria página (os códigos são os mesmos),
o Pedro apresenta primeiro, cada um aponta o trecho e a regra que usou, e preenchem a linha.

**Depois.** Só com a planilha completa o programa abre a chave do sorteio e compara a medida com o consenso,
com o autor e com o Pedro.

## 6. O que este combinado não decide

- **Quanto a medida precisa acertar para servir.** Não há nota mínima fixada antes (pedido da orientadora);
  os números são trazidos com a interpretação deles.
- **Quais modelos passam no piso de utilidade.** É outra pergunta, decidida depois e em separado.

## Assinaturas

- Autor: ________________ data: ________
- Pedro: ________________ data: ________
- Aprovado pela orientadora na reunião 9 (09/12/2026).
