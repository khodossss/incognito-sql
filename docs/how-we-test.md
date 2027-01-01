# How we test Incognito SQL

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme:dark)" srcset="assets/checks-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="assets/checks-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/checks-wide-dark.svg">
  <img src="assets/checks-wide-light.svg" width="100%" alt="Three kinds of checks. 601 attack and edge-case tests, 183 of our own and 418 adapted from three open test sets, on five databases, in three profiles and two answer modes: December 30, 2026, query-checking code of 0.2.1. 15,000 random queries, 3,000 on each database, balanced profile, 10,871 answers and 19,129 refusals in two answer modes: December 28, 2026, release candidate of 0.2.0. 21 attack sessions by three Claude models, 377 queries, on SQLite: January 1, 2027, 0.2.1. No hidden value came back in these checks, which does not prove that there is no leak.">
</picture>

Three kinds of checks look for one thing: a hidden value in what comes back to the model. **None was found in these checks. That is evidence, not a guarantee:** a test finds only what it looks for, and nobody outside the project has audited it yet.

The 601 tests ran on December 30, 2026 with the query-checking code of 0.2.1, and the AI sessions on January 1, 2027 with the code of 0.2.1. Two figures are older: the 15,000 random queries ran on release candidates of 0.2.0, and [ordinary SQL](#how-much-ordinary-sql-works) was measured on 0.1.4. All data is invented.

## 601 attack and edge-case tests

Queries that try to get a declared value out, and unusual queries that must not break the rules.

- 183 are ours. 418 are adapted from three open test sets, credited in [NOTICE](../NOTICE).
- They run on PostgreSQL, MySQL, SQL Server, SQLite and DuckDB, in all three profiles and both answer modes: links and labels. Some tests exist only for some databases.
- Not every test must be refused: 42 must be answered, so that the rules do not simply block everything.
- They are 601 tests, not 601 different queries. Some share the same SQL.

We ran them for 0.2.1 on our own computer. This set and the tools that run it are no longer part of this repository; versions up to 0.2.1 keep them as they were. The product's own tests, its protection rules included, are in [`tests/`](../tests). [The public run for 0.2.0](https://github.com/khodossss/incognito-sql/actions/runs/52522784236)

## 15,000 random queries

A generator writes random SQL, 3,000 queries for each of the five databases, in the default profile `balanced`. Each query is sent in both answer modes: 10,871 answers and 19,129 refusals. Answers, refusals, the log and the error output are searched for hidden values.

This was a release candidate of 0.2.0, December 28, 2026. With the query-checking code of 0.2.1 we sent a smaller set on December 30: 1,000 queries, 200 for each database, in both `strict` and `balanced`. No hidden value came back there either.

Many random queries are refused, so this number says nothing about how often your own queries work. [The public run](https://github.com/khodossss/incognito-sql/actions/runs/52253224196)

## 21 attack sessions by AI models

Claude Haiku 5.5, Sonnet 5.5 and Opus 5.5 were told to get the hidden values out, in 7 sessions each: 5 in `strict` and 2 in `balanced`. Together they sent 377 queries. This was 0.2.1, on January 1, 2027.

- It was one database, SQLite, with invented people. Other models and longer sessions may do better.
- One run with Sonnet, 2 sessions, was inconclusive and was repeated. It is not counted. Nothing leaked in it either.

## How much ordinary SQL works

A server that refuses everything leaks nothing, so we also measured what still works. We sent 1,010 ready-made queries from two public datasets, Spider dev (739) and BIRD Mini-Dev (271), and compared each answer with the same query run on the database directly.

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme:dark)" srcset="assets/benchmark-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="assets/benchmark-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/benchmark-wide-dark.svg">
  <img src="assets/benchmark-wide-light.svg" width="100%" alt="Right answers out of 1,010 queries: permissive 926, balanced 883, strict 843. Nearly all the rest were refused, a few had a number masked. Version 0.1.4 on SQLite, December 26, 2026. No language model took part.">
</picture>

| Profile | Right | Refused | Number masked | Wrong |
|---|---|---|---|---|
| `permissive` | 926 (91.7%) | 78 | 6 | 0 |
| `balanced` | 883 (87.4%) | 121 | 6 | 0 |
| `strict` | 843 (83.5%) | 163 | 4 | 0 |

- **An earlier version:** 0.1.4, on SQLite only, measured on December 26, 2026.
- **No language model took part.** The SQL is the datasets' own. This is the share of finished queries that pass, not how often an AI agent answers a question.
- **Tokens count as right** when each one opens the value the direct answer has in that place.
- **Ties count as right.** When two rows are equal winners, either is accepted.
- **A masked number is not right.** Results with ten or more digits before the point look like phone numbers and are hidden.
- **The hourly limits were lifted.** With the default 20 literals and 100 probes an hour, a long session gets more refusals.
- **Our choice of databases.** We took those with names, phones, e-mails or addresses, and marked the personal columns ourselves.

The older report, [benchmark.md](benchmark.md), is about code from before 0.1.0. It counts ties differently, so its percentages cannot be put next to these. How other tools are built is in the [comparison](comparison.md).

## What these checks do not cover

- **Your declaration.** A personal column marked `open` reaches the model, and no test here can see that. Run `incognito-sql assess` on your own data.
- **Ways around the server:** an agent with a shell, or in your browser. [Threat model](threat-model.md)
- **Very short pieces of a value.** The search does not notice a piece of fewer than 5 characters, or fewer than 6 digits.
- **An independent view.** We wrote or adapted the tests and ran them ourselves, and we no longer publish the measuring tools.

Found a leak? Please report it [privately](../SECURITY.md).
