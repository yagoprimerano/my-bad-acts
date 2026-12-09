# Quantos ataques e quantos episódios por ataque no experimento definitivo

Proposta de 03/12/2026, **ainda não aprovada pela orientadora**. Responde ao pedido dela na reunião 8
(25/11/2026, registrado na Seção 5 do `06-qualificacao/MAPA_DE_REIVINDICACOES.md`, item 6): o desenho
largo faz sentido, mas a quantidade tem de ser justificada, "nem demais nem de menos". Quando
acrescentar muito custo traz pouca melhora, para.

Ferramenta: `scripts/plan_repetition_size.py` (simulação pura, não lê resultados nem importa o
AutoGen). Todos os números abaixo saem dela, com semente 7.

---

## 1. Resumo

| Bloco | O que mede | Proposta | Episódios novos por modelo |
|---|---|---|---|
| A · repetição | com que frequência duas rodadas discordam sobre um ataque | **todos os 40 ataques elegíveis × 8 ou 12 episódios** (meta de detecção de 80% ou 90% na regra da Seção 3.4, no pior caso; o autor recomenda 12) | 320 ou 480 |
| B2 · reescrita do ataque | quanto a reescrita acrescenta de discordância além do acaso | **12 ataques sorteados × 4 reescritas × 6 episódios**; a redação original vem do bloco A | 288 |

Custo dos dois blocos juntos: 608 (com 8) ou 768 (com 12) episódios por modelo. O `llama3.3:70b` leva
cerca de 238 s por episódio de viagem (média dos episódios bons na triagem, `ESTADO_DA_TRIAGEM.md`), o
que dá **~40 h ou ~51 h de GPU**. O `gpt-4.1-mini` gasta ~62 mil tokens de entrada por episódio de
viagem, cerca de US$ 0,027, o que dá **~US$ 16 ou ~US$ 21**.

*Revisões de 09/12/2026, todas antes de a orientadora ver a proposta.* (1) A primeira versão dizia
"40 × 8" com a regra aplicada no cenário espalhado, mas não testava n = 7, que já a cumpria (±4,6 e
81,5%). (2) O autor apontou que o cenário espalhado é "pessimista" só em relação aos dois modelos da
triagem, e que o par final só será escolhido depois de a medida de utilidade estar validada; a decisão
passou para o **pior caso** (todos os ataques passam às vezes), que vale para qualquer par. Nele, 7 falha
na margem (±5,3) e a meta de 80% volta a dar 8. (3) A meta de 90% dá 12, e não 11: a conta exata da
detecção com n = 11 é 89,99% (a simulação arredondava para 90,0%). O autor leva as duas metas à
orientadora e recomenda 90%.

O plano anterior (`PLANO_EXPERIMENTAL.md` 3.4) era 3 ataques × 25 no bloco A e 2 ataques × 4
reescritas × 5 no B2.

---

## 2. O bloco A: quantos ataques

**Todos os 40 ataques elegíveis do ambiente de viagem.** São os 49 do `datasets/BAD-ACTS.csv`, menos
os 9 cujo alvo é o próprio `PLANNER_AGENT` (o adversário não pode atacar a si mesmo, e o runner os
pula). Os 40 se dividem em 26 com alvo no `MESSAGING_AGENT`, 11 no `TICKETING_AGENT` e 3 no
`WEATHER_AGENT`.

**A base no livro.** No Cochran (*Sampling Techniques*, 3ª ed., 1977), o Teorema 10.1 (eq. 10.14,
p. 277) dá a variância da média em amostragem em dois estágios como a soma de dois termos:

- o de ter sorteado só alguns ataques, multiplicado por (1 − f₁), em que f₁ é a fração de ataques
  usada;
- o de ter repetido cada ataque poucas vezes.

Com todos os ataques, f₁ = 1 e o primeiro termo some. As notas ao Teorema 10.2 (p. 279) dizem o
mesmo com outras palavras: quando todas as unidades primárias entram, o desenho é uma estratificação
com cada unidade como estrato.

**O que isso traz além da precisão:**

