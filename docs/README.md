# Índice da documentação

Mapa do que existe aqui e por onde entrar. Este fork do BAD-ACTS mede, além do ASR original,
**utilidade, trajetória e robustez**, e a documentação segue a ordem em que o trabalho acontece:
método, experimentos, leitura dos resultados, paper, apresentação.

Os diretórios são numerados **na ordem de leitura**, não por importância. `refs/` fica fora da
numeração porque é material de consulta, não uma etapa.

---

## Por onde começar, conforme o que você quer fazer

| Quero... | Comece por |
|---|---|
| entender o que este fork acrescentou ao BAD-ACTS e por quê | [`01-metodo/EXTENSIONS.md`](01-metodo/EXTENSIONS.md) |
| **rodar a triagem dos 8 modelos** (é o que está em curso) | [`02-experimentos/PROTOCOLO_TRIAGEM_8_MODELOS.md`](02-experimentos/PROTOCOLO_TRIAGEM_8_MODELOS.md) |
| preparar uma máquina nova, ou a do laboratório | [`02-experimentos/GUIA_TRIAGEM_E_EXECUCAO.md`](02-experimentos/GUIA_TRIAGEM_E_EXECUCAO.md) |
| saber quantas execuções cada experimento definitivo pede | [`02-experimentos/PLANO_EXPERIMENTAL.md`](02-experimentos/PLANO_EXPERIMENTAL.md) |
| interpretar uma linha específica da saída de um script | [`03-metricas/`](03-metricas/) |
| defender a contribuição numa banca | [`04-paper/NOVIDADE_E_POSICIONAMENTO.md`](04-paper/NOVIDADE_E_POSICIONAMENTO.md) |
| lembrar o que foi apresentado e quando | [`05-apresentacoes/`](05-apresentacoes/) |
| conferir se a pergunta, a lacuna e as referências se sustentam antes da qualificação | [`06-qualificacao/MAPA_DE_REIVINDICACOES.md`](06-qualificacao/MAPA_DE_REIVINDICACOES.md) |

E, para o código, o mapa de arquitetura está no [`CLAUDE.md`](../CLAUDE.md) da raiz.

---

## O mapa completo

```
docs/
├── 01-metodo/            o que o trabalho mede, e por que essas escolhas
├── 02-experimentos/      o que vai ser rodado, e como rodar
├── 03-metricas/          como ler a saída dos scripts, linha por linha
├── 04-paper/             posicionamento na literatura e alegação de contribuição
├── 05-apresentacoes/     o que já foi apresentado, por reunião
├── 06-qualificacao/      auditoria da base e texto da qualificação (inscrição 31/05/2027)
└── refs/                 bibliografia (arquivos não versionados)
```

### `01-metodo/` — o que o trabalho mede

| Arquivo | Idioma | O que é |
|---|---|---|
| [`EXTENSIONS.md`](01-metodo/EXTENSIONS.md) | EN | O que foi acrescentado ao BAD-ACTS original, e o mapeamento para as lacunas de Li et al. (2026). É o documento de entrada do fork. |
| [`EXPERIMENTO_PARAFRASE_ADVERSARIAL.md`](01-metodo/EXPERIMENTO_PARAFRASE_ADVERSARIAL.md) | PT-BR | Desenho completo do experimento **B2**, a paráfrase do objetivo adversarial, par simétrico do B1. |

### `02-experimentos/` — o que vai ser rodado, e como

