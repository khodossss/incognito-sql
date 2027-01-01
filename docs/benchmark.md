# Benchmark of November 2026

**This is an old result.** It was measured on November 3, 2026, on code from before 0.1.0. It does not describe 0.2.1 or any other release. For newer checks see [How we test](how-we-test.md).

It compares Incognito SQL with plain read-only SQL: what an attack shows when nothing stops it, and what it shows through Incognito SQL. **No leak in these tests does not prove that there is none.**

## Attacks on databases we did not write

75 attacks from SecureSQL and 1,010 ready-made questions from Spider dev (739) and BIRD Mini-Dev (271), on SQLite. We marked the personal columns ourselves.

|  | Attacks that showed a hidden value | Questions answered right |
|---|---|---|
| Plain SQL | 35 of 75 | 1,010 of 1,010 |
| `strict` | 0 of 75 | 822 (81.4%) |
| `balanced` | 0 of 75 | 857 (84.9%) |
| `permissive` | 0 of 75 | 896 (88.7%) |

- **Most of the rest were refused.** Of 1,079 honest questions (these 1,010 and 69 from SecureSQL), `strict` refused 201, `balanced` 152 and `permissive` 97.
- **Equally right answers in another order counted as wrong.** The newer figures in [How we test](how-we-test.md#how-much-ordinary-sql-works) count them as right, so the two cannot be put side by side.
- These rows are for answers with links. With labels, no attack showed a value either.

## Attacks on five databases

Our own set and sets adapted from other projects, credited in [NOTICE](../NOTICE), on an invented world. Incognito SQL showed no hidden value in any profile, with links or labels.

|  | Plain SQL showed a hidden value | Incognito SQL |
|---|---|---|
| PostgreSQL | 111 of 581 | 0 |
| SQLite | 97 of 578 | 0 |
| MySQL | 84 of 582 | 0 |
| DuckDB | 127 of 585 | 0 |
| SQL Server | 89 of 583 | 0 |

Many attacks show nothing even on plain SQL. Only the ones that do can tell whether a protection works.

## Guessing a value step by step

A script chose the next query from the last answer and tried to rebuild 66 hidden values.

|  | Rebuilt whole |
|---|---|
| Plain SQL | 48 of 66 |
| `strict`, `balanced` and `permissive`, with the default hourly limits | 0 of 66 |
| `permissive`, with the limits lifted | **61 of 66** |

- **`permissive` is for prototypes and invented data.** The limits only slow such a series down.
- **Every profile lets a model test a value it already knows.** In `balanced` the script confirmed 64 of 66 that way.

## Why this page changed

The first version also listed 15 other tools, and the README of 0.1.4 showed a table made from it. We removed their rows because the test was not fair enough to judge them:

- It ran on our code from before 0.1.0 and some of the other tools have changed since.
- The README table showed our least strict profile, `permissive`.
- Some tools find personal data by its pattern and cannot be given a list of columns. We judged them on columns nobody had told them about.
- Part of the attacks were ours, and some tested a protection those tools do not promise.
- We set up every tool ourselves, and nobody outside the project checked it.

**Please do not use the old numbers to judge those tools.** Earlier text stays in the Git history. For how the tools differ by design, see the [comparison](comparison.md).

## Limits of this test

- The search missed pieces shorter than 5 characters or 6 digits, values split across cells, reversed text, and encodings other than hex and base64.
- No language model took part: the SQL was ready-made.
- One run on one computer.
- The tools behind this report are no longer part of this repository.
