# Threat model

incognito-sql is an early version and has not been audited. Found a way for a hidden value to reach
the model? Report it privately: see [SECURITY.md](../SECURITY.md).

The server is one layer; the database login and the OS account it runs as are the others.
For other people's data, run it in the *closed* installation profile
([docs/deployment.md](deployment.md)), and read what it does not protect against
before you rely on it.

## What it does not protect against

1. **Pseudonymization, not anonymization.** Quasi columns are shown as they are. City,
   birth date and postcode together can single out one person; the server does not
   coarsen them. Declare such a column hidden or identifier if the combination matters.
2. **A model with a shell, in the convenient profile.** An agent that runs commands as the
   server's OS user can read the client's MCP settings or the environment, find the DSN
   and connect to the database directly, or read a SQLite file whole.
   An agent that can only edit files needs no password: in a project set up by the plugin
   it can change `.incognito-sql/config.yaml`, open a column or loosen the profile, and the
   server takes the change without a restart. It cannot reach **another database** that way:
   the server opens only one the human allowed
   ([below](#which-database-the-server-opens)). The closed profile
   ([docs/deployment.md](deployment.md)) runs the server as another OS user that
   alone holds the secrets and the declaration. `incognito-sql check` looks for the known ways
   around it, from one account at one moment; its `closed` is
   [no proof of security](deployment.md#what-closed-does-not-mean). Docker is no boundary for an
   agent whose account controls Docker.
3. **"Does this person exist?"** A literal is allowed in `WHERE`
   (`full_name = 'Ivan Petrov'`), under every profile. It is meant for a name a human
   typed, but the server cannot tell who thought of it, so a model can test whether a
   value exists. The literal
   budget limits how many distinct values it can test; within the budget, single questions
   remain possible. Lower `limits.literal_budget` if that matters.
   **Under `permissive` a series of queries can rebuild a whole value.**
   `LIKE 'a%'`, `<`, `length()` and sorting each give away a fact, and enough facts spell
   the value out, though no single answer shows it. In our own test, with the budgets
   lifted, such a series recovered 61 of 66 values. The literal and probe budgets only
   slow it: they refill with the window and have no total cap. `balanced` and `strict`
   refuse these operations.
4. **People in open columns.** Notes, addresses, external ids can hold personal data.
   The declaration is yours; `init` lists the contradictions it sees and the output mask
   catches values that look personal, later too, but a name inside a note looks like any
   text.
5. **An agent in your browser.** An agent that drives your own browser (computer use, a
   browser extension) carries your session cookie and sees the cards exactly as you do;
   an agent running as your OS user can also copy the cookie from the browser's files and
   read cards without you until the session ends (8 hours by default, `session_ttl_s`). A
   password would not help: the agent sees what you type, or replaces the file that holds
   it. Do not let an agent drive the browser you open cards in, and run the agent under
   another OS account (a separate user, WSL, a dev container) so it cannot read that
   browser's files.
6. **Scan order.** With an index on an identifier column, a result that depends on the
   order rows are read in can reveal the rank of a hidden value, about one bit per query:
   equal values printed differently under `MAX` / `MIN`, `GROUP BY`, `DISTINCT` or
   `UNION`, a runtime error inside `EXISTS`, float rounding in `SUM` / `AVG` of a column.
7. **Timing.** A token compared with a column of another type, none of whose stored forms
   fit that type, becomes a constant false condition that the database answers quickly.
   On a large table the difference in latency tells whether the hidden value fits the type.
8. **Parsing is the boundary.** Any difference between how sqlglot reads a query and how
   the DBMS runs it is a potential leak. Our attack tests on five databases check
   this; they do not prove there is none.
9. **Per-DBMS gaps.** SQLite and DuckDB have no statement timeout of their own; the server
   cuts a statement at `statement_timeout_ms` (a progress check on SQLite, an interrupt on
   DuckDB). SQL Server has no read-only session. SQLite, DuckDB and
   SQL Server give no SQLSTATE, so their errors arrive as a bare `db_error`. On these
   systems the database login and file permissions carry the weight.
10. **A secret typed where a file, a name or a URL belongs.** The command line never
    repeats a value typed into a wrong argument in its error messages. But the path of a
    file it is about to write (`connect --file`, your home folder, `demo`'s folder,
    `init --out`) is printed as typed, in the question before writing, in the line that
    reports it written and in the next steps; only that path, never the DSN or a value
    from the database. A path built from `CODEX_HOME` is not printed: it is "the Codex
    config (from CODEX_HOME)". What makes up the client's entry is printed and written as
    typed: the server's name (`--name`, any letters, digits, `-` and `_` up to 64; it is
    the entry's key in the client's settings), the path of `--config` (also in the advice
    to run `check`) and the service's URL (`--url`; `connect` refuses a login, a query or a
    fragment in it, but not a token in its path or host). A secret pasted there shows on
    your terminal and, except for the paths printed before writing, in the client's
    settings.

11. **Tables you did not declare.** The declaration hides their columns, not the tables:
    [below](#tables-you-did-not-declare).

## Which database the server opens

The declaration names a variable, and an agent can edit the declaration. So the name alone
opens nothing: `project`, `serve` and `service` open a database only with a permission the
human gave in their own terminal, by `allow`, or by `secret` with `--project` or `--config`.

- **What it binds:** one project or config, one variable's name, one address: the system, the
  server, the port, the database, the login and the parameters after `?`. Another password
  keeps it; anything else needs a new yes. The command shows the address the driver will use.
  A database file is bound with the place its links lead to, so a link changed later needs a
  new yes, and the server opens that place; on a network share links are not followed, and `allow` says so.
- **Where it is kept:** `~/.config/incognito-sql/allowed.json`, outside every project, signed
  with a key made from the value key. For `service`, `<config>.allowed.json` in the
  administrator's folder.
- **Without it** the agent gets no table names, no counts, no values. The plugin's server also
  answers the same whether the variable is set or not; `serve` and `service` do not start, and
  their message to whoever starts them tells the two apart.
- **An `--env-file` cannot redirect it:** the server takes from it only the named variable, its
  key and its token, not the variables a driver reads by itself (`PGHOSTADDR`, `TDSHOST`).
  The same variables in the client's own environment do apply: keep them out of it.
- **The demo needs none:** a SQLite file that holds the invented shop, row for row.
- **`revoke`** takes it back: for the plugin's server at the agent's next query, which also
  closes its cards; for `serve` and `service` at the next start. These two also check the
  address, links included, only when they start.

What it does not do: an agent with a shell as your OS user goes around it, as it goes around
the server (item 2). In a database you allowed, an agent that edits the declaration can still
open a column. `init`, `try`, `assess`, `web` and `login` ask for no permission: you run them,
and the cards answer only a signed-in human.

**An address that cannot be allowed** is one whose text does not show where the driver goes:

- **another driver** than psycopg, psycopg2, PyMySQL, pymssql, DuckDB or SQLite;
- **a database file without its whole path**, or with `..` in it;
- **a parameter after `?` that is not in this table**, since some of them name another server,
  file or settings, or run SQL on connecting:

| Driver | Parameters it may have |
|---|---|
| psycopg, psycopg2 | `host`, `hostaddr`, `port`, `dbname`, `user` (each wins over its own place, and is shown so), `password`, `application_name`, `client_encoding`, `connect_timeout`, `tcp_user_timeout`, `keepalives`, `keepalives_idle`, `keepalives_interval`, `keepalives_count`, `target_session_attrs`, `sslmode`, `sslrootcert`, `sslcert`, `sslkey`, `sslpassword`, `sslcrl`, `sslnegotiation`, `ssl_min_protocol_version`, `ssl_max_protocol_version`, `sslsni`, `channel_binding`, `gssencmode`, `require_auth`, `krbsrvname`, `load_balance_hosts` |
| PyMySQL | `unix_socket`, `password`, `passwd`, `charset`, `use_unicode`, `program_name`, `connect_timeout`, `read_timeout`, `write_timeout`, `ssl_ca`, `ssl_cert`, `ssl_key`, `ssl_key_password`, `ssl_capath`, `ssl_cipher`, `ssl_check_hostname`, `ssl_verify_cert`, `ssl_verify_identity`, `ssl_disabled` |
| pymssql | `password`, `charset`, `timeout`, `login_timeout`, `tds_version`, `appname`, `encryption`, `read_only` |
| DuckDB | `threads`, `memory_limit` |

## Tables you did not declare

The model sees every table and view in the database's default schema that the server's login
sees. For one that the declaration does not list:

| The model can learn | It cannot learn |
|---|---|
| its name | the names and types of its columns. A guess is confirmed, though: a query that names a real column is refused as `hidden_column`, a wrong name as `unknown_column` |
| how many columns it has (`hidden_columns` in `describe`) | any value: a query that names a column is refused |
| how many rows it has, now and at any later time (`SELECT COUNT(*)`), so also whether it is empty | which rows, or how many rows meet a condition on its columns |

This holds under every profile, `strict` too. A name such as `hiv_patients`, or a number of rows
that grows, can itself be sensitive. No setting of incognito-sql hides a table; the database does:

- **The number of rows:** give the server's login no `SELECT` on the table. In the example below,
  grant the declared tables one by one instead of all of them.
- **The name and the number of columns:** MySQL and SQL Server list to a login only what it has
  rights on. PostgreSQL shows its catalog to every login, so there the name stays visible
  without the right to read: move the table to a schema outside the login's `search_path`,
  which is all the server reads. SQLite and DuckDB have no logins: give the server a file without the table.

Then ask the agent for `describe`: it lists exactly what the model sees.

## The database login is the real guard

The server never writes, and it opens read-only sessions where the DBMS has them; the
login is what holds when anything else slips. Give it one that can only read, ideally only
the declared tables:

```sql
-- Postgres (the server also sets default_transaction_read_only and statement_timeout)
CREATE ROLE reader LOGIN PASSWORD '...';
GRANT USAGE ON SCHEMA public TO reader;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO reader;
-- MySQL (the session is also set READ ONLY, with max_execution_time)
CREATE USER 'reader' IDENTIFIED BY '...';
GRANT SELECT ON shop.* TO 'reader';
-- SQL Server: no read-only session exists, the login is the only guard
CREATE LOGIN reader WITH PASSWORD = '...';   -- then, in the database:
CREATE USER reader FOR LOGIN reader;
ALTER ROLE db_datareader ADD MEMBER reader;
```

SQLite and DuckDB files are opened read-only (SQLite `mode=ro` with an authorizer, DuckDB
`read_only` with external access off); let the server's OS user only read the file.

## Audit log

`<name>.audit.jsonl` gets one JSON line per query: time, outcome, refusal reason, tables
touched, row count, duration, and what `audit_sql` in the config keeps of the SQL. Result rows
are never logged.

| `audit_sql` | What the line keeps |
|---|---|
| `redacted` (default) | the query's shape: keywords, functions, names of your tables and columns, tokens. Every other literal is `'?'` or `?`, every alias `alias_1`, `alias_2` |
| `none` | no SQL |
| `full` | the SQL with its literals and aliases as typed. The server warns of it at every start |

SQL is logged only for a query that passed every check: one refused before that (its columns,
its operations, a name that comes twice, an invalid token, a limit of the query) logs none.
Under `redacted`, a query with anything the server does not know to be safe to write logs no SQL
either, only the rest of its line.

A literal compared with an identifier is never logged as typed, under `full` too. Once the
query has spent its budgets it is a token, also when the database refuses the query; a query
over its budget logs `'?'` in its place and issues no token.

**Fixed in 0.2.1, known in 0.1.0 to 0.2.0:** those releases logged the literals of one kind of
refused query as typed. It takes a column name that comes twice, from an identifier behind a `*`
and from an open column (`SELECT x.id FROM (SELECT c.*, p.name ...) x WHERE x.name = '...'`). No
data was returned. Lines they wrote stay as they are: see [old logs](#old-logs).

**Treat the log as sensitive.** By default it still tells who looked at what: tables, columns,
times, and tokens that repeat for one person. Under `full`, and in every line written before
0.2.1, it is personal data: a literal compared with an open column (`WHERE city = '...'`), a
literal in the `SELECT` list and a column alias stand there as typed, a name or a phone number
among them. Lock the file, name who reads it, and set how long it is kept: the server neither
rotates nor deletes it.

`masked`
lists the columns whose cells were masked as looking personal, with the kind seen
(`orders.note: email`); the first time a column is masked, a warning on stderr says so and
how to settle it. `columns` names the base columns the query names (`people.full_name`),
refused or not; the columns behind a `*` once the query passed the checks. `probes`
is what the query spent of the probe budget. Start-up
errors on stderr name the failed step and the exception type, never the DSN or the
driver's message.

### Where the log is and who can read it

- **Plugin:** `.incognito-sql/config.audit.jsonl` in the project. Every program of your OS user can read it, your agent included. Its `.gitignore` keeps it out of commits, not out of backups or a synced folder.
- **By hand:** `<name>.audit.jsonl` next to the config `<name>.yaml`. The same programs can read it.
- **[Closed](deployment.md):** the same file in the service's folder. The service's account and administrators can read it.

On Linux and macOS the server sets the file to `0600`: its owner only. On Windows it sets no
rights: the file takes those of its folder, so lock the folder
([how](deployment.md#windows)). The server never sends the log to the model, but an agent that can
read your files can open it, and a name it holds, under `full` or from before 0.2.1, then
reaches another model.

### Old logs

An update does not clean lines already written, and the server deletes nothing. To retire a log:

1. Stop the server: close the client, or stop the service.
2. Check the log first: `incognito-sql audit verify --config <name>.yaml`, as the user the
   server runs as (with the plugin, `uvx incognito-sql audit verify ...`). Once the file is
   moved, a new chain begins and this one cannot be checked.
3. Move the file to a place only its reader can open, or delete it if your rules allow. Do not
   edit it: any changed line breaks the chain.
4. Start the server. It begins a new log.

Copies made earlier, such as backups, stay as they are. Do not send a log to a colleague, a
model or an issue: quote the `reason` and `outcome` of a line instead.

## What your profile holds on your data: `assess`

```bash
incognito-sql assess --config field.yaml --env-file secrets.env --fail-on breaks
```

Run as the service's user, with its config and secrets. For every identifier column of an
entity table, `assess` asks the server the same kinds of questions as our own tests: queries that cut a piece
out of the values (L1 whole, L2 a part), and series of yes-or-no questions that infer a
prefix, a substring, the length, the order or the existence of a value (L3), each in
several forms. The true values are read from the database directly and compared with the
answers. The report holds counts per column and level and a verdict against the column's
profile, never a value. The server is opened on a copy of the config in a temporary
directory, with its own budgets, audit log and tokens, so live agents keep theirs.

`--targets N` values per column (3); `--capacity` also runs the series with the literal
and probe budgets lifted, to show what each channel carries and, as hours, how long the
config's own budgets make the series wait (`-` when nothing was read, `closed` when a
budget the series needs is 0, `unlimited` when none it needs has a cap);
`--json` for CI; `--fail-on breaks` exits 1 when a column breaks its profile's claim. The
series send thousands of queries per column with `--capacity`: run it on a replica.
`assess` is tested on all five DBMS (`tests/integration/test_matrix_assess.py`).

Columns the config does not name are hidden: every cut of them must be refused, and the
report lists each as `hidden: refused N/N`.

## For your DPO: `report`

```bash
incognito-sql assess --config field.yaml --json > assess.json
incognito-sql report --config field.yaml --assess assess.json
```

One row per column: its class and profile, what the model may learn of it by that
claim, what `assess` measured if its report is given, and over the period how many
queries named the column, their outcomes and refusal reasons, and how many answers had
its cells masked and of what kind. A column the config does not name appears as hidden,
with the attempts on it; a query refused before its columns were resolved (its syntax,
the allowlist) names none and is counted in the heading, as are masks of computed
columns, which belong to no base column, and the probes spent (lines written before the
log counted them, apart). `report` only reads files, the config, the `assess` report and the
audit log; it asks nothing of the database. The period is the last 30 days, named in the
report's heading; `--since YYYY-MM-DD` or `--since all`; `--json`. Counts, names,
classes, profiles and reasons only: no value and no query, not even tokenized.