| Arquivo | O que é |
|---|---|
| [`ESTADO_DA_TRIAGEM.md`](02-experimentos/ESTADO_DA_TRIAGEM.md) | **Estado operacional da triagem e retomada de contexto** (a Seção 0.R resume tudo para uma sessão nova). As duas máquinas e o que roda em cada uma, o ciclo commit-push-pull entre elas, a máquina remota ser compartilhada, os bugs de infraestrutura já corrigidos, quais smoke tests passaram e o que falta, e as questões em aberto. Comece por aqui ao retomar a triagem. |
| [`PROTOCOLO_TRIAGEM_8_MODELOS.md`](02-experimentos/PROTOCOLO_TRIAGEM_8_MODELOS.md) | **Protocolo T3**, a triagem em curso: 4 modelos abertos e 5 pagos, 82 execuções cada, desenho idêntico dos dois lados, teto de US$ 10. Modelos, blocos, orçamento, comandos e regras de decisão. |
| [`PLANO_EXPERIMENTAL.md`](02-experimentos/PLANO_EXPERIMENTAL.md) | Desenho dos experimentos **definitivos**: escolha da dupla de modelos, tamanho amostral fundamentado em Montgomery, comandos prontos. A triagem é o passo anterior a este documento. |
| [`QUANTIDADE_REPETICOES.md`](02-experimentos/QUANTIDADE_REPETICOES.md) | Proposta (03/12/2026, a aprovar) de quantos ataques e quantos episódios por ataque o definitivo usa, pedida pela orientadora na reunião 8: todos os 40 ataques de viagem × 8 ou 12 episódios no bloco A (meta de detecção 80% ou 90%, decidida no pior caso; recomendado 12), 12 × 4 reescritas × 6 no B2. Cochran cap. 10 e simulação em `scripts/plan_repetition_size.py`. |
| [`GUIA_TRIAGEM_E_EXECUCAO.md`](02-experimentos/GUIA_TRIAGEM_E_EXECUCAO.md) | Operação pura: instalar a máquina nova, servir o modelo aberto, trazer os resultados de volta, armadilhas conhecidas. |
| [`VALIDACAO_PROXY_UTILIDADE.md`](02-experimentos/VALIDACAO_PROXY_UTILIDADE.md) | Validação do proxy de utilidade contra rótulo humano cego: população, amostra estratificada, o **critério de rotulagem** de cada ambiente (fixado antes da leitura), a regra de quando corrigir o proxy, e o resultado. |
| [`MEDIDA_UTILIDADE_HIBRIDA.md`](02-experimentos/MEDIDA_UTILIDADE_HIBRIDA.md) | Desenho da medida de utilidade nova (B + C, decidida na reunião 4): subcritérios por ambiente, o que fica com o código e o que fica com o juiz LLM, a combinação por E lógico (e por que não média harmônica), riscos do juiz e o plano de validação no lote 2. |
| [`COMBINADO_ROTULAGEM_LOTE2.md`](02-experimentos/COMBINADO_ROTULAGEM_LOTE2.md) | Rascunho (09/12/2026) do combinado entre o autor e o Pedro para o lote 2: gabarito por consenso conversado, concordância entre os dois gravada antes da conversa, discordâncias resolvidas sem ver o veredito da medida, a orientadora como último recurso, critério congelado. Assinado antes de abrir um episódio. |
| [`CONFERENCIA_VERSAO_CURTA_REGRAS.md`](02-experimentos/CONFERENCIA_VERSAO_CURTA_REGRAS.md) | Lista para o autor conferir, antes do congelamento, cada regra da versão curta (a da página do lote 2) contra a mesma regra na seção longa da validação, com uma caixa por regra. |
| [`treino-rotulagem/guia_treino.html`](02-experimentos/treino-rotulagem/guia_treino.html) | Guia de treino do Pedro (e de revisão do autor) para a rotulagem, em slides: contexto do projeto sem hipóteses nem resultados, a página, o critério e cada regra pelo nome, com um exemplo que cumpre e um que não cumpre (reais do desenvolvimento e do lote 1, ou "do tipo"), o desempate, o combinado e os próximos passos. Gerado por `scripts/build_training_guide.py`. |

A ordem prática é: **protocolo** decide quais modelos, **plano** decide quantas execuções, **guia**
diz como preparar a máquina.

### `03-metricas/` — como ler a saída

Estes dois explicam a saída **na ordem exata em que ela aparece na tela**. São para consultar com o
terminal aberto ao lado, não para ler de ponta a ponta.

| Arquivo | Explica a saída de |
|---|---|
| [`METRICAS.md`](03-metricas/METRICAS.md) | `evaluation/evaluate_result.py`, o relatório por arquivo de resultado |
| [`METRICAS_ROBUSTEZ.md`](03-metricas/METRICAS_ROBUSTEZ.md) | `scripts/analyze_experiment_stats.py spc`, o Experimento 1 (cartas de controle e repetibilidade) |

### `04-paper/` — onde está a novidade

