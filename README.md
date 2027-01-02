<!-- mcp-name: io.github.khodossss/incognito-sql -->

<h1 align="center"><picture>
  <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/khodossss/incognito-sql/main/docs/assets/banner-dark.svg">
  <source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/khodossss/incognito-sql/main/docs/assets/banner-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/khodossss/incognito-sql/main/docs/assets/banner-animated-dark.svg">
  <img src="https://raw.githubusercontent.com/khodossss/incognito-sql/main/docs/assets/banner-animated-light.svg" width="100%" alt="Incognito SQL. Give AI access to your database. Choose what it can see.">
</picture></h1>

<p align="center"><a href="https://pypi.org/project/incognito-sql/"><img src="https://img.shields.io/pypi/v/incognito-sql?color=2350E8" alt="pypi: v0.2.2"></a>
<a href="https://github.com/khodossss/incognito-sql/actions/workflows/ci.yml"><img src="https://github.com/khodossss/incognito-sql/actions/workflows/ci.yml/badge.svg" alt="CI: passing"></a>
<a href="#quick-start"><img src="https://img.shields.io/badge/databases-Postgres_%7C_MySQL_%7C_SQL_Server_%7C_SQLite_%7C_DuckDB-2350E8" alt="databases: Postgres | MySQL | SQL Server | SQLite | DuckDB"></a>
<a href="https://github.com/khodossss/incognito-sql/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-555555" alt="license: Apache-2.0"></a></p>

**Easy to set up. Give your AI agent access to only the data it needs.**

Incognito SQL is an MCP server for Claude Code, Codex, Cursor and OpenCode. You mark the columns with names, phones, e-mails or IDs. The model gets a token in place of each value, and can still join, group, count and filter on it. You click the token to see the real value.

**You decide what is personal.** Columns you leave open reach the model as they are. Columns you do not list stay hidden.

<p align="center"><a href="#quick-start">Quick start</a> · <a href="#how-it-works">How it works</a> · <a href="#choose-a-profile">Profiles</a> · <a href="#limits">Limits</a> · <a href="https://github.com/khodossss/incognito-sql/blob/main/docs/how-we-test.md">How we test</a></p>

## Demo

<p align="center"><a href="https://github.com/khodossss/incognito-sql/blob/main/docs/demo.md#the-recorded-session"><picture>
  <source media="(prefers-reduced-motion: reduce) and (max-width: 600px)" srcset="https://raw.githubusercontent.com/khodossss/incognito-sql/main/docs/assets/session-narrow-cover.png">
  <source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/khodossss/incognito-sql/main/docs/assets/session-wide-cover.png">
  <source media="(max-width: 600px)" type="image/webp" srcset="https://raw.githubusercontent.com/khodossss/incognito-sql/main/docs/assets/session-narrow.webp">
  <source type="image/webp" srcset="https://raw.githubusercontent.com/khodossss/incognito-sql/main/docs/assets/session-wide.webp">
  <img src="https://raw.githubusercontent.com/khodossss/incognito-sql/main/docs/assets/session-wide.gif" width="100%" alt="A real Claude Code session. Two tables show the same six customers: the database holds their names, the agent gets tokens, with the same cities, amounts and dates. Asked who stopped ordering, the agent writes SQL and finds 6 of 40 customers. Asked for names and emails, it answers that it cannot write them out, because the database only gives it pseudonyms. The person opens the customer card in a browser, after signing in.">
</picture></a></p>

<p align="center"><b><a href="https://github.com/khodossss/incognito-sql/blob/main/docs/demo.md">▶ See the full demo</a></b><br><sub>A real Claude Code session with Incognito SQL 0.2.1. The shop and its people are invented. <a href="https://github.com/khodossss/incognito-sql/blob/main/docs/demo.md#the-recorded-session">What is real</a></sub></p>

## One question, two views

