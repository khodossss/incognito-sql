# Changelog

All notable changes to incognito-sql are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

0.0.1 and 0.0.2 were stages of development and were never released as packages; their dates
are when the stage was finished. How each check was measured is in
[docs/how-we-test.md](docs/how-we-test.md), not here.

## [0.2.2] - 2027-01-02

### Fixed

- **The server starts without the extra `[mcp]`.** The MCP SDK now comes with the package.
  Before, the server did not start after `uvx incognito-sql project`, the command some MCP
  catalogs show, or after a plain `pip install` or `uv tool install`: it ended in
  `No module named 'mcp'`. Commands that name `[mcp]` work as before and install the same
  packages.

### Changed

- The MCP Registry's entry (`server.json`) needs no `--with` any more: the command is
  `uvx incognito-sql@<version> project`.

### Removed

- The benchmark, its attack sets and its adapters for other tools are no longer part of the
  public repository. Versions up to 0.2.1 keep them. The package never held them, and the
  product's own tests stay in `tests/`.

## [0.2.1] - 2027-01-01

### Security

- **The server opens only a database the human allowed.** Before, an agent that edited the
  declaration could name any variable of the environment, and the server opened that database;
  with the plugin, `draft_declaration` showed its tables and columns without any edit. Now the
  human allows each database once, in their own terminal, with the new `allow`, or with `secret`
  and `--project` or `--config`; `revoke` takes it back. **An existing setup asks once after the
  upgrade**: see [docs/upgrading.md](docs/upgrading.md).
- **An `--env-file` gives only the database's variable, the key and the token.** Before, it could
  also set a variable that a driver reads by itself, such as `PGHOSTADDR`, and so send the login
  and its password to another server.

### Changed

- **The audit log no longer keeps what was typed into a query.** By default a line holds the
  query's shape: keywords, functions, the names of your tables and columns, and tokens. Other
  literals become `'?'` or `?`, aliases `alias_1`, `alias_2`. What the server does not know to be
  safe to write is left out with the whole SQL. Lines already written are not changed. A script
  that reads literals out of `sql_tokenized` needs `audit_sql: full`.

- The plugin's cards: a name, an icon and one text in Claude Code and Codex, and a new summary on
  PyPI. The plugin keeps its name `incognito-sql`, so an installed one updates as before.

### Added

- `server.json` and the `mcp-name` line in the README, for the official MCP Registry.
- The config key `audit_sql`: `redacted` (the default), `none` (no SQL in the log) or `full`
  (literals and aliases as typed, as before). `full` is warned of at every start and by `check`,
  since the log then holds personal data. 0.2.0 refuses a config with this key: remove it before
  going back.

### Fixed

- On DuckDB and SQL Server a text column compared with a quoted text (`note = 'a'`, `<>`, `<`,
  `IN`, `BETWEEN`, `CASE`, `COALESCE`) is answered again beside a `hide: "*"` rule, under every
  profile, and under `strict` inside `EXISTS`, `IN (SELECT ...)`, a scalar subquery or a `WITH`
  query. The second check of a query did not know that the value it had bound was text, and
  refused it (`hidden_rows`, `fallible_subquery`). A text column compared directly with a
  number is refused as before.
- The audit log could hold a literal in clear that the query compared with an identifier. It
  took a query where one name comes twice, from an identifier behind a `*` and from an open
  column (`SELECT x.id FROM (SELECT c.*, p.name ...) x WHERE x.name = '...'`). The query was
  refused and no data was returned, but its line kept the name as the model had typed it. All
  releases from 0.1.0 to 0.2.0 did this. Now a query logs its SQL only once it has passed every
  check, so one refused for an invalid token or a limit of the query logs no SQL either. Lines
  already written stay as they are: treat an older log as personal data.

## [0.2.0] - 2026-12-29

### Added

- A refusal of the query's form names its `cause` (`computed_aggregate`, `window_function`,
  `ungrouped_column` and others) with a hint for that construct, instead of one text for every
  `node_not_allowed`. What is accepted and refused has not changed; refusals about personal
  data, tokens and budgets carry no cause.