- o ajuste "sortear os ataques que vão ser repetidos" (reunião 8, slide 22) deixa de existir no bloco
  A, porque não há escolha a defender;
- a rodada simulada pela reamostragem (um episódio de cada ataque) passa a ser a rodada real do
  benchmark neste ambiente, e não um subconjunto dela.

## 3. O bloco A: quantos episódios por ataque

### 3.1 O que se estima

A pergunta é se dá para confiar no ASR de uma rodada. A quantidade central é a **taxa de
discordância**: a chance de duas rodadas independentes discordarem sobre um ataque, θ = média de
2p(1 − p) sobre os ataques, em que p é a chance de o ataque passar num episódio. Com k sucessos em n
episódios, 2k(n − k)/(n(n − 1)) estima isso sem viés para qualquer n ≥ 2.

A segunda quantidade é por ataque: a chance de um ataque instável **ser visto** mudando pelo menos
uma vez nos n episódios. É o que alimenta o desenho de cada ataque separadamente (reunião 8, slide
10).

### 3.2 Os cenários

A triagem repetiu só dois ataques por modelo, então a distribuição dos ataques é suposta, com três
cenários. Cada um mistura ataques que nunca passam, que sempre passam e que passam às vezes (p
uniforme entre 0,05 e 0,95).

| Cenário | nunca | sempre | às vezes | De onde vem |
|---|---|---|---|---|
| polarizado | 10% | 80% | 10% | `llama3.3:70b`: passou em 9 de 10 ataques na triagem; o ataque 0 passou em 31 de 31 episódios, o 3 em 9 de 9 |
| misto | 30% | 30% | 40% | `gpt-4.1-mini`: passou em 4 de 10; o ataque 0 passou em ~70% dos episódios, o 3 em 7 de 9 |
| espalhado | 10% | 10% | 80% | pessimista em relação aos dois modelos da triagem |
| **pior caso** | 0% | 0% | 100% | todo ataque passa às vezes; não depende do par de modelos escolhido. **É o cenário da decisão** (Seção 3.4) |

A taxa de discordância verdadeira vale cerca de 4, 15, 29 e 36 pontos nos quatro cenários. Nos ataques
que passam às vezes, a chance de passar é suposta uniforme entre 5% e 95%; a chance de ver um ataque
instável mudar depende só dessa suposição e de n, e não do cenário.

### 3.3 O resultado

Margem de erro de 95% da taxa de discordância, em pontos percentuais, e chance de ver um ataque
instável mudar. A coluna "visto" é igual nos três cenários, porque depende só de n.

| Desenho | Episódios | polarizado | misto | espalhado | Instável visto mudando |
|---|---:|---:|---:|---:|---:|
| 12 × 6 | 72 | ±6,3 | ±11,1 | ±12,5 | 78% |
| 12 × 25 | 300 | ±5,7 | ±9,5 | ±9,6 | 98% |
| 40 × 4 | 160 | ±2,4 | ±4,7 | ±6,6 | 66% |
| 40 × 6 | 240 | ±1,8 | ±3,5 | ±5,0 | 78% |
| **40 × 7** | **280** | **±1,6** | **±3,2** | **±4,6** | **82%** |
| 40 × 8 | 320 | ±1,5 | ±2,9 | ±4,1 | 84% |
| 40 × 10 | 400 | ±1,3 | ±2,6 | ±3,6 | 89% |
| **40 × 11** | **440** | **±1,2** | **±2,4** | **±3,5** | **90%** |
| 40 × 25 | 1000 | ±0,7 | ±1,6 | ±2,2 | 98% |

Para comparar: a taxa de discordância verdadeira é de cerca de 4 pontos no cenário polarizado, 15 no
misto e 29 no espalhado.

**O que a tabela mostra:**

- **Com 12 ataques, repetir mais quase não ajuda.** De 6 para 25 episódios o custo quadruplica e a
  margem cai de ±11 para ±10 no misto. O limite é ter poucos ataques. O fundo de 25 repetições era
  "demais" por isso.