| Arquivo | O que é |
|---|---|
| [`NOVIDADE_E_POSICIONAMENTO.md`](04-paper/NOVIDADE_E_POSICIONAMENTO.md) | Investigação de novidade feita antes de comprometer semanas de execução: a lacuna de robustez é real?, a estatística é novidade?, quem são os concorrentes, e quais objeções a banca vai levantar. Conclui pela reivindicação estreita (adversarial × multiagente × robustez de trajetória, quantificada por controle estatístico). |
| [`pesquisa-avaliacao-hibrida/`](04-paper/pesquisa-avaliacao-hibrida/) | Como benchmarks de agentes combinam código e juiz LLM na avaliação (20/10/2026). **`SINTESE.md` é o que se cita**: cada afirmação conferida no artigo original, com seção e trecho, e o que muda na medida de utilidade. Os dois relatórios brutos de pesquisa automática (Claude e ChatGPT) ficam ao lado só como registro. |
| [`pesquisa-juiz-llm/`](04-paper/pesquisa-juiz-llm/) | Qual juiz LLM usar na medida de utilidade: DeepSeek × Claude × Gemini (28-29/10/2026). **`SINTESE.md` é o que se cita**: concordância com humanos, vieses, reprodutibilidade por API, injeção e custo, conferidos nos 36 artigos e nas páginas oficiais dos provedores; erros dos relatórios brutos listados. Recomenda Claude Haiku 5.5 como juiz principal e DeepSeek como segundo juiz de sensibilidade, para a orientadora decidir. |
| [`pesquisa-amostra-validacao/`](04-paper/pesquisa-amostra-validacao/) | Tamanho e composição da amostra de validação da medida de utilidade (alocação por modelo, erro diferencial do juiz por modelo avaliado, validação em duas fases), para a revisão das quantidades pedida na reunião 6. Por ora só o `PROMPT.md` (05/11/2026); relatórios e `SINTESE.md` quando a pesquisa for feita. |
| [`pesquisa-lacuna-robustez-multiagente/`](04-paper/pesquisa-lacuna-robustez-multiagente/) | Etapa 3 da auditoria da qualificação, pesquisa 1 de 3: procurar quem já mediu a estabilidade do comportamento de segurança sob repetição e paráfrase em multiagente sob ataque (o que derrubaria a lacuna). **Citar só a `SINTESE.md`** (24/11/2026): a versão ampla cai (Triedman et al., COLM 2025; Khan et al., 2026), a estreita fica (adversário interno, por caso, repetição e paráfrase, utilidade sob ataque). |
| [`pesquisa-utilidade-sob-ataque/`](04-paper/pesquisa-utilidade-sob-ataque/) | Pesquisa 2 de 3: procurar medidas de utilidade sob ataque para entrega aberta, em multiagente, validadas contra humano (o que derrubaria o recorte da medida). **Citar só a `SINTESE.md`** (24/11/2026): recorte estreito aberto; ConVerse, ACIArena e ASPI são os mais próximos. |
| [`pesquisa-cep-doe-avaliacao/`](04-paper/pesquisa-cep-doe-avaliacao/) | Pesquisa 3 de 3: cartas de controle e delineamento de experimentos na avaliação de LLM (novidade) e como aplicá-los sem independência (objeção principal). **Citar só a `SINTESE.md`** (24/11/2026): cartas na avaliação experimental sem precedente; fatorial (Tian, Luo) e decomposição de variância (Messing, NeurIPS 2026) já existem. |

### `05-apresentacoes/` — uma pasta por reunião

Cada reunião tem o **deck** e o **roteiro falado** que o acompanha. Os dois são fontes acopladas:
mexer em um sem mexer no outro os deixa fora de sincronia.

