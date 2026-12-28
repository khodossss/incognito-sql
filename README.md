# incognito-sql

**Give AI access to your database. Keep personal data private.**

Easy to set up. Give your AI agent access to only the data it needs.

[![PyPI](https://img.shields.io/pypi/v/incognito-sql)](https://pypi.org/project/incognito-sql/)
[![CI](https://github.com/khodossss/incognito-sql/actions/workflows/ci.yml/badge.svg)](https://github.com/khodossss/incognito-sql/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)
![DBMS](https://img.shields.io/badge/DBMS-Postgres%20%7C%20MySQL%20%7C%20SQL%20Server%20%7C%20SQLite%20%7C%20DuckDB-lightgrey)
![Status: MVP](https://img.shields.io/badge/status-MVP%2C%20not%20audited-orange)

![Claude Code answers who spent the most in an invented shop; the customers come back as links, and the human who signed in opens each card with the real name](https://raw.githubusercontent.com/khodossss/incognito-sql/main/docs/assets/demo.gif)

**You decide what is personal.** Declare the columns with names, phones, e-mails or IDs, and
the model gets a token in place of each value. It can still join, group, count and filter on
them, and you click a token to see the real value. **Columns you leave open reach the model
as they are.** Columns you do not list stay hidden.

incognito-sql is an MCP server for Claude Code, Codex, Cursor and OpenCode, for developers
building agents and internal tools on data the model should not read. It is one layer, not a
guarantee: what it covers depends on your declaration, the [profile](#choose-a-profile) and
how you [install it](#a-demo-is-not-a-protected-installation).

## One question, end to end

The built-in demo is an invented shop. You ask: *"Who spent the most?"*

**1. What is in the database** (synthetic; `full_name` and `email` are declared
`identifier`, `city` is `open_quasi`, the rest `open`)

| id | full_name | email | city | orders |
|---|---|---|---|---|
| 1 | Mira Quellbrandt | mira.quellbrandt@example.test | Tellport | 240.0 + 80.5 |
| 2 | Oskar Vennholm | oskar.vennholm@example.test | Brindle | 310.0 |
| 3 | Ilse Marrowind | ilse.marrowind@example.test | Tellport | 45.0 |
| 4 | Tobin Arcwright | tobin.arcwright@example.test | Fenmouth | 120.0 + 9.9 |

**2. The SQL the agent sends**

```sql
SELECT c.full_name, c.city, SUM(o.total) AS spent
FROM customers c JOIN orders o ON o.customer_id = c.id
GROUP BY c.full_name, c.city ORDER BY spent DESC
```

**3. What the model gets** (tokens and the port differ on every setup)

| full_name | city | spent |
|---|---|---|
| `http://127.0.0.1:8773/v/tk_v7mtgp6gf6mtnqo6` | Tellport | 320.5 |
| `http://127.0.0.1:8773/v/tk_ka6lialflnvigqbg` | Brindle | 310.0 |
| `http://127.0.0.1:8773/v/tk_e6nzmoid3xjhscgw` | Fenmouth | 129.9 |
| `http://127.0.0.1:8773/v/tk_mbwzsqao2sbzeihp` | Tellport | 45.0 |

**4. What you see** when you open the first link in the browser you signed in with

![The card of the first token: Mira Quellbrandt, with her row of the customers table](https://raw.githubusercontent.com/khodossss/incognito-sql/main/docs/assets/card.png)

The model has the right answer, 320.5 in Tellport, and no name. City and amounts are open
columns, so it sees those as they are.

Asking for the value in another shape is refused before the query runs:

```sql
SELECT upper(full_name) FROM customers           -- {"error": "pii_operation", ...}
SELECT substr(full_name, 1, 3) FROM customers    -- {"error": "pii_operation", ...}
```

**Can the agent just open the link?** Not by fetching it: without your sign-in the card
server answers `401` and shows no value. You sign in with the `open_cards` tool, which
opens your browser and does not return the sign-in link to the agent, or with
`incognito-sql login`. No tool turns a token back into a value. An agent that drives your
browser, or runs commands as your OS user, can get around this: see
[Limits](#limits--read-before-relying-on-it).

![Left: the agent runs SELECT upper(full_name) and gets pii_operation. Right: the card link fetched without a sign-in answers 401 Unauthorized](https://raw.githubusercontent.com/khodossss/incognito-sql/main/docs/assets/refusal.gif)

This was recorded on 5 November 2026, when `permissive` was the default. Under `balanced`,
the default now, `LIKE`, `length()` and sorting on a name, which the agent lists there as
allowed, are refused too.

## Why it's different

Common approaches are to mask what *looks* personal in the answer, or to scan the query for
keywords. Both can miss a value reshaped on the way out: upper-cased, sliced, hex-encoded,
concatenated, renamed by an alias.

- **Decides before the query runs.** Every output and comparison is traced to its base
  columns, and a use of an identifier that the profile does not allow is refused. Only SQL
  regenerated from the checked query runs, not the model's text.
- **Identifiers stay useful.** The same value keeps the same token while the token lives
  (24 hours by default), so the agent can still join, group, count distinct and follow up.
- **Values are for the human.** A token opens as a card in your own browser, behind a
  sign-in.
- **You choose the trade-off.** `strict`, `balanced` or `permissive`, per database or per
  column.
- **Five databases, one set of rules:** PostgreSQL, MySQL, SQL Server, SQLite, DuckDB.

## Benchmark

How much ordinary analytics still works behind the rules? We sent 1,010 ready-made SQL
queries from two public datasets, Spider dev (739) and BIRD Mini-Dev (271), through version
0.1.4 on SQLite and compared each answer with the same query run on the database directly.

| Profile | Right answer | Refused | Right, but a number was masked | Wrong |
|---|---|---|---|---|
| `permissive` | **926 of 1,010** (91.7%) | 78 | 6 | 0 |
| `balanced` | **883 of 1,010** (87.4%) | 121 | 6 | 0 |
| `strict` | **843 of 1,010** (83.5%) | 163 | 4 | 0 |

What the numbers are, and are not:

- **No language model took part.** The SQL is the datasets' own reference SQL. This is the
  share of finished queries that pass, not how often an AI agent answers a question.
- **Hidden values count as right when they match.** Names come back as tokens. Such an answer
  counts when each token opens the value the reference has in that place.
- **Ties count as right.** When a question has two equal winners, either one is accepted: the
  server prints tied rows in random order.
- **A masked number is not counted as right.** A result with ten or more digits before the
  point looks like a phone number and is hidden from the model.
- **Budgets were lifted.** At the default 20 literals and 100 probes an hour, a long session
  gets more refusals.
- **SQLite only, and our choice of databases.** We took those with names, phones, e-mails or
  addresses, and marked the personal columns ourselves. Your schema will give another number.

Measured on 26 December 2026, by us. The older report, [docs/benchmark.md](docs/benchmark.md),
is of 3 November 2026 on code from before 0.1.0; it counts a different tie as wrong, so its
percentages are lower and cannot be put next to these. It also holds our attack tests, with
their method and limits. They describe that code only: they have not been repeated on a
released version, and a test set that finds no leak does not prove there is none.

## Quick start

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) on your `PATH`: the
plugin starts the server with `uvx`. The demo needs no database and no password.

**1. Give your agent the plugin**, then restart the client:

```sh
# Claude Code
claude plugin marketplace add khodossss/incognito-sql
claude plugin install incognito-sql@incognito-sql
# Codex
codex plugin marketplace add khodossss/incognito-sql
codex plugin add incognito-sql@incognito-sql
```

OpenCode: `uvx incognito-sql skill opencode`. Any other client: ask the agent to set up
incognito-sql, and it follows `incognito-sql guide`.

**The first start is slow once.** In Claude Code the tools appear before the server
behind them can answer:

| On the very first start | Claude Code | Codex |
|---|---|---|
| The tools are listed | in about a second if Python 3.12+ is there, longer on a busy computer | when the server is up |
| The first real answer | when the server is up | when the server is up |

"Up" means that about 40 packages are downloaded and loaded: 23 to 28 seconds in four runs on
a lightly loaded Windows 11 computer, and minutes on a busy one or a slow network. Until then
a call in Claude Code waits, or answers that the server is `starting`, and the agent repeats
it. So `connected` in `/mcp` means that the tools are there, not that a query can run. Later
starts answer in a few seconds.

**It is ready** when the agent's `setup_status` answers `"ready": true` with the address of the
cards, once the demo or your database is set up.

**No Python 3.12 or newer on this computer?** Then `uv` downloads one first (about 24 MB on
Windows), and until it has, nothing answers the client. That can take longer than the 30 seconds
Claude Code waits, and the server may then show as failed. Run this line once before the first start, or
after a failed one, and restart the client. It downloads Python and the packages:

```sh
uvx --python ">=3.12" --from "incognito-sql[mcp]" incognito-sql --help
```

**2. Open an empty folder and ask your agent:**

> *Show me incognito-sql on the demo.*

It writes the invented shop into `.incognito-sql/` in that folder and connects to it.

> *Who spent the most?*

The answer is the customer from Tellport with 320.5, as a link instead of a name. Say yes
when the agent offers to sign you in (or ask it to *open the cards*): your browser opens,
signed in for 8 hours. Then open the link: the card says Mira Quellbrandt. Links work while
the client is running.

The demo shows the idea, not your protection: see
[A demo is not a protected installation](#a-demo-is-not-a-protected-installation).

**3. Then your own data:**

> *Connect my database through incognito-sql.*

It reads your schema, goes through the columns with you and writes the declaration.
The database password stays yours: the agent prints the command, and you run it in your own
terminal.

SQLite works at once. PostgreSQL, MySQL, SQL Server and DuckDB need their driver, which the
plugin does not download by itself: the agent shows you one `uv tool install` line; you run it
and restart the client. It is run again after an update of the plugin. Details:
[docs/setup.md](docs/setup.md#database-drivers).

**To stop or remove it:** the server and its cards stop when you close the client.
`claude plugin uninstall incognito-sql@incognito-sql` (Codex: `codex plugin remove
incognito-sql@incognito-sql`) removes the plugin; then delete the project's `.incognito-sql/`
folder. What else stays on the machine: [docs/setup.md](docs/setup.md#stop-and-remove).

**Without the plugin:** `pip install "incognito-sql[mcp,postgres]"`, then
[docs/setup.md](docs/setup.md).

## A demo is not a protected installation

The plugin is the quick way in. For other people's data the server has to run where the agent
cannot reach it.

| | Demo, or your own data | Sensitive company data |
|---|---|---|
| Installation | the plugin: your client starts the server as your OS user | *closed*: a service under its own OS account |
| Database login and value key | within reach of an agent that can read your files | only with the service |
| Rules (the declaration) | a file in the project, which the agent can edit | in the service's folder, closed to the agent |
| Profile | `balanced`, or `permissive` for invented data | `balanced` or `strict`, written in the config |
| Before you start | nothing | a read-only login, every column reviewed, `incognito-sql check` says `profile: closed`, `assess` run on your data |

How to set up the second column: [docs/deployment.md](docs/deployment.md). It is tested on
Linux; the Windows steps have not been tested end to end. `check` looks for the known ways
around the server and [is no proof of security](docs/deployment.md#what-closed-does-not-mean):
the [checklist](docs/closed-checklist.md) covers the rest.

**What the model reads and what the agent can do are two different things.** incognito-sql
controls the first: the results of the SQL that goes through it. It does not control the tools
your client gives the agent.

| The agent can also | What that opens | What closes it |
|---|---|---|
| run commands or read files as your OS user | the database password or file, the sign-in to the cards | the closed installation |
| edit files in the project | the declaration: it can open a column or loosen the profile, with no restart | the closed installation |
| drive the browser you are signed in with | the cards, with the real values | another browser or OS account for the agent |

## Where your data goes

Everything incognito-sql does happens on the machine that runs it. It has no cloud service
and sends no telemetry.

| | What it gets |
|---|---|
| **The model** (your client's provider) | your questions, table and column names, how many columns and rows a table has, also one you did not declare, the values of `open` and `open_quasi` columns, tokens, counts and sums. A name you type in the chat reaches it too |
| **You**, signed in to the cards | the real values of `identifier` and `closed` columns |
| **Nobody**, through this server | `closed_hidden` columns and any you did not list |
| **PyPI and GitHub** | download requests, when the package and the plugin are installed or updated |

The server connects to your database and serves the cards on `127.0.0.1` only. The real
values behind the tokens are kept encrypted next to the declaration.

## How it works

1. **Declare** each column once in YAML: `identifier` (token), `open`, `open_quasi`,
   `closed`, `closed_hidden`. An unlisted column is hidden. `incognito-sql init` drafts
   the file from your schema.
2. **Check.** The query is parsed and every column traced; anything not allowed is
   refused with a reason and a hint the agent can act on.
3. **Regenerate.** Only fresh SQL built from the checked query runs, read-only, with
   bound parameters.
4. **Shape.** Identifiers become tokens; any other cell that looks personal (e-mail,
   phone, card, IBAN) is masked too. That mask goes by the look of the value: a name inside a
   note passes.

Also included: `assess` measures what your profile actually holds on your own data,
`report` gives your DPO a per-column summary, and the audit log
shows edits made by anyone without its key.

## Choose a profile

| Profile | What the model may learn about a hidden value | What it refuses | Good for |
|---|---|---|---|
| `strict` | whether a value it names exists, and which rows share a value | all that `balanced` refuses, `SUM` / `AVG` over floating-point columns, `IS NULL` on an identifier | health, finance, regulated data |
| `balanced` (default) | the same, and in rare cases where a value sorts, through the order rows are read in | sorting by a name or searching for a part of it; `SUM(qty * price)`, window functions, grouping by a key that can be NULL | CRM, orders, internal analytics |
| `permissive` | also its order, length, prefix and substring; enough such answers spell out the value | the least | prototypes, invented data |

The refusals for `SUM(qty * price)` and window functions hold for open columns too. If your
reports depend on them, try your own queries before you settle on `balanced`.

**`permissive` is a choice, not a default.** No single answer shows an identifier whole, but a
patient agent can rebuild one: on the demo, with the budgets lifted, 221 `LIKE` queries
spelled out `mira quellbrandt`. The default budgets stopped the same series after one letter;
they slow it down and set no total cap. `balanced` and `strict` refused its first query.

Up to 0.1.4 the default was `permissive`. Write `protection:` in your config, so that an
upgrade cannot change it: [docs/upgrading.md](docs/upgrading.md). Details:
[docs/configuration.md](docs/configuration.md).

## Limits — read before relying on it

- **MVP, not independently audited.** Found a leak? Report it privately:
  [SECURITY.md](SECURITY.md).
- **It protects what you declare.** An `open` column reaches the model as it is, personal
  or not. Columns you leave out are hidden. A table you leave out is not: the model sees its
  name, how many columns it has and how many rows. To hide it, see the
  [threat model](docs/threat-model.md#tables-you-did-not-declare).
- **Pseudonymization, not anonymization.** City + birth date + postcode can still single
  someone out.
- **Equal values get equal tokens.** That is what makes joins and counts work. It also shows
  the model which rows belong to one person and how often a value occurs, for as long as the
  token lives (24 hours by default).
- **The model can test a value it already knows.** `WHERE full_name = '...'` works under every
  profile, for 20 different values an hour by default. The server cannot tell your question
  from the model's guess.
- **Totals of ten or more digits are masked,** because they look like phone numbers. Ask for
  the figure in thousands or millions.
- **An agent with a shell on the same OS account can bypass the server** — read the
  database password, or sign in to the cards itself. For other people's data, use the
  closed installation: [docs/deployment.md](docs/deployment.md).
- **An agent that drives your browser sees the cards you open.** Don't let it use the
  browser you open cards in.
- **Parsing is the boundary.** Tests and benchmarks measure leaks; they don't prove
  there are none.

Full threat model: [docs/threat-model.md](docs/threat-model.md).

## Docs

[Setup](docs/setup.md) · [Configuration & profiles](docs/configuration.md) ·
[Benchmark](docs/benchmark.md) · [Threat model](docs/threat-model.md) ·
[Deployment](docs/deployment.md) · [Upgrading](docs/upgrading.md) · [Changelog](CHANGELOG.md)

## License

Apache-2.0. Attribution of the benchmark corpora: [NOTICE](NOTICE).