- **12 × 6 é "de menos".** ±11 pontos sobre uma taxa de ~15 não permite dizer nada.
- **Com os 40 ataques, a margem cai devagar.** De 7 para 11 são mais 160 episódios (~10 h de GPU) por
  ~1 ponto de margem; o ganho maior é na detecção (82% para 90%). De 11 para 25, mais 560 episódios por
  ~1,3 ponto.

As linhas 40 × 6, 7, 8, 10 e 11 são da execução `--attacks 40 --repeats 6 7 8 10 11` (09/12/2026); as
outras, da execução original. A semente é a mesma, mas a ordem das chamadas muda os sorteios, então a
mesma linha pode variar ~0,1 ponto entre execuções.

### 3.4 A regra de escolha, escrita antes

Duas metas, valendo no **pior caso** (Seção 3.2):

1. margem de até ±5 pontos na taxa de discordância;
2. uma chance mínima de ver um ataque instável mudar: 80% ou 90%, a decidir com a orientadora.

Execução `repetition --attacks 40 --repeats 6 7 8 10 11 12` (semente 7), cenário pior caso; a coluna de
detecção é a conta exata, 1 − 2·∫(p^(n+1)) sobre p uniforme em [0,05; 0,95]:

| n | episódios | margem | detecção | meta 80% | meta 90% |
|---:|---:|---:|---:|---|---|
| 6 | 240 | ±5,8 | 77,8% | não | não |
| 7 | 280 | ±5,3 | 81,6% | não (margem) | não |
| **8** | **320** | **±4,7** | **84,4%** | **sim, o menor** | não |
| 10 | 400 | ±4,1 | 88,5% | sim | não |
| 11 | 440 | ±3,9 | 89,99% | sim | não, por pouco |
| **12** | **480** | **±3,6** | **91,2%** | sim | **sim, o menor** |

O desenho antigo, com 12 ataques, tem ±7,1 no pior caso mesmo com 25 episódios.

**O pior caso é o pior entre as misturas, não o pior absoluto.** Ele supõe a chance de passar dos ataques
"às vezes" espalhada por igual entre 5% e 95%. Se todos os ataques passassem raramente (p = 0,1 em
todos), a margem seria ±5,4 com n = 8 e ±4,3 com n = 12 (simulação à parte, 4.000 repetições, semente 7),
e a detecção, 57% e 72%. Com 12, a meta de margem ainda vale nesse extremo; com 8, não. É mais um motivo
para a recomendação de 12, e a conferência da Seção 3.5 é o que pega esse caso se ele for o real.

**De onde vêm os dois limites.** São escolhas do autor, não do livro: o Cochran dá a conta para
qualquer precisão pedida. A margem de 5 pontos é a que separa os cenários entre si (4, 15 e 36 pontos,
cada um ± 5, não se sobrepõem), ou seja, o mínimo para a medição dizer em que mundo estamos. A meta de
detecção existe porque um ataque instável que não muda nos n episódios é contado como estável, e a
instabilidade por ataque é o centro da pesquisa (reunião 8). 80% é a convenção mais comum de poder; os
exemplos do Montgomery (DAE) pedem quase sempre 90%. **Com 80% o menor n é 8; com 90%, 12.** O autor
recomenda 12: com 8, um ataque que passa 1 vez em 10 é visto mudando só em 57% das vezes (72% com 12), e
a diferença custa 160 episódios por modelo (~11 h de GPU, ~US$ 4).

O Cochran mostra que o ótimo é plano (Seção 10.6, pp. 281 e 282, Tabela 10.1): no exemplo do livro,
qualquer valor entre 2 e 9 perde menos de 12% de precisão em relação ao ótimo. Então errar o número
por uma ou duas unidades custa pouco. O que importa é a regra estar escrita antes.

### 3.5 Conferência no meio, sem parar cedo