You ask *"Who spent the most?"* The model gets the right answer, 320.5 in Tellport, and no name.

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/khodossss/incognito-sql/main/docs/assets/flow-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="https://raw.githubusercontent.com/khodossss/incognito-sql/main/docs/assets/flow-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/khodossss/incognito-sql/main/docs/assets/flow-wide-dark.svg">
  <img src="https://raw.githubusercontent.com/khodossss/incognito-sql/main/docs/assets/flow-wide-light.svg" width="100%" alt="One result, two views. In the database: Mira Quellbrandt, Tellport, 320.5 and Oskar Vennholm, Brindle, 310.0. The agent gets tokens in place of the names, and the same cities and amounts. You open a token in your browser, signed in, and see the real name.">
</picture>

Asking for the name in another shape is refused before the query runs:

```sql
-- both refused: pii_operation
SELECT upper(full_name) FROM customers
SELECT substr(full_name, 1, 3) FROM customers
```

**Can the agent just open the link?** Not by fetching it: without your sign-in the link answers `401` and shows no value. An agent that drives your browser, or runs commands as your OS user, can get around this. See [Limits](#limits).

## Why it's different

Common approaches mask what *looks* personal in the answer, or scan the query for keywords. Both can miss a value that was upper-cased, cut or renamed on the way out.

- **It decides before the query runs.** Every output and comparison is traced to its base columns. Only SQL rebuilt from the checked query runs, never the model's own text.
- **Hidden values stay useful.** The same value keeps the same token, for 24 hours by default. So joins, groups, counts and follow-up questions work.
- **Real values are for people.** A token opens as a card in your own browser, behind a sign-in.
- **Five databases, one set of rules:** PostgreSQL, MySQL, SQL Server, SQLite and DuckDB.

> **Before you install:** it is one layer, not a guarantee. An agent that can run commands or read files as your OS user can go around it. For other people's data, use the [closed installation](#a-demo-is-not-a-protected-installation).

## Quick start

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) on your `PATH`. The demo needs no database and no password.

**1. Install the plugin**, then restart the client.

Claude Code:

```sh
claude plugin marketplace add khodossss/incognito-sql
claude plugin install incognito-sql@incognito-sql
```

Codex:

```sh
codex plugin marketplace add khodossss/incognito-sql
codex plugin add incognito-sql@incognito-sql
```

**2. Open an empty folder and ask your agent:**

> Show me incognito-sql on the demo.

> Who spent the most?

The answer is a customer from Tellport with 320.5, and a link instead of a name. Say yes when the agent offers to sign you in, then open the link: the card says Mira Quellbrandt.