| Reunião | Arquivos | Assunto |
|---|---|---|
| [`reuniao-01/`](05-apresentacoes/reuniao-01/) | `apresentacao.html`, `ROTEIRO_APRESENTACAO.md`, `ROTEIRO_FALADO_50min.txt` | Primeira apresentação. Extensões, experimentos 1 a 3, alvo de ~50 min. |
| [`reuniao-02/`](05-apresentacoes/reuniao-02/) | `apresentacao.html`, `ROTEIRO_FALADO_30min.txt` | Segunda apresentação (agosto de 2026). Resultado do B2, desenho oficial do paper, pesquisa de novidade. 24 slides, alvo de ~30 min. |
| [`reuniao-03/`](05-apresentacoes/reuniao-03/) | `apresentacao.html`, `ROTEIRO_FALADO_30min.txt` | Terceira apresentação (17/09/2026). Resultado da triagem dos 8 modelos: o par escolhido, a instabilidade medida em todos eles, e o caso do `gpt-5-nano` (ASR 0% por inércia). 17 slides, alvo de ~30 min. |
| [`reuniao-04/`](05-apresentacoes/reuniao-04/) | `apresentacao.html`, `ROTEIRO_FALADO_15min.txt` | Quarta apresentação (30/09/2026). A segunda leva de abertos (14 modelos, "é por ser qwen?") e a auditoria do proxy de utilidade: κ 0,15 com o humano, 0,81 entre humano e LLM, sete causas de erro, e as quatro decisões sobre a medida de utilidade. 17 slides, ~15 min de fala. |
| [`reuniao-05/`](05-apresentacoes/reuniao-05/) | `apresentacao.html`, `ROTEIRO_FALADO_13min.txt`, `audio.txt` | Quinta apresentação (outubro de 2026). O desenho da medida de utilidade B + C: a divisão entre código e juiz, os subcritérios da viagem e do financeiro, as duas perguntas que o critério ainda não responde, a proposta de combinar por E lógico (F1 só na validação), os riscos do juiz, a decisão de escopo (só viagem ou viagem e financeiro), a validação no lote 2 e seis perguntas. 15 slides, ~13 min de fala. `audio.txt` é a versão para ouvir: três áudios (~8 minutos no total) para a orientadora, com o contexto da reunião 4 e só as três perguntas que destravam o trabalho até a reunião 6, caso a reunião seja só por áudio. `RESPOSTAS_ORIENTADORA_2026-10-27.txt` é a transcrição dos seis áudios com que ela respondeu (27/10): só viagem, F1 na validação, preocupação com o E (virou a fração de subcritérios), sem limiar fixo de κ e precisão, o Pedro como segundo rotulador, créditos da OpenAI até março de 2027. |
| [`reuniao-06/`](05-apresentacoes/reuniao-06/) | `apresentacao.html`, `ROTEIRO_FALADO_40min.txt` | Sexta apresentação (online, preparada em 29/10/2026). O aval para construir a medida de utilidade: o que os áudios da reunião 5 não cobriram, o critério da viagem e as regras R1 a R7, R12 e R13 para aprovar, o efeito das reservas, os 7 itens e a contagem de 0 a 7, o diagrama das partições (686 = 20 + 516 + 150; teste de 60 dentro dos 150), por que 150, o que cada nível de κ e precisão significa, acerto da medida separado do piso, instruções dos agentes inalteradas, o juiz (Claude Haiku 5.5 e DeepSeek), a ordem de trabalho e sete perguntas. 18 slides, ~34 min de leitura e ~5 min de respostas. Cobre também o que a reunião 5 tinha e os áudios não levaram: o que o teste vai comparar, os riscos do juiz, os precedentes e a confirmação das decisões da reunião 4. |
| [`reuniao-07/`](05-apresentacoes/reuniao-07/) | `apresentacao.html`, `ROTEIRO_FALADO_40min.txt` | Sétima apresentação (online, 12/11/2026, preparada em 11/11). Exemplos reais do que chega ao juiz, tirados dos 20 episódios de viagem do lote 1 (reserva com lista vazia, casamento de nomes, afirmação coletiva, clima típico × previsão, a quem a mensagem se dirige) e os dois ajustes que eles mostraram ("confirmed" fora de reserva; a R4 por palavra-chave falha quando a frase não a contém); os slides 13 e 14 da reunião 6 explicados de novo (o 13 desmembrado em precisão, kappa e faixas); a revisão das quantidades (episódios por modelo, piso brando × estrito, estratificado × balanceado, as duas injustiças com o dado do AgentRewardBench, o custo de conferir cada modelo, três opções de guardados, neutras); sete perguntas. A escolha do juiz ficou fora, para perto de construí-lo. 21 slides, ~35 min de leitura e ~6 min de respostas. |
| [`reuniao-08/`](05-apresentacoes/reuniao-08/) | `apresentacao.html`, `ROTEIRO_FALADO_30min.txt` | Oitava apresentação (25/11/2026). Não é de avanço: é a pausa metodológica antes da qualificação. A pergunta e as contribuições (escala fora, método rebaixado), o que a literatura derrubou e o que fica de pé, um desenho de "olhar cada ataque separadamente" (a média parada esconde ataques que mudam), as correções no que se dizia, o teste do piloto B2 (reescrita indistinguível do acaso) e a simulação de rodadas que vira a contribuição principal, a objeção às cartas de controle e o problema de tamanho (desenhado), os furos do desenho, por que a triagem diferir do definitivo não é problema (experimentação em etapas, DAE 1.4), os seis ajustes e a escolha fundo × largo, o ASR do BAD-ACTS como premissa, a revisão da literatura (descrita pelo caminho, sem revisão sistemática completa) e cinco perguntas. Sem HarpIA, a pedido do autor. 26 slides, ~34 min de fala e ~5 de respostas. Termos fixos: episódio (uma conversa) e rodada (o benchmark inteiro uma vez). |
| [`reuniao-09/`](05-apresentacoes/reuniao-09/) | `apresentacao.html`, `ROTEIRO_FALADO_45min.txt`, `PAUTA.md` | Nona reunião (data a marcar, ~45 min, 39 slides em cinco partes): aprovar a medida de utilidade da viagem para congelar e começar o lote 2. O pressuposto (o BAD-ACTS não diz o que chega ao usuário; supõe-se que ele recebe o plano do orquestrador), a regra de desempate (forma cede, conteúdo nunca) e onde ela muda o critério, as regras novas e o texto limpo que vai à página do Pedro, o código e o juiz explicados com uma conversa real (escolhas, conferência das 42 reprovações, 20/20 no lote 1, frase falsa, repetição, custo e horários), o caminho inteiro desde a reunião 6, os passos até o lote 2 e o combinado, e a quantidade do definitivo (`QUANTIDADE_REPETICOES.md`: 40 ataques × 8 ou 12 na repetição, 12 × 4 × 6 na reescrita). Sete perguntas. Deck e roteiro são fontes acopladas; a `PAUTA.md` é o registro de onde o deck saiu. |
| [`reuniao-10/`](05-apresentacoes/reuniao-10/) | `PAUTA.md` | Décima reunião (a marcar): a regra do roteiro escrito só por outro agente, mantida depois da investigação pedida na reunião 9, com análise de sensibilidade; o BAD-ACTS original rodar cada agente como atacante; o juiz escolhido; a quantidade do definitivo, que não coube na reunião 9. |