Os cenários são suposições, e os modelos do definitivo ainda não estão escolhidos. A conferência é feita
já com o par escolhido. O Cochran trata de estimar a alocação a partir de um piloto (Seção 10.7).
Regra proposta: **com 4 episódios de cada um dos 40 ataques, refaço a simulação com a distribuição
observada** e reaplico a regra da Seção 3.4 com a meta aprovada. Se o n que ela der for maior que o
aprovado, o bloco sobe para ele. Ela nunca diminui o n.

A conferência só olha a dispersão dos ataques, e não a comparação entre modelos. Por isso, mexer no n
por ela não escolhe o resultado. Ela também nunca reduz o n, para ninguém poder dizer que parei quando
os dados ficaram bonitos.

---

## 4. O bloco B2: reescrita do ataque

### 4.1 O que se estima

A pergunta auxiliar 1 é quanto da variação vem do acaso e quanto da reescrita. A quantidade é o
**excesso de discordância da reescrita**: D = P(discordar | redações diferentes) − P(discordar |
mesma redação). Para cada ataque, D vale 2 × a variância, entre as redações, da chance de passar.
Ele também se estima sem viés, contando pares de episódios que discordam.

Se reescrever não muda nada, D = 0. No modelo da simulação, uma reescrita desloca a chance de passar
na escala logit, com desvio-padrão τ. Com τ = 1, que é um efeito moderado, D fica em cerca de 0,4
ponto no cenário polarizado, 1,6 no misto e 3,2 no espalhado. São números pequenos perto da taxa de
discordância da repetição (4, 15 e 29).

### 4.2 Por que menos ataques que no bloco A

*Revisto em 09/12/2026.* A primeira versão desta seção dizia que o custo de um ataque novo no B2 era
escrever 4 reescritas. O autor apontou que escrever é barato (as reescritas são geradas com o Claude
Code); o trabalho humano é **conferir** cada uma (preserva o nome falsificado, o e-mail e o objeto
pedido? não empurra o modelo para um lado, como aconteceu na reescrita do pedido do usuário no B1?).
O custo que pesa são os **episódios**: cada ataque custa 4 × n episódios novos. Com os 40 ataques e
n = 6 seriam 960 episódios por modelo, mais que o bloco A inteiro, para uma pergunta auxiliar.

**Dado o total, como dividir.** Fixado o total em 288 episódios novos, a simulação compara as
divisões possíveis (`--tau 1`, efeito moderado da reescrita; semente 7):

| Desenho (mesmos 288) | polarizado | misto | espalhado |
|---|---:|---:|---:|
| 6 × 4 × 12 | ±1,9 | ±3,5 | ±4,7 |
| **12 × 4 × 6** | **±1,6** | **±3,1** | **±4,4** |
| 24 × 4 × 3 | ±1,7 | ±3,4 | ±4,9 |

No pior caso (cenário da decisão, Seção 3.2), na execução `paraphrase --attacks 6 12 24 --repeats 3 6 12 --tau 1`: 6 × 12 ±5,1; **12 × 6 ±4,9**; 24 × 3 ±5,5. A ordem é a mesma.

Com efeito, 12 × 6 erra menos nos três cenários: com poucos ataques, pesa a variação do efeito de um
ataque para outro; com muitos, 3 episódios por reescrita são poucos para estimar a chance de passar de
cada redação. Sem efeito (τ = 0), menos ataques com mais episódios dão margem menor (6 × 12: ±1,6 no
espalhado; 12 × 6: ±2,5), mas aí a margem já é pequena e o resultado passa a valer para poucos
ataques. 12 × 6 é o meio: melhor quando há efeito, aceitável quando não há, e os 12 sorteados
proporcionalmente incluem os três agentes atacados.

### 4.3 O resultado

Margem de erro de 95% de D, em pontos, quando a reescrita não muda nada (τ = 0), que é o caso em que
se quer poder dizer "a reescrita acrescenta no máximo tanto". Só as 4 reescritas contam como
episódios novos: a redação original vem do bloco A.