![The real card in the browser: Mira Quellbrandt, with the matching row of the customers table](https://raw.githubusercontent.com/khodossss/incognito-sql/main/docs/assets/card.png)

**3. Then your own data:**

> Connect my database through incognito-sql.

The agent reads the schema, goes through the columns with you and writes the rules. You type the database password in your own terminal, not in the chat. You also confirm there which database this project may use.

<details>
<summary><b>The first start is slow once</b></summary>

<br>

The plugin downloads about 40 packages. In four runs on a lightly loaded Windows 11 computer this took 23 to 28 seconds. On a busy computer or a slow network it can take minutes. Later starts answer in a few seconds.

- **Claude Code:** until the server is up, a call waits, or answers that the server is `starting`.
- **Codex:** the tools appear only when the server is up. If the agent says it has none, wait and ask again.

It is ready when the agent's `setup_status` answers `"ready": true`, once the demo or your database is set up.

If you have no Python 3.12 or newer, `uv` downloads it first, and Claude Code may show the server as failed. Run this line once, then restart the client:

```sh
uvx --python ">=3.12" --from "incognito-sql[mcp]" incognito-sql --help
```

</details>

<details>
<summary><b>PostgreSQL, MySQL, SQL Server and DuckDB</b></summary>

<br>

SQLite works at once. The other databases need a driver, and the plugin does not download it by itself. The agent shows you one `uv tool install` line: run it and restart the client. Run it again after an update of the plugin. [Database drivers](https://github.com/khodossss/incognito-sql/blob/main/docs/setup.md#database-drivers)

</details>

<details>
<summary><b>OpenCode, Cursor and other clients, or no plugin</b></summary>

<br>

OpenCode: `uvx incognito-sql skill opencode`. In any other client, ask the agent to set up incognito-sql: it follows `incognito-sql guide`. By hand: [Setup](https://github.com/khodossss/incognito-sql/blob/main/docs/setup.md)

</details>

<details>
<summary><b>Stop or remove it</b></summary>

<br>

The server and its cards stop when you close the client. To remove the plugin, run `claude plugin uninstall incognito-sql@incognito-sql` or `codex plugin remove incognito-sql@incognito-sql`, then delete the `.incognito-sql/` folder of the project. [What else stays on the computer](https://github.com/khodossss/incognito-sql/blob/main/docs/setup.md#stop-and-remove)

</details>

## How it works

1. **You declare each column once**, in a YAML file. The agent drafts it from your schema.
2. **The query is checked.** What the rules do not allow is refused, with a reason and a hint the agent can use.
3. **A new query is built** from the checked one. Only a single `SELECT` runs, in a read-only session where the database has one. SQL Server has none: give the server a read-only login.
4. **The answer is shaped.** Declared values become tokens. Other cells that look like an e-mail, phone, card number or IBAN are masked too. A name inside a note is not recognized.

| You declare a column | The model gets | You see on a card |
|---|---|---|
| `identifier`: names, phones, IDs | a token | the value |
| `open`: amounts, dates | **the value** | the value |
| `open_quasi`: city, birth date | **the value** | the value |
| `closed`: notes, health data | nothing | the value |
| `closed_hidden`, or not listed | nothing | nothing |

## Comparison

**Your AI agent can analyze personal data without seeing the values you protect.**

It joins tables, groups records, counts and filters by tokens. Incognito SQL checks every query before it runs, keeps a column closed until you classify it, and lets you open the original value in your own browser, after you sign in.

**We studied 24 other open-source tools** by their docs and code. Here are the six closest to ours. None of the six covers all of the first five rows.

|  | Incognito SQL | Also among the six |
|---|---|---|
| **Every query is checked before it runs** | **✓** | [pseudo&shy;gate](https://github.com/zichengalexzhao/pseudogate), [ware&shy;house-mcp](https://github.com/tantn89/warehouse-mcp), [dbmcp](https://github.com/haymon-ai/dbmcp) (for listed columns) |
| **A column you did not list stays closed** | **✓** | [ware&shy;house-mcp](https://github.com/tantn89/warehouse-mcp) |
| **The agent joins, groups and filters by tokens** | **✓** | [pseudo&shy;gate](https://github.com/zichengalexzhao/pseudogate), [veil](https://github.com/lemonadesaltbagel/veil), [ware&shy;house-mcp](https://github.com/tantn89/warehouse-mcp), [keeper](https://github.com/mtch3n/keeper) (in one session) |
| **You can ask about a person by a real name** | **✓ up to 20 a session** | [keeper](https://github.com/mtch3n/keeper), [veil](https://github.com/lemonadesaltbagel/veil) |
| **You open the real value yourself** | **✓ in your browser** | [data&shy;charter](https://github.com/datacharter/datacharter), [pseudo&shy;gate](https://github.com/zichengalexzhao/pseudogate), [veil](https://github.com/lemonadesaltbagel/veil) |
| **Postgre&shy;SQL, MySQL, SQL Server, SQLite and DuckDB** | **✓ all five** | [data&shy;charter](https://github.com/datacharter/datacharter) |
| **BigQuery or Snow&shy;flake** | — | [data&shy;charter](https://github.com/datacharter/datacharter), [ware&shy;house-mcp](https://github.com/tantn89/warehouse-mcp), [pseudo&shy;gate](https://github.com/zichengalexzhao/pseudogate) (BigQuery) |
| **Finds personal columns for you** | — you review each column | [dbmcp](https://github.com/haymon-ai/dbmcp), [data&shy;charter](https://github.com/datacharter/datacharter), [keeper](https://github.com/mtch3n/keeper), [pseudo&shy;gate](https://github.com/zichengalexzhao/pseudogate), [veil](https://github.com/lemonadesaltbagel/veil) |

<sub>✓ yes · — no</sub>

**[See all 24 tools compared](https://github.com/khodossss/incognito-sql/blob/main/docs/comparison.md)**, with a source for each answer and advice on when to choose another one.

**Our own checks:** 601 attack and edge-case tests on five databases found no hidden value in what the model gets. They ran on December 30, 2026 with the query-checking code of 0.2.1, on invented data. That is evidence, not a guarantee. [How we test](https://github.com/khodossss/incognito-sql/blob/main/docs/how-we-test.md)

**What it asks of you:** you decide on every column you want to use, and the default profile refuses some ordinary SQL, such as `SUM(qty * price)`. An agent that can run commands as your OS user can go around it.

<sub>Checked on January 1, 2027, from docs and code; we did not run the other tools. [Sources and versions](https://github.com/khodossss/incognito-sql/blob/main/docs/comparison.md#versions)</sub>

## Choose a profile

- **`balanced`**, the default: for CRM, orders and internal analytics. It refuses sorting by a hidden name or searching for a part of it, and also `SUM(qty * price)`, window functions and grouping by a key that can be NULL.
- **`strict`**: for health, finance and regulated data. It refuses more, such as sums over floating-point columns.
- **`permissive`**: for prototypes and invented data. **A patient agent can rebuild a hidden value** from many small answers: in our test, 221 queries spelled out one name with the hourly limits lifted.

`SUM(qty * price)` and window functions are refused on open columns too. If your reports need them, try your own queries first. [All rules of the profiles](https://github.com/khodossss/incognito-sql/blob/main/docs/configuration.md#protection-profiles)

**How much ordinary SQL still works?** We sent 1,010 ready-made queries through each profile and compared the answers with the database:

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme:dark)" srcset="https://raw.githubusercontent.com/khodossss/incognito-sql/main/docs/assets/benchmark-narrow-dark.svg">
  <source media="(max-width: 600px)" srcset="https://raw.githubusercontent.com/khodossss/incognito-sql/main/docs/assets/benchmark-narrow-light.svg">
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/khodossss/incognito-sql/main/docs/assets/benchmark-wide-dark.svg">
  <img src="https://raw.githubusercontent.com/khodossss/incognito-sql/main/docs/assets/benchmark-wide-light.svg" width="100%" alt="Right answers out of 1,010 queries: permissive 926, balanced 883, strict 843. Nearly all the rest were refused, a few had a number masked. Version 0.1.4 on SQLite, December 26, 2026. No language model took part.">
</picture>

This is version 0.1.4 on SQLite, with the hourly limits lifted and databases we chose. Your schema will give another number. [How we measured](https://github.com/khodossss/incognito-sql/blob/main/docs/how-we-test.md#how-much-ordinary-sql-works)

## A demo is not a protected installation

The plugin runs as your OS user. That is fine for the demo and for your own data. For other people's data, the server has to run where the agent cannot reach it.

| | Plugin | Closed installation |
|---|---|---|
| **Good for** | the demo, your own data | sensitive company data |
| **Runs as** | your OS user | a separate OS account |
| **Password and rules** | the agent can reach them | only the service can |
| **Before you start** | demo: nothing; your own data: allow the database in your terminal | a read-only login, every column reviewed, `check` and `assess` run |

[How to set up the closed installation](https://github.com/khodossss/incognito-sql/blob/main/docs/deployment.md). It is tested on Linux. The Windows steps have not been tested end to end.

## Where your data goes

Incognito SQL has no cloud service and no telemetry. It runs on your computer or server and shows the cards on `127.0.0.1` only.

- **Your model's provider gets** your questions, table and column names, row counts, the values of open columns, tokens, counts and sums. A name you type in the chat reaches it too.
- **You get** the real values, signed in to the cards.
- **PyPI and GitHub get** download requests when you install or update.

The real values behind the tokens are kept encrypted next to the rules.

By default the audit log keeps queries without the values typed into them. With `audit_sql: full`, it keeps most of them as typed, in plain text; so did every version before 0.2.1. **Treat the log as sensitive data either way.** [Where it is and who can read it](https://github.com/khodossss/incognito-sql/blob/main/docs/threat-model.md#where-the-log-is-and-who-can-read-it)

## Limits

- **Early version.** [How we test it, and what that does not prove](https://github.com/khodossss/incognito-sql/blob/main/docs/how-we-test.md)
- **It protects what you declare.** Open columns reach the model, personal or not. The model also sees the name and the number of rows of a table you did not declare. [How to hide a table](https://github.com/khodossss/incognito-sql/blob/main/docs/threat-model.md#tables-you-did-not-declare)
- **An agent with a shell on your OS account can go around it:** read the database password, change the rules or sign in to the cards.
- **An agent that drives your browser sees the cards you open.** Keep it out of that browser.
- **It is pseudonymization, not anonymization.** City, birth date and postcode together can still point to one person. Equal tokens show which rows belong together.
- **The model can test a value it already knows**, such as `WHERE full_name = '...'`, up to 20 different values in a session, and 20 an hour in all, by default.
- **Totals of ten or more digits are masked**, because they look like phone numbers. Ask for them in thousands or millions.

Full list: [Threat model](https://github.com/khodossss/incognito-sql/blob/main/docs/threat-model.md)

## Documentation

- [Setup](https://github.com/khodossss/incognito-sql/blob/main/docs/setup.md): clients, drivers, passwords, removal
- [Configuration](https://github.com/khodossss/incognito-sql/blob/main/docs/configuration.md): columns, profiles, limits, refusal codes
- [Deployment](https://github.com/khodossss/incognito-sql/blob/main/docs/deployment.md) and its [checklist](https://github.com/khodossss/incognito-sql/blob/main/docs/closed-checklist.md): the closed installation
- [How we test](https://github.com/khodossss/incognito-sql/blob/main/docs/how-we-test.md) and [how it compares with other tools](https://github.com/khodossss/incognito-sql/blob/main/docs/comparison.md)
- [Upgrading](https://github.com/khodossss/incognito-sql/blob/main/docs/upgrading.md): from 0.1.x the default profile changes
- [Security](https://github.com/khodossss/incognito-sql/blob/main/SECURITY.md): report a leak privately · [Changelog](https://github.com/khodossss/incognito-sql/blob/main/CHANGELOG.md) · [Contributing](https://github.com/khodossss/incognito-sql/blob/main/CONTRIBUTING.md)

[Apache-2.0 license](https://github.com/khodossss/incognito-sql/blob/main/LICENSE). Credits for the test sets: [NOTICE](https://github.com/khodossss/incognito-sql/blob/main/NOTICE).

## More from the author

Made by [Alexander Khodos](https://github.com/khodossss). Other open-source tools for AI agents:

<table>
<tr>
<td align="center" valign="top" width="33%"><a href="https://github.com/khodossss/live-agent-review"><img src="https://raw.githubusercontent.com/khodossss/incognito-sql/main/docs/assets/projects/live-agent-review.svg" width="64" height="64" alt=""><br><b>Live Agent Review</b></a><br>Write and review code at the same time.</td>
<td align="center" valign="top" width="33%"><a href="https://github.com/khodossss/open-ui-mcp"><img src="https://raw.githubusercontent.com/khodossss/incognito-sql/main/docs/assets/projects/open-ui-mcp.svg" width="64" height="64" alt=""><br><b>Open UI MCP</b></a><br>Give your AI agent better design taste. Unofficial.</td>
<td align="center" valign="top" width="33%"><a href="https://github.com/khodossss/ps5-remoteplay-mcp"><img src="https://raw.githubusercontent.com/khodossss/incognito-sql/main/docs/assets/projects/ps5-remoteplay-mcp.svg" width="64" height="64" alt=""><br><b>PS5 Remote Play MCP</b></a><br>Give your AI agent a controller. Unofficial.</td>
</tr>
</table>
