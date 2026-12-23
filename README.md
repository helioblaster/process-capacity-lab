# Process Capacity Lab — simulação de filas e gargalos

Projeto educacional original, com base preparada com auxílio de IA (Dot) para prática individual posterior. Não é trabalho profissional realizado pelo estudante, nem projeto de uma empresa. Todos os registros e valores são fictícios e não contêm dados pessoais.

## Problema

Uma equipe hipotética recebe solicitações que passam por revisão e análise. Queremos comparar mudanças simples de capacidade antes de recomendar um experimento no processo real. A pergunta é: onde se acumula espera, quanto muda o SLA e qual custo hipotético resulta de cada configuração?

## Execução (Python 3.10+ sem dependências externas)

```sh
python -m unittest discover -s tests -v
python capacity.py --input data/cases.csv --output out --sla 45
```

- `out/events.csv`: horários de entrada, início/fim por etapa, espera, lead time e SLA por caso e cenário.
- `out/scenarios.csv`: comparação de SLA, média e p95 do lead time, esperas, horizonte, custo.
- `out/report.json`: mesmas métricas e hipóteses explícitas para integrar a outros relatórios.

Importe `out/scenarios.csv` no Excel/Power BI e compare SLA (%) x custo, p95, esperas. Não use os resultados como estimativas reais de um negócio.

## Modelo e interpretação

A simulação é determinística: dois estágios em série, fila FCFS por horário de entrada no estágio, desempate por ID, paralelismo de atendentes, sem pausas, indisponibilidades ou retrabalho. Etapa 2 recebe cada caso apenas quando termina a etapa 1. O horizonte termina na conclusão do último caso. SLA significa lead time ≤ 45 minutos, p95 usa posto mais próximo. O custo fictício pressupõe R$30 por atendente/hora, incluindo tempo ocioso, no horizonte próprio de cada cenário. O custo muda parcialmente porque esse horizonte encurta; em um turno fixo a conclusão sobre custo pode ser diferente.

A execução com a fixture de 18 solicitações produz:

| Cenário | SLA atingido | p95 (min) | Custo hipotético (R$) |
|---|---:|---:|---:|
| baseline | 3/18 | 182 | 239,00 |
| +1 revisão | 3/18 | 182 | 358,50 |
| +1 análise | 7/18 | 69 | 189,00 |
| +1 em ambas | 7/18 | 67 | 248,00 |

O maior acúmulo de espera fica na análise. Na fixture, reforçar análise melhora SLA e reduz horizonte; a hipótese merece estudar, não é prova causal ou previsão de ganho real. As quatro configurações usam as mesmas chegadas e serviços; não há incerteza estatística modelada.

Teste invariantes: nenhum funcionário simultâneo além da capacidade de cada etapa, tempo de espera não negativo, conservação de casos, decomposição do lead time e validação de entradas.

## Exercícios para desenvolver antes de apresentar em entrevistas

1. Acrescente uma configuração com turno fixo de 240 minutos. Separe o custo de pessoal pressuposto do custo por solicitação.
2. Adicione uma política de prioridade explícita (urgência validada) e examine impacto no SLA dos casos comuns; não elimine a referência FCFS.
3. Gere chegadas e durações aleatórias com semente fixa e faça 30 replicações. Compare distribuição de SLA/p95 e sensibilidade do custo; registre limites.
4. Produza um painel Power BI ou Excel com SLA, gargalo por etapa, lead time e custo por configuração. Documente denominadores e fonte sintética.
5. Explique em uma página a proposta de piloto, as métricas que você coletaria e o que levaria a abandonar a mudança.

## Estrutura

- `capacity.py`: CLI, leitura CSV, alocação por heap, simulação e exportação.
- `data/cases.csv`: fixture fictícia.
- `tests/test_capacity.py`: suíte de testes unitários e invariantes.
- `examples/`: resultado reproduzível de referência; gere novos resultados em `out/`.
