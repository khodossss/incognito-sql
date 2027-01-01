# Security policy

incognito-sql keeps personal values away from an LLM agent. A way around that is a
vulnerability, and we want to hear about it before anyone else does.

Incognito SQL has not been independently audited.

## What counts

- Any path by which a value of an identifier, secret, free-text or undeclared column
  reaches the model: an answer, an error, the tool listing, `describe`, timing beyond what
  the threat model (`docs/threat-model.md`) names, or anything else the model can read.
- A masked open cell whose value reaches the model.
- The card web showing a value without a session, or to a host other than `127.0.0.1`.
- A token store or audit log readable or writable by a user it was not created for.

The limits listed under "What it does not protect against" in
[docs/threat-model.md](docs/threat-model.md) are known. A new
way to exploit one of them more than it says is in scope.

## The audit log is sensitive

By default the audit log keeps queries without the values typed into them. With
`audit_sql: full`, it keeps most of them as typed, in plain text; so did every version before
0.2.1, and an update does not change the lines already written. **Treat the log as sensitive
data either way**, and never attach it to a report or an issue.
[Where it is, who can read it, and what to do with old logs](docs/threat-model.md#where-the-log-is-and-who-can-read-it).

That a log written before 0.2.1 or under `full` holds such text is known and is not a vulnerability by itself. The log being
readable by a user it was not created for is one, and so is a value from a protected column
that nobody typed.

## How to report

E-mail **khodossss@gmail.com** with the subject `incognito-sql security`, or use GitHub's
private vulnerability reporting on this repository. Please do not open a public issue.

Include the version (`pip show incognito-sql`, or the commit), the DBMS, the relevant part
of the field declaration, and the SQL or steps that show the value. Invented data only,
please: never send real personal data.

## Credit and versions

Only the latest release is fixed. You are credited in the release notes unless you ask
otherwise.
