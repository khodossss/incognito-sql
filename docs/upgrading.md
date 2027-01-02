# Upgrading

## From 0.2.1 to 0.2.2

**What changes: the MCP SDK comes with the package**, so the server starts without the extra
`[mcp]`. What the model may ask and what it gets stay as they were. So do your declaration,
the databases you allowed, the tokens and the audit log.

| Installed as | Do this |
|---|---|
| plugin, Claude Code | `claude plugin marketplace update incognito-sql`, then `claude plugin update incognito-sql@incognito-sql` |
| plugin, Codex | `codex plugin marketplace upgrade incognito-sql` |
| an entry printed by `connect`, or taken from a catalog | if it names the version, replace `0.2.1` with `0.2.2` in it. `[mcp]` may stay. If it names none, `uvx` takes 0.2.2 by itself within ten minutes |
| `uv tool install` | install it again: `uv tool install "incognito-sql==0.2.2"`, or with your drivers, all in one line: `"incognito-sql[postgres,mysql]==0.2.2"`. Until then an entry with no version keeps starting the installed 0.2.1 |
| `pip` | `pip install --upgrade "incognito-sql[postgres]"` with your own driver. `[mcp,postgres]` works too |
| the service (closed installation) | upgrade the package in the service's environment, then restart the service |

Restart the client.

**With the plugin and a database other than SQLite**, install the driver again after the update:
ask for `setup_status`, run the `uv tool install` line it shows, and restart the client.

**If you install with `pip` beside other packages** that need `mcp` 1.x, use an environment of its
own: incognito-sql needs `mcp` 2.3 or newer, and `pip` would replace the older one.

## From 0.2.0 to 0.2.1

**What changes, 1: you allow each database once.** Until you do, the plugin answers that the
database is not allowed, and `serve` and `service` do not start. Up to 0.2.0 an agent that
edited the declaration could name another database, and the server opened it. The demo needs
nothing.

| You use | Run once, in your own terminal |
|---|---|
| the plugin | the command `setup_status` shows: `incognito-sql allow SHOP_DSN --project <folder>` |
| `serve` | `incognito-sql allow SHOP_DSN --config <file>`, with `--env-file <file>` if the client's entry has it |
| the closed installation | as the administrator, `incognito-sql allow SHOP_DSN --config shop.yaml --env-file secrets.env --service`, before the service starts |

**With the plugin and a database other than SQLite**, the driver is installed again after the
update: once you have allowed the database, ask for `setup_status` again, run the `uv tool install`
line it shows, and restart the client.

**If `connect` printed your client's entry**, the entry names the old version. Remove it, print a new
one with `uvx "incognito-sql==0.2.1" connect <client> --config <file>` (with `--env-file <file>`
if the old one had it), add it, allow the database, and restart the client.

**Read the address before you type `yes`.** If it is not the database you meant, answer no, and
look at `dsn_env` in the declaration and at `.incognito-sql/.env`: someone changed them.
`secret` with `--project` or `--config` sets a new variable and allows it in one step.

**Links the agent gave before the upgrade** may stop opening if the address of a SQLite or DuckDB
file is typed another way than the file's real place (other letter case, a link in the path). Ask
the question again: the new answer has new links.

**If your `--env-file` holds a driver's settings** (`PGSSLROOTCERT` and the like), move them into
the address, after `?`: the file now gives only the database's variable, the key and the token.

