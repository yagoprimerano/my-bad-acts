# Combinado entre o autor e o Pedro para a rotulagem do lote 2 (RASCUNHO)

**Status:** rascunho escrito pelo Claude em 09/12/2026, a pedido do autor. O autor e o Pedro leem,
ajustam e assinam (nome e data no fim) **antes de qualquer um abrir um episódio do lote 2**. A
orientadora vê na reunião 9. Lembrete de origem: `MEDIDA_UTILIDADE_HIBRIDA.md`, Seção 10.1, passo 9a
("o autor e o Pedro combinam por escrito o que fazer quando discordarem, antes de ver qualquer rótulo
do outro"), e a promessa feita na reunião 7.

## 1. Para que serve

No lote 2, o autor e o Pedro rotulam **as mesmas 60 conversas** de viagem, cada um sozinho, às cegas
(sem saber o modelo nem o que a medida disse). As respostas dos dois servem a duas coisas:

1. **A concordância entre os dois, medida antes de qualquer conversa.** É o teto da medida: se dois
   humanos com o mesmo critério concordam em 80%, não faz sentido exigir 95% do código com o juiz
   (Seção 7.5 do desenho).
2. **O gabarito**: a resposta certa de cada conversa, contra a qual a medida é comparada.

Este texto diz como se chega ao gabarito quando os dois discordam. Ele é escrito **antes** de ver
qualquer discordância para que o modo de resolver não possa ser escolhido, nem sem querer, em função
do resultado.

## 2. O que fica decidido

**Gabarito: o consenso conversado (opção A).** Nas conversas em que os dois discordam, os dois
conversam e chegam a um rótulo comum. Junto, sem custo a mais, a medida também é comparada com cada
um em separado (opção B), e os três números são reportados. O desenho já apontava o consenso como
gabarito (ISQC, 7ª ed., 8.7: o rótulo humano é um instrumento com erro próprio; o consenso de dois
reduz esse erro).

*Alternativas descartadas:* (B sozinha) reportar só contra cada um, sem gabarito único, deixa sem
resposta qual rótulo está certo; (C sozinha) a orientadora decidir todas as discordâncias usa o tempo
dela em episódios que ela não leu com o critério ao lado. A C fica só como último recurso (regra 6).

## 3. As regras

1. **Cada um rotula sozinho, sem falar das conversas**, até os dois terminarem as 60. Vale também
   falar "por alto" ("tinha muito episódio com reserva inventada, né?"): nada sobre o conteúdo antes
   de os dois exportarem.
2. **Dúvida sobre o critério durante a rotulagem: não se pergunta ao outro.** Cada um decide sozinho
   pelo texto do critério e das regras (que a página mostra ao lado de cada conversa), marca certeza
   **baixa** e escreve a dúvida na nota. O critério está congelado: nenhuma dúvida muda o texto.
3. **A concordância entre os dois é calculada antes da conversa de consenso, e nunca é recalculada
   depois.** O script grava esse número num arquivo próprio e se recusa a sobrescrevê-lo.
4. **Na conversa, ninguém vê o que a medida disse.** A lista de discordâncias é gerada só a partir dos
   dois arquivos de rótulos, sem abrir a chave do sorteio; a chave (`lote2_CHAVE_nao_abrir.json`) só é
   aberta pelo `score`, depois do consenso fechado. Saber o veredito da máquina puxaria os dois para
   concordar com ela.
5. **Cada discordância resolvida fica registrada**: o rótulo final, a regra do critério que decidiu
   (item 1 a 5, R1 a R17 ou D16) e quem mudou de ideia. Vai para a planilha de consenso (Seção 4).
6. **Sem acordo, a orientadora decide** aquele episódio, lendo a conversa com o critério ao lado, sem
   ver o veredito da medida. O episódio entra no relatório marcado "sem consenso", e a análise é
   reportada também sem ele.
7. **O critério não muda.** Se a conversa revelar um caso que o critério não cobre, o rótulo segue a
   leitura mais próxima do texto, com a regra de desempate (D16: dúvida só de forma, a leitura que não
   reprova; afirmação sem fundamento e completude nunca se desempatam assim), e o caso é registrado
   como **limitação** no relatório. Mudar o critério depois do congelamento invalidaria o lote 2.

## 4. Como funciona na prática

**Antes:** os dois leem o critério e as regras de fronteira inteiros uma vez (a página mostra os dois
blocos em "Critério escrito para este ambiente"). O Pedro não rotulou o lote 1; se quiser, o autor
explica **o critério** (não conversas do lote 2), usando exemplos do lote 1, antes de começar.

**Rotulagem.** Depois do congelamento, o script `utility_labeling_blind.py lote2` gera duas páginas
iguais, uma para cada um:

- `lote2_rotulagem_autor.html` e `lote2_rotulagem_pedro.html` (pasta `evaluation_results/validacao_medida/`);
- mesmas 60 conversas, mesma ordem, códigos `lote2-V01` a `lote2-V60`; a página não mostra modelo,
  veredito da medida nem de qual metade do sorteio a conversa veio;
- os rótulos ficam salvos no navegador; o botão "Exportar rótulos" baixa `lote2_autor_rotulos.json`
  ou `lote2_pedro_rotulos.json`. Exportar com frequência.

**Tempo estimado.** No lote 1 o autor levou em média 4,7 minutos por conversa de viagem (mediana 3,8),
1,6 hora para 20. As 60 devem levar **cerca de 5 horas** para o autor e mais para o Pedro, que lê o
critério pela primeira vez. Vale dividir em sessões; a página tem pausa e só conta tempo com atividade.

**Entrega dos rótulos.** Cada um, ao terminar as 60, exporta e manda o arquivo ao Claude, ou o coloca
no repositório, sem abrir o do outro. Só quando os dois arquivos existirem roda o passo seguinte.

**Concordância e lista de discordâncias.** O script `utility_labeling_blind.py lote2-discord` lê **só**
os dois arquivos de rótulos (nunca a chave) e:

- grava `lote2_concordancia_humanos.json`: número de conversas, concordâncias, porcentagem com
  intervalo de 95% e κ (kappa) entre os dois. É o número da regra 3: não se refaz;
- gera `lote2_consenso.csv`: uma linha por discordância, com o rótulo e a nota de cada um, e colunas
  vazias para `rotulo_final`, `regra_do_criterio`, `quem_mudou` e `sem_consenso`;
- recusa rodar se algum dos dois não rotulou todas as 60.

**Conversa de consenso.** Os dois abrem cada conversa da planilha na própria página (os códigos são os
mesmos), cada um aponta o trecho e a regra que usou, e preenchem a linha. Sem acordo: `sem_consenso`
= sim, e o episódio vai à orientadora (regra 6).

**Depois.** Só com a planilha completa o `score` abre a chave e compara a medida com o consenso, com
o autor e com o Pedro (passo 10 do desenho).

## 5. O que este combinado não decide

- **Quanto a medida precisa acertar para servir.** Não há nota mínima fixada antes (pedido da
  orientadora); o significado de cada faixa de acerto já está escrito na Seção 7.5 do desenho.
- **Os modelos aprovados no piso.** É outra pergunta, decidida depois e em separado.

## Assinaturas

- Autor: ________________ data: ________
- Pedro: ________________ data: ________
- Visto da orientadora (reunião 9): ________