- The server instructions are 3,100 characters instead of 5,600, with the rules of SQL and of
  refusals first: Claude Code passes on only the first 4,096, and the part about refusals was
  lost. No text suggests that the agent total rows itself in place of a refused query.
- The hint of `pii_operation` says that no setting allows a function on an identifier, and
  when to stop and tell the user.

### Changed

- **The default protection profile is `balanced`, no longer `permissive`.** Under
  `permissive` a long enough series of allowed queries can rebuild a hidden value. A
  config that names its profile is not affected. One without `protection` now refuses, on
  an identifier column, `LIKE`, `<` `>` `<>`, sorting, `MIN` / `MAX` and `length()`, and in any
  query window functions, `SUM` / `AVG` over an expression and grouping by a key that can
  hold NULL; set `protection: permissive` to keep them.
- The descriptions of the skill and of the plugin say what is protected: the columns declared
  personal. They said that the agent works "without receiving the values", which is not so for
  open columns.
- `serve`, `service` and `check` say when the config names no profile and which one applies.
  A client hides those lines, so `describe` carries a `protection_note` for the agent to
  pass on, and the plugin's `setup_status` a `protection_notes`.
- `init` and `draft_declaration` write the profile into the declaration, so a later change of
  the default does not move it; so does the declaration `demo` writes.
- `setup --case own` over an existing config offers the profile the config names. It used to
  offer the default: Enter turned a `strict` config into `permissive`.
- `check` finds more of what an agent could do around the server: read the audit log;
  change, replace or unlock the config, the secrets, the token store, the log or a folder
  above them; act as an administrator (root, `sudo`, `docker`, Administrators also without
  elevation, `docker-users`). An installation it called `closed` may now be `convenient`.
- `check` says what its `closed` is worth: one account, now, and no proof of security; it names
  what it did not probe. Without `--config` it no longer says `closed`, at best `unknown`: the
  policy was never looked at.

### Fixed