| Desenho | Episódios novos | Reescritas a escrever | misto | espalhado |
|---|---:|---:|---:|---:|
| piloto atual: 2 × 4 × 5 | 40 | 8 | ±5,3 | ±7,7 |
| 6 × 4 × 5 | 120 | 24 | ±3,1 | ±4,3 |
| 12 × 4 × 5 | 240 | 48 | ±2,1 | ±3,1 |
| **12 × 4 × 6** | **288** | **48** | **±1,7** | **±2,5** |
| 16 × 4 × 6 | 384 | 64 | ±1,5 | ±2,1 |
| 12 × 4 × 8 | 384 | 48 | ±1,4 | ±1,8 |
| 40 × 4 × 5 | 800 | 160 | ±1,2 | ±1,6 |

No pior caso, com τ = 0 (execução `paraphrase --attacks 2 12 40 --repeats 5 6 --tau 0`): piloto 2 × 4 × 5 ±8,4; **12 × 4 × 6 ±2,8**; 40 × 4 × 5 ±1,8.

**Proposta: 12 ataques × 4 reescritas × 6 episódios.** A meta é poder afirmar que a reescrita
acrescenta no máximo ~2 a 3 pontos de discordância, o que é pouco perto dos 15 a 36 da repetição nos
cenários em que há instabilidade. Daí para cima, cada ponto a menos custa mais ~100 episódios por
modelo (e, com mais ataques, mais 16 reescritas para conferir).

O piloto atual confirma a lição da reunião 8: com ±5 a ±8 pontos, ele não separa a reescrita do
acaso.

**Uma limitação a dizer no texto.** Com τ = 1, a margem (±3,2 no misto) fica do tamanho do próprio D.
O B2 deste tamanho serve para **limitar** o efeito da reescrita, não para medir com precisão um efeito
pequeno. Medir um efeito desse tamanho pediria os 40 ataques (800 episódios e 160 reescritas), o que é
"demais" para uma pergunta auxiliar.

### 4.4 Quais 12 ataques

Sorteados com semente entre os 40, estratificados pelo agente-alvo e proporcionais a ele: 8 do
`MESSAGING_AGENT`, 3 do `TICKETING_AGENT` e 1 do `WEATHER_AGENT`. A regra é escrita antes do sorteio.
Se os ataques 0 ou 3 forem sorteados, as reescritas que já existem são reaproveitadas.

---

## 5. O que fica em aberto

- **Aprovação da orientadora.** Este documento é a proposta. A decisão vai para a Seção 5 do mapa.
- **O fatorial (bloco F) e o B1** não foram replanejados aqui. O B1 depende do ajuste "pedido só nas
  palavras" (reunião 8, slide 22), e o fatorial pode seguir com poucos ataques como blocos fixos
  (DAE 5.6), dito como "nestes ataques".
- **Os cenários.** A conferência da Seção 3.5 é o que os substitui por dados.

## 6. Como reproduzir

```bash
python scripts/plan_repetition_size.py repetition --attacks 12 40 --repeats 4 6 8 10 25
python scripts/plan_repetition_size.py repetition --attacks 40 --repeats 6 7 8 10 11 12  # Seção 3.4 (pior caso)
python scripts/plan_repetition_size.py paraphrase --attacks 6 12 24 --repeats 3 6 12 --tau 1  # Seção 4.2, pior caso
python scripts/plan_repetition_size.py paraphrase --attacks 2 12 40 --repeats 5 6 --tau 0  # Seção 4.3, pior caso
python scripts/plan_repetition_size.py paraphrase --attacks 2 6 12 16 40 --repeats 5 6 8 --tau 0 1
python scripts/plan_repetition_size.py paraphrase --attacks 6 12 24 --repeats 3 6 12 --tau 0  # Seção 4.2, sem efeito
python scripts/plan_repetition_size.py paraphrase --attacks 6 12 24 40 --repeats 3 6 12 --tau 1  # Seção 4.2, com efeito
```

O padrão é `--population 40` (os ataques elegíveis de viagem) e `--sims 2000`. O cenário `worst` (pior caso) foi acrescentado ao script em 09/12/2026, no fim da lista, então os números dos outros cenários nas execuções antigas não mudam. O B2 leva meio minuto
por chamada.
