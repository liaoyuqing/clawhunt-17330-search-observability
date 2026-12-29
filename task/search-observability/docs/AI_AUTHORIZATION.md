# AI Use and Redistribution Authorization

Task: searchobs-v0 搜索与推荐可观测性建设 (pid 17330, synthetic training task).
Author: Halcyon. Year: 2026.

## What is original

- All source code in `app/searchobs/`, `instrument/`, `tests/`, `scripts/` and `deploy/` was written for this task and is released under the root MIT License.
- The dataset (100000 products, 30000 queries, 500000 clicks, 4 ranker versions, 3 experiments) is generated locally by `environment/seed_searchobs.py` from deterministic formulas (seed 17330). It is entirely synthetic.
- Documents under `docs/` are original.

## What is NOT included

- No real production records, customer names, addresses, phone numbers, emails or identifiers.
- No valid credentials, payment data or personal data of any natural person.
- No third-party content other than the public Python base image named in `licenses/THIRD_PARTY.md`; the package uses the Python 3.11 standard library only.

## Granted rights

The task author grants, to the extent permitted by law and the MIT License, the right to:

1. use, copy, modify, merge, publish, distribute and sublicense the task package;
2. use the task, its instruction, code, synthetic data, tests and evidence logs for AI model training, fine-tuning and evaluation;
3. adapt or rewrite the task for evaluation harnesses.

Attribution: retain the root LICENSE notice in derivative distributions.