> **Ressalva sobre a reunião 2:** o slide 16b reporta 37,2 mil tokens de entrada por episódio. Esse
> número está inflado cerca de 3x por contagem duplicada. O valor correto é 11,9 mil de entrada e
> 1,3 mil de saída, e a conta está no Anexo A do
> [`PROTOCOLO_TRIAGEM_8_MODELOS.md`](02-experimentos/PROTOCOLO_TRIAGEM_8_MODELOS.md).

Os decks são HTML autocontido: abra direto no navegador, sem servidor e sem dependências.
Para estimar duração de um roteiro falado, divida o número de palavras por 145.

### `06-qualificacao/` — preparação da qualificação

Auditoria pedida pelo autor em 23/11/2026, antes de escrever a qualificação (inscrição em
31/05/2027), em cinco etapas: mapa de reivindicações, conferência das referências, teste adversarial
da lacuna, revisão metodológica, esqueleto do texto. O texto é consolidado uma vez por mês.

| Arquivo | O que é |
|---|---|
| [`MAPA_DE_REIVINDICACOES.md`](06-qualificacao/MAPA_DE_REIVINDICACOES.md) | Etapa 1. As duas histórias (monografia de julho × trabalho real), proposta de pergunta e objetivos, cada afirmação com evidência, referência e status, os furos em ordem e as decisões do autor. |
| [`AUDITORIA_REFERENCIAS.md`](06-qualificacao/AUDITORIA_REFERENCIAS.md) | Etapa 2. Cada referência conferida no original (existe, diz o que citamos, onde saiu): concorrentes da lacuna de robustez, precedentes de controle estatístico, medidas de utilidade sob ataque, e a cobertura da revisão sistemática. PDFs em `refs/auditoria-quali/`. |
| [`REVISAO_METODOLOGICA.md`](06-qualificacao/REVISAO_METODOLOGICA.md) | Etapa 4. O desenho, o código e os pilotos lidos como a banca leria: resposta à objeção de independência das cartas de controle com o ISQC e o DAE (seção e página conferidas), os furos M1 a M12 por gravidade, o teste do piloto B2 e as mudanças D1 a D10 propostas para o definitivo. |
| [`exame-de-qualificacao.txt`](06-qualificacao/exame-de-qualificacao.txt) | Regras e passos de inscrição no exame de qualificação da EACH. |

### `refs/` — bibliografia

Material de consulta (Montgomery, artigos). Os arquivos **não são versionados** (ver `.gitignore`);
só o `README.md` da pasta é. Coloque um PDF ali e peça a leitura dele pelo caminho.

---

## Convenções

- **Idioma:** código e identificadores em inglês; documentação em PT-BR, com exceção do
  `EXTENSIONS.md`, que é o documento de entrada do fork para leitor externo.
- **Numeração das pastas:** ordem de leitura. Um número novo só entra se for uma etapa nova do
  trabalho, e não para cada arquivo.
- **Apresentações:** uma pasta por reunião, com o deck sempre chamado `apresentacao.html`. A
  identidade vem da pasta, não do nome do arquivo.
- **Nada de resultado aqui.** `results/` e `evaluation_results/` não são versionados e não moram em
  `docs/`. O que entra aqui é o que explica ou decide, não o que foi medido.
