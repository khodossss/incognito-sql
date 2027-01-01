# Checklist: a closed installation for sensitive data

For whoever installs incognito-sql over other people's personal data, after the steps of
[The closed profile](deployment.md#the-closed-profile). Each item is a command and the
answer it must give. One wrong answer means the installation is not closed: fix it before
the agent gets the address.

`incognito-sql check` covers the first three rows of section 1 and the groups of the last. It
does **not** look at the program files, `sudo` rules given without a group, the database
login's rights or what you declared open: those are the items below. Its `profile: closed` is
one item of this list, not the outcome of it
([what it does not mean](deployment.md#what-closed-does-not-mean)).

Paths follow [deployment.md](deployment.md): `/srv/incognito`, `/opt/incognito-sql`, the
account `incognito`. "As the agent" means in a shell of the account your MCP client runs as;
"as the service" means `sudo -u incognito sh -c 'cd /srv/incognito && ...'`, or an
administrator's PowerShell in `C:\incognito`. The Linux items marked ✓ run in the test suite
(`tests/integration/test_closed_profile.py`); the Windows column has not been tested end to
end.

## 1. The agent's account is not the service's

| Check, as the agent | Linux | Windows (PowerShell) | Must answer |
|---|---|---|---|
| The probes ✓ | `incognito-sql check --config /srv/incognito/shop.yaml --env-file /srv/incognito/secrets.env --database <file, for SQLite or DuckDB>` | the same, with `C:\incognito\...` | `profile: closed`, exit code 0 |
| The folder: config, key, tokens, audit log, database file ✓ | `ls /srv/incognito` | `Get-ChildItem C:\incognito` | permission denied |
| The policy cannot be rewritten ✓ | `test -w /srv/incognito/shop.yaml; echo $?` | `check`, the line `write access to the config` | `1`; `closed` |
| The program cannot be replaced | `find /opt/incognito-sql -writable ! -type l` | `icacls C:\incognito` as an administrator | nothing; only the service, Administrators and SYSTEM |
| Nor the Python under it | `test -w "$(dirname "$(readlink -f /opt/incognito-sql/bin/python)")"; echo $?` | as an administrator, `home` in `C:\incognito\venv\pyvenv.cfg` | `1`; a folder under `C:\Program Files`, never under a user's `AppData` |
| The account cannot become another | `sudo -n true`; `id` | `whoami /groups` | refused, and no `sudo`, `wheel` or `docker` group; no `BUILTIN\Administrators`, no `docker-users` |

A human who works under the same account as the agent has the agent's rights, and the agent
has theirs. If you administer the service from that account through `sudo` or UAC, an agent
can wait for your password there: administer from another account.

## 2. Who may change the policy

- [ ] The config names its profile: `grep '^protection:' shop.yaml`. A config that names none
      follows the release's default, which has changed once already.
- [ ] Health, finance and regulated data: `protection: strict`. Otherwise `balanced`, with
      `strict` in `column_protection` for the worst columns (passport, phone). Not
      `permissive`: there a series of queries can rebuild a value.
- [ ] Query forms (window functions, sums over expressions) follow the database's
      `protection`, not `column_protection`.
- [ ] If nobody needs to search by a name they type, `limits: {literal_budget: 0}`: under
      any profile a model can otherwise test whether a value it guessed exists, 20 distinct
      ones an hour. Matters most where values are few: a document type, a short code.
- [ ] No budget is `unlimited`: the service's start-up lines and `check` warn of it.
- [ ] A change of the config is the administrator's: the agent may propose the text; a human
      reads `incognito-sql diff shop.yaml proposed.yaml --ci`, whose exit code is 1 if
      anything is `WIDENED`. The service reads the config when it starts: restart it, and
      read its first lines.
- [ ] An upgrade: read the changelog for the default profile and run `diff` and section 1
      again. `diff` compares two files, not two releases.

## 3. Keys and logins

- [ ] The DSN's password, `INCOGNITO_SQL_KEY` and `INCOGNITO_SQL_MCP_TOKEN` are in the secrets
      file only: not in the config, the client's settings, a repository, or a chat.
- [ ] The key and the token were generated for this installation, not copied from a trial or
      the plugin. An old password the agent's account once knew has been changed.
- [ ] The database login only reads, and only the declared tables. As the service's login,
      `UPDATE` of a declared table and `SELECT` from an undeclared one are both refused by
      the database itself ([SQL](threat-model.md#the-database-login-is-the-real-guard)).
- [ ] The address `incognito-sql allow ... --service` showed was the one you meant, and the agent
      cannot write `shop.allowed.json` or the folder it lies in.
- [ ] Backups of the service's folder are locked like the folder. The key and the token store
      together give the real values.
- [ ] You know what a lost key costs: tokens and card links already issued stop working, and
      the audit chain written with it can no longer be verified.

## 4. Cards

The cards show real values: whoever has a session sees what the model does not.

- [ ] Without a session, `curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8765/`
      answers `401`.
- [ ] As the agent, `incognito-sql login --config /srv/incognito/shop.yaml --env-file
      /srv/incognito/secrets.env --print` fails ✓.
- [ ] The browser the cards are opened in belongs to an OS account the agent does not run
      as, and no agent drives it. Otherwise the agent can copy its session cookie.
- [ ] The sign-in link goes to one named person, never through the chat with the agent.
- [ ] `session_ttl_s` fits the work (8 hours by default). Nobody needs cards?
      `web_enabled: false`.

## 5. The audit log

- [ ] As the agent, `cat /srv/incognito/shop.audit.jsonl` is refused ✓.
- [ ] As the service, `incognito-sql audit verify --config shop.yaml --env-file secrets.env`
      exits 0. Repeat on a schedule: it finds a line edited or removed by anyone without the
      key.
- [ ] `shop.yaml` has no `audit_sql: full`: `incognito-sql check --config shop.yaml` warns of
      it. By default the log keeps a query without its literals and aliases; under `full` a
      name put in `WHERE city = '...'` stands there in clear.
- [ ] **Treat a log begun before 0.2.1 as personal data:** it holds such literals as typed, and
      [one kind of refused query](threat-model.md#audit-log) for identifiers too.
- [ ] Someone is named who reads it, and for how long it is kept. The server neither rotates
      nor deletes it. Archive the log with the service stopped, and verify it first.
- [ ] A line does not name the profile it was judged under, and `report` shows today's
      profile for its whole period: keep each version of the config with its dates.

## 6. Personal data in open columns

The profile protects identifier columns. An open column reaches the model as it is.

- [ ] Every free-text column (notes, comments, addresses, file names, JSON) is `closed` or not
      listed.
- [ ] As the service, `incognito-sql init --dsn-env SHOP_DSN --dialect <dialect> --out shop.yaml
      --env-file secrets.env` leaves the file as it is and prints `contradictions: 0`, or a
      human has settled each one. It samples: it can miss what is rare.
- [ ] Open columns that single out a person together (birth date, postcode, city, position)
      are `closed` or `identifier`, at least one of them. The server does not coarsen or
      count groups.
- [ ] External ids and URLs that lead to a person elsewhere are not `open`.
- [ ] Views are declared as carefully as tables; rows that must not be seen have
      [row rules](configuration.md#row-rules).
- [ ] After the first week, `incognito-sql report --config shop.yaml` shows which open columns had
      cells masked as looking personal. Each is a column to reclassify: the mask is a net,
      not a rule.

## 7. The MCP client is not trusted

- [ ] Everyone who decides on this has read that whatever the server answers goes to the
      client, its model's provider and its transcripts: open values, tokens, counts. So does
      a name a human types into the chat. The server cannot take it back.
- [ ] The agent has no other way to the same data: no second MCP server, no database tool, no
      dump, replica, export or log with the same rows.
- [ ] Without the token the service answers `401` ✓; with it, only `query` and `describe`. The
      token names the installation, not a person: all who hold it share one budget and one
      line of audit. Different people or rights need different services.
- [ ] The service listens on `127.0.0.1` and stays there. Its HTTP is not encrypted: do not
      publish the port through a proxy or a tunnel.

## 8. Proof on your own data

- [ ] As the service, on a replica if you have one: `incognito-sql assess --config shop.yaml
      --env-file secrets.env --fail-on breaks` exits 0.
- [ ] It measures the channels it knows and proves no absence of others. incognito-sql has not
      been audited: for regulated data, have the installation reviewed.

Record who checked, when, the version (`pip show incognito-sql`) and the hash of the config.
Go through the list again after an upgrade, a change of the config, a new column in the
database, or a new tool for the agent.