**If `allow` refuses the address**, write it anew: a database file with its whole path
(`sqlite:////data/shop.db`, `sqlite:///C:/data/shop.db`), one of the drivers that incognito-sql
installs, and after `?` only [parameters that can be
allowed](threat-model.md#which-database-the-server-opens).

**What changes, 2: the audit log keeps queries without their literals and aliases.** What the
model may ask of a database you allowed, and what it gets, stays as it was. Nothing to do,
unless one of these is yours:

| You | Do this |
|---|---|
| have a script that reads literals out of `sql_tokenized` | set `audit_sql: full` in the declaration. The log is then personal data, and the server warns of it |
| want no SQL in the log | set `audit_sql: none` |
| keep a log from 0.2.0 or earlier | its lines stay as they are, names typed into queries among them: [what to do with it](threat-model.md#old-logs) |
| go back to 0.2.0 | remove `audit_sql` first: 0.2.0 does not start with a key it does not know |

## From 0.1.4 to 0.2.0

**What changes: the default protection profile is `balanced`, no longer `permissive`.** It
matters only if your declaration has no `protection:` line. The declaration's format, the
tokens, the value key and the audit log stay as they are.

| Your declaration | After the upgrade |
|---|---|
| has `protection:` | nothing changes |
| has a column in `column_protection`, but no `protection:` | the operations on that column stay; the query forms below are refused, they go by the database's profile |
| has no `protection:` | `balanced` applies; some queries that worked are now refused |

### Before you upgrade: write the profile down

Look for `protection:` in the declaration: `.incognito-sql/config.yaml` in the project if you
use the plugin, or the file you pass with `--config`. If the line is missing, add one:

```yaml
protection: balanced     # the new default; for real people's data
# protection: permissive # what 0.1.4 did; for your own or invented data
```

With the line in place the upgrade cannot change what the model may ask, and neither can
going back: 0.1.4 reads a declaration without the line as `permissive`, which is wider.

### Upgrade

| Installed as | Do this |
|---|---|
| plugin, Claude Code | `claude plugin marketplace update incognito-sql`, then `claude plugin update incognito-sql@incognito-sql` |
| plugin, Codex | `codex plugin marketplace upgrade incognito-sql` |
| an entry printed by `connect` | the entry names the version (`incognito-sql[...]==0.1.4`): run `connect` again and replace the entry |
| `pip` | `pip install --upgrade "incognito-sql[mcp,postgres]"` with your own extras |
| the service (closed installation) | upgrade the package in the service's environment, then restart the service |

Restart the client. Then ask the agent for `setup_status`, or run `incognito-sql check --config <file>`:
both name the profile in use. While the declaration names none, the agent is told so and can pass
it on to you.

**With the plugin and a database other than SQLite**, the driver is
installed again after that restart: the new version does not use the drivers of the old one. The
agent shows the line, for example `uv tool install "incognito-sql[mcp,postgres]==0.2.0"`, with
the drivers you had installed this way. Run it and restart the client once more:
[Database drivers](setup.md#database-drivers).

### If you run the closed installation

`check` now also looks at who can change the config, read the audit log or act as an
administrator. Run it again as the agent's account: an installation it called `closed` may now
be `convenient`, and it was so before, unseen. Each `fix:` line says what to close.

- The agent's account is in Administrators, `docker-users`, `sudo` or `docker`: give the agent
  an account that is not.
- `check` without `--config` no longer answers `closed`: at best `unknown` (exit code 2), as it
  never looked at the policy. Pass the config: `check --config <file>`.
- On Windows, a task registered with the default settings stops the service after 72 hours:
  [correct it](deployment.md#windows).

### If a query is refused now

| Refused under `balanced` | What to do |
|---|---|
| `LIKE`, `<`, `>`, `<>`, `ORDER BY`, `MIN` / `MAX`, `length()` on an identifier | find the row by the exact value, by a token or through open columns; or allow it for one column (below) |
| `SUM(total * 2)` and other `SUM` / `AVG` over an expression, open columns included | move the constant out: `SUM(total) * 2`. A product of two columns has no such form |
| window functions (`RANK`, `SUM(...) OVER`), open columns included | sort and limit for a top list; otherwise `permissive` |
| `GROUP BY` a primary key that can hold NULL, with other columns selected | add those columns to `GROUP BY` |

One column can get more than the rest of the database, and the others keep `balanced`:

```yaml
protection: balanced
column_protection:
  customers: {email: permissive}   # LIKE, sorting and length on this column only
```

Query forms (the second to fourth rows) go by the profile of the whole database, not of a
column. **Under `permissive` a series of allowed queries can rebuild a hidden value**; the
budgets slow it down and do not stop it. For real customers' data, prefer a refused query.

### Going back

First make sure the `protection:` line is there. Then:

| Installed as | Do this |
|---|---|
| plugin, Claude Code | the three `claude` lines below |
| plugin, Codex | the three `codex` lines below |
| an entry printed by `connect` | put `==0.1.4` back in place of `==0.2.0` in the entry |
| `pip`, the service | `pip install "incognito-sql[mcp,postgres]==0.1.4"` with your own extras, in the same environment; restart the service |

The plugin comes from the repository's `main`, which holds the newest version, so an older one is
taken by its tag. The marketplace has to be removed first: adding it again over the present one
is refused.

```sh
# Claude Code
claude plugin marketplace remove incognito-sql
claude plugin marketplace add khodossss/incognito-sql@v0.1.4
claude plugin install incognito-sql@incognito-sql
# Codex
codex plugin marketplace remove incognito-sql
codex plugin marketplace add khodossss/incognito-sql@v0.1.4
codex plugin add incognito-sql@incognito-sql
```

Restart the client; `claude plugin list` or `codex plugin list` shows 0.1.4. Your project's
`.incognito-sql/` folder is not touched. In 0.1.4 the first start may again run out of the
client's time; downloading it beforehand helps:
`uvx --python ">=3.12" --from "incognito-sql[mcp]==0.1.4" incognito-sql --help`. A database driver
is installed again for that version: `uv tool install "incognito-sql[mcp,postgres]==0.1.4"`.

The plugin now stays at 0.1.4 and takes no updates. To return to the newest version, run the same
lines without `@v0.1.4`.

Tokens issued by either version work in the other. If you run `setup` again on 0.1.4, choose the
profile yourself: that version offers `permissive` there whatever the declaration says.
