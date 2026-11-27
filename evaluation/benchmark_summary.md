# Retrieval evaluation — measured local run

Questions: 30 manually labelled test queries.

Hit rate: 1.000

Mean precision@6: 0.401

Mean recall@6: 1.000

Mean reciprocal rank: 0.928

Median retrieval latency (host wall-clock): 6.96 ms

Dataset and labels are in `questions.csv`; per-query actual rankings, channels, scores and timings are in `results.csv`. Labels were written against the sample corpus before scoring. Metrics treat the first occurrence of each document as one ranked result; SQL-only queries count as a hit when the selected fixed query returned rows. This is a small authored smoke evaluation, not an industrial ASR/LLM correctness benchmark. These results are measured on this Windows host and are not hardware performance claims.