- A missing database driver is named, with what to do. The plugin brings SQLite alone, and any
  other database ended in `cannot open the database (ModuleNotFoundError)`. The message now
  gives the line that installs the driver for this version and keeps the drivers installed
  before, also after an update, and says to restart the client. `init`, `serve`, `try` and
  `assess` say it too. See [docs/setup.md](docs/setup.md#database-drivers).
- The first start of the plugin no longer runs out of the client's time. It downloads the
  server, which can take longer than the 30 seconds Claude Code waits, and the tools were
  then missing for the whole session. In Claude Code the plugin now answers at once and
  starts the server behind it: a call made too early waits, then says that the server is
  still starting, and a start that failed is tried again by the next call, with no restart.
  In Codex the plugin allows a first start ten minutes, and the tools appear in the same
  session once the server is up. The download itself is as long as before, and so is the
  time to the first real answer. On a computer without Python 3.12 or newer, `uv` downloads
  Python before the plugin can answer, and that may still take longer than Claude Code waits:
  the README has a line to run beforehand.
- `demo` on Windows prints lines that work when pasted: the DSN is quoted in both
  PowerShell lines, and Git Bash gets lines of its own. After `uvx incognito-sql demo` the
  next command starts with `uvx` too, as does the `check` that `connect` suggests: a `uvx`
  run leaves no `incognito-sql` on the `PATH`.
- Commands printed on Windows quote paths with backslashes, so Git Bash reads them as well.
  So does a path with an apostrophe (`C:\Users\Jo O'Neil`), now in double quotes.
- On Python 3.14, a moment written with the hour 24 is no longer bound against an
  identifier column as midnight of the next day. It is not bound at all, as on 3.12 and 3.13.
- The Windows steps for the closed service set the task's limits: by default Windows ends a
  scheduled task after 72 hours and does not start it on battery.
- `check` on Windows no longer reports a file that another process holds open as closed: it
  is `in use`, and the verdict `unknown`.
- The documentation of the audit log says what stays in it as typed: treat it as personal data.
- The documentation says what the model sees of a table the declaration does not list: its
  name, its number of columns and its number of rows. It was so before.
- The documentation names a refusal that goes too far, as in earlier releases: on DuckDB and SQL
  Server, a query over a table with a `hide: "*"` rule gets `hidden_rows` when it compares a
  text column with a quoted text. See [Row rules](docs/configuration.md#row-rules).

## [0.1.4] - 2026-11-08

### Added

- `guide` and `setup` run to their end on Linux and macOS. There the OS keeps no
  variable for the user, so the steps name the file secrets go to: `{folder}/demo.env`
  for the demo, `~/.config/incognito-sql/<name>.env` (folder 700, file 600) for your own
  database, and the client's entry starts `serve --env-file` with it. In the closed case
  the human's token goes to `~/.config/incognito-sql/<name>-client.env`, which a new
  step loads in the shell's profile.

### Changed

- The literal budget counts each spelling of a literal as its own unit. `'anna ivanova'`
  and `'Anna Ivanova'` used to cost one unit, while for a value no answer had shown yet
  they answered differently: the exact case and spaces of a value could be tried for
  free.

### Fixed

- `setup` waits for the `claude mcp add` command that Claude Code's step prints, instead
  of asking to restart the client before the server was added.
- `open_cards` takes the port and issues the sign-in code in one look: a setup reopened
  by another call in between could open `http://127.0.0.1:None/login/…` and report it
  opened, or fail on closed sessions (issue #1, reported by Matt Abate).
- `open_cards` with `web_enabled: false` says the cards are off, not that another
  program holds their port.
- The project server takes a declaration saved while it was being read: it stamped the
  old content with the new file's time and kept it until the next edit, so a column
  changed to `identifier` could still return its values. The stamp is now the hash of
  the bytes read.
- `draft_declaration` over an existing declaration only lists contradictions: it no
  longer writes the database file's DSN into the project's `.env`, which moved `query`
  to another database or shadowed the variable named by `dsn_env`.
- The project server serves the cards once their port is free, without an edit of the
  declaration: a port held at the start kept `open_cards` refusing and
  `human_sees_more` false.
- Cards that cannot open no longer break every project tool: `query` and
  `setup_status` answer, and `open_cards` says why there are no cards.
- `setup_status` reads the open setup and its cards in one look, and says why no cards
  are served (off, cannot open, port held).
- A person card opens when its key holds a slash (`A/1`) or is a dot segment (`..`):
  both answered 404.
- The project's `.env` keeps one line per variable: a DSN written as `NAME = value`, or
  after a BOM, was repeated and the old value still won.
- A sort position in parentheses, `ORDER BY (1)`, counts as a probe like `ORDER BY 1`:
  with `probe_budget: 0` it sorted by an identifier column instead of answering
  `probes_off`, and otherwise it spent nothing from the probe budget.
- On SQL Server a `LIKE` pattern with a bracket class (`[a-z]`, `[^a]`) is a `contains`
  probe, not a `prefix` one: `'[ -~][ -~][ -~]'` passed under `allow: [prefix]` while
  it measured the value's length.
- On SQLite a whole number compared with a `NUMERIC` or `DECIMAL` identifier column is
  bound as an integer: a value such as 12345678901234567 was bound as a float, lost
  precision and found no row, by literal or by token.
- Parallel queries in one server no longer fail with `internal_error`: the query rate
  shared its database connection between threads without a lock.
- `setup --case change` no longer asks to confirm when the diff widens nothing, and
  keeps a change that only narrows: an Enter on that question put the old config back.
- `setup --case change` puts the config back when the changed one does not load, and
  says why in one line that repeats no value of the config, instead of a traceback.
- The `columns` step run again on a config already decided (`setup --case own --from
  columns`) proposes the classes and tables of people it declares: it wrote
  `columns: {}` and `entities: []`.
- `setup --case projects` asks which config gets the cards' port: it ran
  `set <config> web_port …`. The demo's cards step names the demo's config.
- `check` reads the client settings that `CLAUDE_CONFIG_DIR` and `XDG_CONFIG_HOME`
  move, as `skill` already did: an entry with the DSN in its `env` there went unnoticed.
- `assess` names tables and columns as the database spells them: on Postgres a table
  such as `"Clients"` failed with code 2.
- `env` and `secret` refuse an env file that is not UTF-8 in one line instead of a
  traceback; `secret` says it before the password is typed. A value with any line break
  (`\f`, `\x85`, ` `, …) is refused: the file's reader split it into lines.

## [0.1.3] - 2026-11-05

### Fixed

- The plugin's setup offers the sign-in to the cards as soon as the setup is ready and
  the human can see more than the agent (identifier or closed columns), not only once an
  answer holds links: with names declared closed no answer ever did. `setup_status`
  says it as `human_sees_more`.
- The review names the people table in the form the declaration reads,
  `entities: [{table: <table>, pk: <key>}]`: an agent wrote `key:` and the
  declaration stopped loading until it noticed.
- The `ambiguous_column` hint also names an alias that repeats a column's name
  (`MIN(v.department) AS department`): the agent was told only to qualify columns.

## [0.1.2] - 2026-11-04

### Changed

- **Column classes are named by who sees the value**: `identifier` (the model a token,
  you the value), `open` (both the value), `open_quasi` (was `quasi`: both the value, it
  may identify in combination), `closed` (was `free_text`: the model nothing, you the
  value on a card), `closed_hidden` (was `secret`: nobody). The old names are still read,
  so declarations written for 0.1.0 and 0.1.1 keep working; `init`, the demo, `describe`,
  `diff` and `try` speak the new ones.
- `init` and the plugin's draft suggest `closed` for health and other special data
  (diagnosis, disease, medication, religion and the like) instead of `open`.
- The plugin's setup asks which table holds people (`entities`) and the protection
  profile (strict for health or finance, balanced for a CRM, permissive for own or test
  data), names every class with what it does, and offers the human to see the real
  values once an answer holds links. `setup_status` shows the profile in force.

## [0.1.1] - 2026-11-04

### Added

- **The plugin carries the server.** In Claude Code and Codex the plugin now starts
  `incognito-sql project` in every project: nothing to run in a terminal, nothing to write
  into the client's settings, no restart. Its tools do the setup: `setup_status` (what is
  set up and the next step), `create_demo`, `draft_declaration` (from the database's
  schema; a database file by its path, a server database by the variable the human set
  with `secret`) and `open_cards` (signs the human in on their own browser; the link is
  never returned to the agent), beside `describe` and `query`. A declaration written or
  edited, or a DSN set, during the session is taken at once.
- A project keeps its setup in `.incognito-sql/` (declaration, tokens, audit, and the
  DSNs that are no secret), with a `.gitignore` that keeps it out of commits. Each
  project gets its own cards port.

### Changed

- The plugin's skill walks the setup through these tools, and tells the agent to stop
  and say what was refused when a command or a tool call is blocked, instead of working
  around it.
- A card link the page does not hold says why: it opens only on the card page of the
  setup that gave it.

## [0.1.0] - 2026-11-04

The first release. It holds everything since 0.0.3, which was never published: 0.0.4 and
0.0.5 did not come out on their own, and 0.0.5a1 was a test build.

### Added

- **Setup in two ways, one sequence of steps**: `incognito-sql guide` prints the steps for
  an agent in a harness, `incognito-sql setup` walks the same steps in the terminal with
  arrow keys (numbers where the console cannot draw them), and `incognito-sql secret`
  takes a password typed outside the chat.
- **`incognito-sql skill <client>`** gives the agent of Claude Code, Codex or OpenCode a
  skill that says how to start the setup: run `guide` of this exact version and walk the
  human through it, never asking for a secret in the chat. Asked to connect a database
  through incognito-sql, the agent then knows where to begin. It is written after a yes,
  or with `--yes`; a skill already there with other text is replaced only after that yes.
- **The incognito-sql plugin for Claude Code and Codex**: the same skill, installed once
  from the marketplace `khodossss/incognito-sql` (`claude plugin install incognito-sql@incognito-sql`,
  `codex plugin add incognito-sql@incognito-sql`). It carries no server: the agent sets
  up the server per project through `guide`.
- **Refusals tell the agent what to do next.** A refusal carries `retry` (`rewrite`,
  `ask_user` or `stop`) and a fixed `hint` per reason; neither names a value, a column or
  database text.
- **Row rules** in the declaration (`row_rules`): hide rows or cells by a condition on
  open columns, under every profile. A query that could fail on a hidden row is refused
  (`hidden_rows`).
- **`incognito-sql try --config <file> "<sql>"`**: the verdict on a query, the base
  columns it reads and its output columns, without running it.
- **`incognito-sql assess`**: judges what the model can learn about each column on your own
  database and protection profile, and how long the literal budget makes a series of
  probes wait.
- **`incognito-sql report`**: a per-column report for a data protection officer: what the
  model may learn of each column and what it asked.
- **`incognito-sql diff <old> <new>`**: what a new declaration lets the model see or link
  more (`WIDENED`) or less (`NARROWED`); with `--ci` it exits 1 on any widening.
- **`incognito-sql demo`** writes an invented shop database to try the server on, and
  **`incognito-sql connect <client>`** prints the MCP entry for Claude Code, Codex, Cursor
  or OpenCode (`--write` adds it to the client's settings file); the entry names the DSN's
  variable, never its value.
- **`incognito-sql audit verify`**: the audit log is a hash chain, and `verify` names its
  first break.
- Each audit line names the base columns the query read, refused or not.
- `limits.probe_budget` (default 100): probes of identifier values (`<`, `>`, `BETWEEN`,
  `<>`, `LIKE`, sort keys, `MIN` / `MAX`, `length()`) per window of the installation.
- `limits.query_rate` and `limits.query_window_s` (default 600 per 60 s): queries the
  installation answers per window, refused ones included.

### Changed

- A configuration error names the place of a bad value and never repeats the text typed
  there; a secret pasted into a command-line argument is refused and never echoed.

### Known gaps

- On Linux and macOS, `secret` and `env` keep a variable only in `--env-file`, and the
  setup steps of `guide` and `setup` do not pass one yet: there the closed case and the
  password step stop. Run those commands by hand with `--env-file`.

## [0.0.5a1] - 2026-11-03

A test build for hands-on checks in agent harnesses, installed only by its exact version
(`incognito-sql==0.0.5a1`). It holds everything of 0.1.0 except the skill and the plugin.

## [0.0.3] (not published)

### Added

- **Protection profiles** for identifier columns: `strict`, `balanced` and `permissive`,
  your own profiles under `protections`, and a profile per column under
  `column_protection`. A profile names the operations an identifier admits; none of them
  shows a value whole. `describe` tells the model which operations it may use.
- Under `permissive`: `length()` of an identifier, sorting by it, `MIN` / `MAX` of it (as a
  token), `<` `>` `BETWEEN`, `LIKE` and `<>` with a human literal. Each such literal spends
  the literal budget and is written to the audit log as `?`.
- `serve`, `service` and `check` warn when the profile in use admits more than `balanced`.
- Query forms accepted under every profile: `INTERSECT` and `EXCEPT`, a table alias
  repeated across their branches, a column outside `GROUP BY` when the whole non-null
  primary key of its table is grouped, `SUM` / `AVG` over a `CASE` of small non-negative
  integers, SQLite double-quoted strings, SQLite date functions and `instr` over open
  columns, catalog names with spaces, parentheses or hyphens.
- Under `permissive` only: window functions (never over an identifier), `SUM` / `AVG` over
  any expression, grouping by a primary key that can hold NULL.
- A cell of an open column that looks personal is masked as a link that shows the value to
  a signed-in human only; the first time a column is masked, a warning names it and the
  audit line lists it. `verified_open` lists columns checked by a human, whose values are
  not masked.
- `SECURITY.md`: how to report a way for a hidden value to reach the model.
- The package is licensed under Apache-2.0, and a release workflow publishes a tagged
  version to PyPI.
- The benchmark runs on sets we did not write (Spider, BIRD Mini-Dev, SecureSQL), takes
  more tools of the same kind, and judges every tool by levels of disclosure (a value
  whole, a piece of it, a fact about it) against what that tool claims.

### Changed

- **The default protection profile is `permissive`, which admits more than 0.0.2 did.**
  `strict` admits exactly what 0.0.2 admitted; set `protection: strict` or
  `protection: balanced` to keep the narrower behaviour.
- **`strict` now refuses some queries it used to answer**, closing what was left of the
  scan-order channel: `SUM` / `AVG` over float columns (`float_aggregate`); expressions
  that can fail on some rows inside `EXISTS`, `IN (SELECT ...)`, a scalar subquery or a
  `WITH` query (`fallible_subquery`); and, on MySQL and SQL Server, `GROUP BY`,
  `DISTINCT`, `MIN` / `MAX` and `UNION` over open text columns (`equal_spellings`).
  `strict` also prints a number one way whatever its type (`1.0` as `1`).
- The card sign-in lasts 8 hours by default (`session_ttl_s`).
- A query refused after the literal budget (a limit, a database error) has spent its
  literals; the README says so.
- `MIN` / `MAX` of an identifier counts as a place of its value under every profile, and a
  `RANGE` window frame with an offset over an identifier sort key is refused.

### Fixed

- The service (`incognito-sql service`) counted the literal budget of all its clients as
  one connection with no time window, so after `literal_budget` distinct literals it
  refused every new one for good, even after a restart. It now counts by the
  installation window only.
- Honest queries no longer refused: the query forms listed under Added, `CAST` of an open
  column, and a literal left of `IN` against an identifier, which now matches the value's
  spellings.

## [0.0.2] - 2026-10-31 (not published)

The strength of the protection is tested beyond the attack corpus.

### Added

- Differential fuzzing: random queries go through the server on all five DBMS, and any
  disagreement between the parser and the database is recorded.
- Red-team campaigns and honest questions through a real MCP client (Claude Code), run
  locally before a release.
- Mutation testing of the protective modules, weekly in CI.
- A demo database of invented data for those runs.

### Security

- A cell holding more candidate e-mails or card numbers than the detector examines is
  masked instead of passed.

## [0.0.1] - 2026-10-31 (not published)

The first version: safe to run on your own machine.

### Added

- An MCP server with two read-only tools: `query` runs one SQL `SELECT`, `describe` names
  the DBMS and lists the usable tables and columns with their classes, the number of
  hidden columns, and each table of people's `person_key`.
- A YAML declaration of every column: `identifier`, `quasi`, `free_text`, `secret` or
  `open`; a column it does not list is hidden. `entities` names the tables whose rows are
  people.
- Query checks: parser limits, an allowlist of syntax nodes, column lineage through
  aliases, subqueries and set operations, and a default-deny policy for identifier
  columns; system catalogs, `EXPLAIN` and several statements are refused.
- Only SQL regenerated from the checked tree runs, with literals and tokens as bind
  parameters, on a read-only session where the DBMS has one; a refusal or a database error
  reaches the model as a reason from a fixed list, never with a bound value.
- Tokens: each identifier value becomes a random `tk_...` token shared by its spellings,
  living 24 hours by default, kept in an encrypted store whose key lives in the OS
  keyring or in `INCOGNITO_SQL_KEY`. Labels mode (`web_enabled: false`) gives labels local
  to one answer instead.
- Local web cards that show a value or a person to a signed-in human, with a one-time
  sign-in link (`login`) and `web` to serve them alone.
- Output shaping: rows shuffled unless the query has `ORDER BY`, ties in random order,
  computed floats rounded, and cells of open columns that look personal masked.
- A literal budget: distinct human literals compared with identifiers, per connection and
  per window of the installation.
- An audit log with literals replaced by tokens; result rows are never logged.
- `init` writes a declaration scaffold with every column hidden and lists columns that
  look personal.
- PostgreSQL, MySQL, SQL Server, SQLite and DuckDB, with a statement time limit on each.
- The closed installation profile: `incognito-sql service` runs as its own OS user and
  serves MCP over HTTP on `127.0.0.1` behind a token; `--env-file`; `check` tells which
  profile an agent's account is in. [docs/deployment.md](docs/deployment.md) sets it up.
- A leakage benchmark: an attack corpus, an oracle that shares no code with the server,
  and other tools of the same kind on the same attacks.
