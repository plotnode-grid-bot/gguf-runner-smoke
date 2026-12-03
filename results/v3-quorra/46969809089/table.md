# QUORRA contrarian formaliser, corpus E6

60 scenarios, 5 requirements. Disputed ids: 1.09, 2.05, 2.06, 3.07, 5.10. First sample is temperature 0.

| model | recall | new disagreements (in every sample) | extra questions per REQ, labels only (worst REQ) | extra per REQ with unsure flags | failures | stability: all samples agree / pairwise | minutes per 60 |
|---|---|---|---|---|---|---|---|
| gemma4-12b | 4/5 | 3 (3) | 0.6 (1) | 3.4 | 0 | 1.0 / 1.0 | 19.3 |
| gemma4-26b-a4b | 4/5 | 5 (5) | 1.0 (2) | 2.4 | 0 | 1.0 / 1.0 | 10.85 |
| gemma4-26b-a4b-iq3 | 4/5 | 6 (6) | 1.2 (2) | 2.2 | 0 | 1.0 / 1.0 | 12.23 |
| gemma4-e2b | 2/5 | 7 (7) | 1.4 (3) | 1.4 | 2 | 0.9828 / 0.9914 | 3.77 |
| gemma4-e4b | 2/5 | 3 (3) | 0.6 (1) | 2.0 | 3 | 1.0 / 1.0 | 6.87 |
| gpt-oss-20b | 1/5 | 4 (1) | 0.8 (2) | 0.8 | 0 | 0.8448 / 0.9224 | 8.74 |
| granite-4-2-8b | 3/5 | 10 (8) | 2.0 (5) | 2.0 | 0 | 0.9831 / 0.9915 | 9.26 |
| lfm25-24b-a2b | 1/5 | 5 (2) | 1.0 (2) | 1.0 | 16 | 0.9444 / 0.9676 | 43.17 |
| ornith-1-5-9b | 4/5 | 5 (4) | 1.0 (2) | 6.2 | 1 | 0.9107 / 0.9464 | 12.45 |
| qwen3-8b | 2/5 | 6 (6) | 1.2 (2) | 1.2 | 0 | 0.9667 / 0.9806 | 5.49 |
| qwen3-coder-30b-a3b | 4/5 | 2 (2) | 0.4 (1) | 1.0 | 0 | 1.0 / 1.0 | 8.99 |
| qwen3-coder-reap-25b-a3b | 1/5 | 4 (4) | 0.8 (2) | 0.8 | 0 | 0.9833 / 0.9917 | 5.43 |
| qwen35-4b | 3/5 | 8 (7) | 1.6 (3) | 1.8 | 0 | 0.9474 / 0.9708 | 7.02 |
| qwen35-9b | 2/5 | 5 (4) | 1.0 (2) | 3.0 | 1 | 0.9286 / 0.9554 | 12.59 |
| qwen36-35b-a3b | 2/5 | 4 (4) | 0.8 (2) | 1.0 | 0 | 0.9483 / 0.9713 | 12.34 |

New disagreements are scenarios where the model's label matches none of the human sets. They are a list for a person to adjudicate, not a verdict.

## Against people's decisions (adjudicated.json)

Real gaps the formalisers missed: 1.05 (D-105), 1.06 (D-106). Already settled: 2.11, 3.02, 3.05, 4.02.

| model | real gaps found in every sample | settled ids flagged (sample 0) | new ids not yet adjudicated (sample 0) |
|---|---|---|---|
| gemma4-26b-a4b | 1.05, 1.06 | 2 | 5.12 |
| gemma4-26b-a4b-iq3 | 1.05, 1.06 | 2 | 2.09, 5.12 |
| qwen35-4b | 1.05, 1.06 | 3 | 3.08, 4.07, 4.08 |
| granite-4-2-8b | 1.05, 1.06 | 4 | 1.03, 1.11, 1.12, 2.09 |
| gemma4-12b | 1.06 | 2 | - |
| gemma4-e2b | 1.06 | 2 | 2.09, 2.10, 3.06, 4.05 |
| lfm25-24b-a2b | 1.05 | 3 | 2.09 |
| qwen3-8b | 1.05 | 3 | 2.10, 3.10 |
| qwen36-35b-a3b | 1.05 | 3 | - |
| qwen35-9b | 1.05 | 4 | - |
| qwen3-coder-30b-a3b | - | 1 | 4.08 |
| gemma4-e4b | - | 2 | 5.12 |
| gpt-oss-20b | - | 2 | 2.09 |
| qwen3-coder-reap-25b-a3b | - | 2 | 4.07, 4.08 |
| ornith-1-5-9b | - | 4 | - |

- gemma4-12b: new 1.06, 2.11, 3.05; in every sample: 1.06, 2.11, 3.05
- gemma4-26b-a4b: new 1.05, 1.06, 3.02, 3.05, 5.12; in every sample: 1.05, 1.06, 3.02, 3.05, 5.12
- gemma4-26b-a4b-iq3: new 1.05, 1.06, 2.09, 3.02, 3.05, 5.12; in every sample: 1.05, 1.06, 2.09, 3.02, 3.05, 5.12
- gemma4-e2b: new 1.06, 2.09, 2.10, 2.11, 3.06, 4.02, 4.05; in every sample: 1.06, 2.09, 2.10, 2.11, 3.06, 4.02, 4.05
- gemma4-e4b: new 2.11, 3.05, 5.12; in every sample: 2.11, 3.05, 5.12
- gpt-oss-20b: new 1.05, 2.09, 3.02, 3.05; in every sample: 3.05
- granite-4-2-8b: new 1.03, 1.05, 1.06, 1.11, 1.12, 2.09, 2.11, 3.02, 3.05, 4.02; in every sample: 1.03, 1.05, 1.06, 1.11, 2.09, 2.11, 3.02, 3.05
- lfm25-24b-a2b: new 1.05, 2.09, 2.11, 3.02, 3.05; in every sample: 1.05, 2.11
- ornith-1-5-9b: new 1.05, 2.11, 3.02, 3.05, 4.02; in every sample: 2.11, 3.02, 3.05, 4.02
- qwen3-8b: new 1.05, 2.10, 2.11, 3.02, 3.10, 4.02; in every sample: 1.05, 2.10, 2.11, 3.02, 3.10, 4.02
- qwen3-coder-30b-a3b: new 2.11, 4.08; in every sample: 2.11, 4.08
- qwen3-coder-reap-25b-a3b: new 2.11, 3.02, 4.07, 4.08; in every sample: 2.11, 3.02, 4.07, 4.08
- qwen35-4b: new 1.05, 1.06, 3.02, 3.05, 3.08, 4.02, 4.07, 4.08; in every sample: 1.05, 1.06, 3.02, 3.05, 3.08, 4.02, 4.07
- qwen35-9b: new 1.05, 2.11, 3.02, 3.05, 4.02; in every sample: 1.05, 2.11, 3.02, 3.05
- qwen36-35b-a3b: new 1.05, 2.11, 3.02, 3.05; in every sample: 1.05, 2.11, 3.02, 3.05
