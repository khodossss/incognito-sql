# Contributing

Thank you for looking into Incognito SQL. Bug reports, refused queries that should work, and documentation fixes are welcome.

**Found a way for a hidden value to reach the model?** Do not open an issue. Report it privately: [SECURITY.md](https://github.com/khodossss/incognito-sql/blob/main/SECURITY.md).

## Report a problem

Open an [issue](https://github.com/khodossss/incognito-sql/issues) with:

- the version (`pip show incognito-sql`, or the version of the plugin), the database and the client;
- the profile and the part of the declaration that matters;
- the SQL, and the answer or the error.

Use invented data only. Never paste real personal data, passwords or connection strings.

## Change the code

You need Python 3.12 or newer and [uv](https://docs.astral.sh/uv/getting-started/installation/).

```sh
git clone https://github.com/khodossss/incognito-sql
cd incognito-sql
uv sync
uv run poe gate
```

If you change the server instructions, a tool description or the launcher, first run `uv run python -m incognito_sql.setup.plugin`: it rewrites the files of the plugin, and `gate` fails without it.

`gate` runs the linter, the format check, the type check and the tests. The integration tests also need Docker.

- For a larger change, open an issue first.
- A change of what is allowed or refused needs a test, best as a case in `bench/corpus`.
- This repository is exported from a private one. An accepted change is carried over there and appears in the commit of the next release, not as a merge of your branch.

By contributing you agree that your work is licensed under [Apache-2.0](https://github.com/khodossss/incognito-sql/blob/main/LICENSE).
