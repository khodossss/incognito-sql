---
name: incognito-sql
description: Set up and use incognito-sql, the MCP server that gives an agent access to a database. Columns declared personal come back as tokens or stay hidden; open columns are returned as they are. Use when the user asks to connect a database through incognito-sql, to try its demo, to query such a database, to hide personal data from the agent while it writes SQL, or to change what incognito-sql hides.
---

# incognito-sql in this project

This plugin runs the incognito-sql server in every project. Its tools do the setup:
`setup_status`, `create_demo`, `draft_declaration`, `open_cards`, then `describe` and
`query`. Nothing is installed or run in a terminal, except the human's own word on which
database this project may open, the password with it, and a database driver: only SQLite
works without one. If a tool says a driver is missing, give the human the command it names,
whole, and do not run it yourself. After it the client is restarted; so it is after any
other step whose answer says so.

1. Call `setup_status` first, and again after every step. It says what is set up and the
   next step; follow it.
2. The demo: `create_demo`, then `describe` and `query` (ask who spent the most).
3. The human's own database. Tell them first, about incognito-sql: "An agent that can
   run commands or read files as your OS user can go around it." In a file (SQLite,
   DuckDB): `draft_declaration` with `dialect` and `database_file`. On a server: ask the
   dialect and a variable name such as SHOP_DSN; the human runs, in their own terminal, the
   `secret` command `setup_status` prints; then `draft_declaration` with `dialect` and
   `dsn_env`. Name only the database the human asked for. `not_allowed` means they have not
   allowed it yet: give them the command from `next`, whole, and never run it yourself.
4. Go through the draft with the human, column by column. Each column gets a class:
   `identifier` (you get a token, the human the value on a card), `open` (both the
   value), `open_quasi` (both the value; may identify in combination), `closed` (you
   nothing, the human the value on a card), `closed_hidden` (nobody). Ask, too, which
   table holds people and its key (`entities: [{table: <table>, pk: <key>}]`), and the
   protection profile: `strict` for
   health, finance or strict audit, `balanced` for a CRM or orders, `permissive` for own
   or test data. Write all of it into `.incognito-sql/config.yaml`; then `setup_status`.
5. Query only through `describe` and `query`. Never open the database file or
   `.incognito-sql/.env`, never connect with a driver or a script of your own.
6. If a tool call or a command is refused or blocked, stop and tell the human what was
   refused and what they can allow. Never work around it.
7. Once the setup is ready, and whenever `setup_status` says `human_sees_more`, tell the
   human they can see the real values on the card page and offer to sign them in; on
   their yes, call `open_cards`: it signs them in on their own browser.
8. Other people's personal data is the closed setup, a service under another OS user,
   which this server does not run: its steps are `uvx "incognito-sql==0.2.2" guide --case closed`.

Rule: never ask the human, in the chat, for a password, a DSN that holds one, a key, a token or any value from the database. A step that needs a secret is the human's: they run `incognito-sql secret` in their own terminal, and you learn only the variable's name.
