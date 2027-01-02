# Incognito SQL and other tools

Checked on January 1, 2027 against Incognito SQL 0.2.1, from docs and code. We did not run the other tools, and we make Incognito SQL.

✓ yes · — no · **Opt-in:** off until you turn it on · **Partly:** with limits · **Not found:** we looked and found nothing · **Not checked:** we did not look

**What sets Incognito SQL apart:** a column you did not list stays closed, the agent can still filter, join and group by stable tokens, and you open the real value in your browser. Among the 24 other tools here, we found none that does all three by default.

## Next to warehouse-mcp, the closest by design

Both check the query first and give the agent tokens it can work with. They differ in what you can do around that.

|  | Incognito SQL | [ware&shy;house-mcp](https://github.com/tantn89/warehouse-mcp) |
|---|---|---|
| Databases | **Postgre&shy;SQL, MySQL, SQL Server, SQLite, DuckDB** | [Postgre&shy;SQL, DuckDB, BigQuery, Snow&shy;flake](https://github.com/tantn89/warehouse-mcp/blob/2344ccbd7749c753b0c6502506580569d5236c67/README.md#L5) |
| Join, group and filter by tokens | **✓** | [✓](https://github.com/tantn89/warehouse-mcp/blob/2344ccbd7749c753b0c6502506580569d5236c67/README.md#L91) |
| Ask about a person by a real name | **✓ up to 20 a session. A guess can be tested too** | [Finds nothing, and neither does a guess](https://github.com/tantn89/warehouse-mcp/blob/2344ccbd7749c753b0c6502506580569d5236c67/README.md#L92) |
| `Ann Lee` and `ann lee` | **One token** | [Two tokens](https://github.com/tantn89/warehouse-mcp/blob/2344ccbd7749c753b0c6502506580569d5236c67/src/warehouse_mcp/sql_guard.py#L149) |
| See a real value | **You open one in your browser** | [A cleared role gets them in its answers](https://github.com/tantn89/warehouse-mcp/blob/2344ccbd7749c753b0c6502506580569d5236c67/README.md#L163) |
| Mark the personal columns | **Your agent drafts, you decide** | [You write them in a YAML file](https://github.com/tantn89/warehouse-mcp/blob/2344ccbd7749c753b0c6502506580569d5236c67/docs/system-architecture.md#L44) |
| A token lasts | **24 hours by default** | [Until a restart, or as long as your salt](https://github.com/tantn89/warehouse-mcp/blob/2344ccbd7749c753b0c6502506580569d5236c67/src/warehouse_mcp/service.py#L79) |
| Rules for each role | **— one set for a server** | [✓ with its own rows](https://github.com/tantn89/warehouse-mcp/blob/2344ccbd7749c753b0c6502506580569d5236c67/README.md#L163) |
| Ready-made metrics | **—** | [✓](https://github.com/tantn89/warehouse-mcp/blob/2344ccbd7749c753b0c6502506580569d5236c67/README.md#L117) |
| Runs on your computer | **✓** | [✓](https://github.com/tantn89/warehouse-mcp/blob/2344ccbd7749c753b0c6502506580569d5236c67/README.md#L51) |

**Choose Incognito SQL** for MySQL, SQL Server or SQLite, for questions about a named person, and to look up one value at a time. **Choose warehouse-mcp** for BigQuery or Snowflake, for roles with different rows, and for shared metrics.

## Three approaches

| Approach | Tools |
|---|---|
| **Checks the query first.** Personal columns are replaced or refused before the database runs it | **Incognito SQL**, [dbmcp](https://github.com/haymon-ai/dbmcp), [pgveil](https://github.com/duhanguler/pgveil), [pii-safe-db-mcp](https://github.com/aqibsidd/pii-safe-db-mcp), [pseudo&shy;gate](https://github.com/zichengalexzhao/pseudogate), [querywise](https://github.com/rohitgollarahalli/querywise), [sanitized-db-mcp](https://github.com/evvy-bio/sanitized-db-mcp), [sql-safe-mcp](https://github.com/proprock/sql-safe-mcp), [ware&shy;house-mcp](https://github.com/tantn89/warehouse-mcp) |
| **Checks some uses, then masks the rows.** Part of the protection comes before the query, part after | [data&shy;charter](https://github.com/datacharter/datacharter), [dbridge-mcp](https://github.com/ugurcl/dbridge-mcp), [keeper](https://github.com/mtch3n/keeper), [locksql](https://github.com/DavidGodefroid/locksql), [lokra](https://github.com/lokrahq/lokra), [safedb-mcp](https://github.com/narekmalk/safedb-mcp) |
| **Masks the answer.** The query runs on real values, then personal ones are replaced | [db-mcp-server](https://github.com/FreePeak/db-mcp-server), [dbveil](https://github.com/mathu97/dbveil), [gate](https://github.com/GaaraZhu/gate), [JanuScope](https://github.com/giancarloerra/JanuScope), [mcp-db-results-anonymizer](https://github.com/dnjfr/mcp-db-results-anonymizer), [mcp-server-conceal](https://github.com/gbrigandi/mcp-server-conceal), [mysh](https://github.com/atani/mysh), [ProdMask](https://github.com/ProdMask/ProdMask), [vault-sql-analyst-mcp](https://github.com/FreeholdLabs/vault-sql-analyst-mcp), [veil](https://github.com/lemonadesaltbagel/veil) |

## How it protects

|  | Checked before it runs | Column you did not list |
|---|---|---|
| **Incognito SQL** | **✓ traced to its columns** | **Closed** |
| [dbmcp](https://github.com/haymon-ai/dbmcp) | [Listed columns only](https://github.com/haymon-ai/dbmcp/blob/34a360a17fc9de1bf7a17ec2b24db2c30b040142/docs/content/docs/privacy/rules.mdx#L8) | [By pattern](https://github.com/haymon-ai/dbmcp/blob/34a360a17fc9de1bf7a17ec2b24db2c30b040142/docs/content/docs/privacy/rules.mdx#L10) |
| [pgveil](https://github.com/duhanguler/pgveil) | [✓](https://github.com/duhanguler/pgveil/blob/16e293f4fd8177ca61b997476f907703bb06edef/README.md#L37) | [By pattern](https://github.com/duhanguler/pgveil/blob/16e293f4fd8177ca61b997476f907703bb06edef/README.md#L275) |
| [pii-safe-db-mcp](https://github.com/aqibsidd/pii-safe-db-mcp) | [✓](https://github.com/aqibsidd/pii-safe-db-mcp/blob/e9e4ce9d40a604e06f333ed93065d057f59c30bd/README.md#L29) | [By name and pattern](https://github.com/aqibsidd/pii-safe-db-mcp/blob/e9e4ce9d40a604e06f333ed93065d057f59c30bd/README.md#L198) |
| [pseudo&shy;gate](https://github.com/zichengalexzhao/pseudogate) | [✓](https://github.com/zichengalexzhao/pseudogate/blob/6a3d6a8b618eb75ade830cb1b0a3f31be1a84839/README.md#L46) | [Guessed, can be missed; strict mode covers text](https://github.com/zichengalexzhao/pseudogate/blob/6a3d6a8b618eb75ade830cb1b0a3f31be1a84839/README.md#L50) |
| [querywise](https://github.com/rohitgollarahalli/querywise) | [Listed columns only](https://github.com/rohitgollarahalli/querywise/blob/79d4a920d0c06a730322dfae5bd4f2b08b1b5f2b/README.md#L249) | [Shown](https://github.com/rohitgollarahalli/querywise/blob/79d4a920d0c06a730322dfae5bd4f2b08b1b5f2b/README.md#L336) |
| [sanitized-db-mcp](https://github.com/evvy-bio/sanitized-db-mcp) | [✓](https://github.com/evvy-bio/sanitized-db-mcp/blob/84046a5cba59bb3316c0f1c347880c722a6bd618/README.md#L7) | [Hidden](https://github.com/evvy-bio/sanitized-db-mcp/blob/84046a5cba59bb3316c0f1c347880c722a6bd618/README.md#L170) |
| [sql-safe-mcp](https://github.com/proprock/sql-safe-mcp) | [✓](https://github.com/proprock/sql-safe-mcp/blob/bcd4927c5a99e8901d95769b0a6ad208667da22e/README.md#L232) | [Hidden, opt-in](https://github.com/proprock/sql-safe-mcp/blob/bcd4927c5a99e8901d95769b0a6ad208667da22e/README.md#L243) |
| [ware&shy;house-mcp](https://github.com/tantn89/warehouse-mcp) | [✓](https://github.com/tantn89/warehouse-mcp/blob/2344ccbd7749c753b0c6502506580569d5236c67/src/warehouse_mcp/sql_guard.py#L10) | [Hidden](https://github.com/tantn89/warehouse-mcp/blob/2344ccbd7749c753b0c6502506580569d5236c67/README.md#L80) |
| [data&shy;charter](https://github.com/datacharter/datacharter) | [Partly](https://github.com/datacharter/datacharter/blob/a7cb14e538d86eb16ad639a9d0799e9206cabfcf/src/datacharter/agent/access_guard.py#L1) | [Hidden if found](https://github.com/datacharter/datacharter/blob/a7cb14e538d86eb16ad639a9d0799e9206cabfcf/docs/quickstart.md#L189) |
| [dbridge-mcp](https://github.com/ugurcl/dbridge-mcp) | [Hidden columns only](https://github.com/ugurcl/dbridge-mcp/blob/f2a877977c9f70c30a0fad47f1bb885fa48ad203/src/guard.ts#L69) | [Shown](https://github.com/ugurcl/dbridge-mcp/blob/f2a877977c9f70c30a0fad47f1bb885fa48ad203/src/guard.ts#L246) |
| [keeper](https://github.com/mtch3n/keeper) | [Partly](https://github.com/mtch3n/keeper/blob/eecda7167e5828efc5c7edebb32110b7c371bcf5/README.md#L3) | [By name and type](https://github.com/mtch3n/keeper/blob/eecda7167e5828efc5c7edebb32110b7c371bcf5/README.md#L72) |
| [locksql](https://github.com/DavidGodefroid/locksql) | [Partly](https://github.com/DavidGodefroid/locksql/blob/bbb5943039c60480e70b43a4ceb7d59c87055ae1/docs/pii-analysis.md#L10) | [By pattern](https://github.com/DavidGodefroid/locksql/blob/bbb5943039c60480e70b43a4ceb7d59c87055ae1/docs/safety.md#L70) |
| [lokra](https://github.com/lokrahq/lokra) | [Partly](https://github.com/lokrahq/lokra/blob/b94cad02d7c4cebeff16f0b9f5edf28f96185827/site/docs/masking.md#L120) | [By pattern](https://github.com/lokrahq/lokra/blob/b94cad02d7c4cebeff16f0b9f5edf28f96185827/site/docs/connect-database.md#L113) |
| [safedb-mcp](https://github.com/narekmalk/safedb-mcp) | [Partly](https://github.com/narekmalk/safedb-mcp/blob/dab5ab01b93f26586184fde3c00f41378318cf79/docs/security-model.md#L44) | [Shown](https://github.com/narekmalk/safedb-mcp/blob/dab5ab01b93f26586184fde3c00f41378318cf79/src/masking/mask.ts#L16) |
| [db-mcp-server](https://github.com/FreePeak/db-mcp-server) | [—](https://github.com/FreePeak/db-mcp-server/blob/bc2c8e272b453656fb5b124bb95dd4a2967d0b47/docs/governance.md#L350) | [By pattern](https://github.com/FreePeak/db-mcp-server/blob/bc2c8e272b453656fb5b124bb95dd4a2967d0b47/docs/governance.md#L334) |
| [dbveil](https://github.com/mathu97/dbveil) | [Writes and `SELECT *` only](https://github.com/mathu97/dbveil/blob/4c60bf2b0f70a031cb6ee75b185f3e4c0b085a27/veil/guard.py#L98) | [By pattern](https://github.com/mathu97/dbveil/blob/4c60bf2b0f70a031cb6ee75b185f3e4c0b085a27/README.md#L172) |
| [gate](https://github.com/GaaraZhu/gate) | [Opt-in](https://github.com/GaaraZhu/gate/blob/825330845f12d491675ba78679882fced29d2340/crates/gate/src/run.rs#L97) | [By pattern](https://github.com/GaaraZhu/gate/blob/825330845f12d491675ba78679882fced29d2340/docs/configuration.md#L13) |
| [JanuScope](https://github.com/giancarloerra/JanuScope) | [—](https://github.com/giancarloerra/JanuScope/blob/f140abd0363e754bfd4b9c7cfb2a5381c71d7839/docs/setup.md#L316) | [By pattern](https://github.com/giancarloerra/JanuScope/blob/f140abd0363e754bfd4b9c7cfb2a5381c71d7839/README.md#L853) |
| [mcp-db-results-anonymizer](https://github.com/dnjfr/mcp-db-results-anonymizer) | [Writes only](https://github.com/dnjfr/mcp-db-results-anonymizer/blob/6aa6ae33467d4a0b4deda544540ea7c645756eee/README.md#L56) | [By name and pattern](https://github.com/dnjfr/mcp-db-results-anonymizer/blob/6aa6ae33467d4a0b4deda544540ea7c645756eee/docs/DETECTION.md#L40) |
| [mcp-server-conceal](https://github.com/gbrigandi/mcp-server-conceal) | [—](https://github.com/gbrigandi/mcp-server-conceal/blob/d98466772c7d686ddeb979f3d130a07aa3a30090/crates/mcp-server-conceal-core/src/proxy.rs#L457) | [By pattern and a local model](https://github.com/gbrigandi/mcp-server-conceal/blob/d98466772c7d686ddeb979f3d130a07aa3a30090/crates/mcp-server-conceal-core/src/proxy.rs#L503) |
| [mysh](https://github.com/atani/mysh) | [—](https://github.com/atani/mysh/blob/bd9cee1f136b3a5446f3d53c0e7ecb1e69a36192/cmd/mcp.go#L324) | [E-mails and phones by pattern](https://github.com/atani/mysh/blob/bd9cee1f136b3a5446f3d53c0e7ecb1e69a36192/README.md#L387) |
| [ProdMask](https://github.com/ProdMask/ProdMask) | [Writes only](https://github.com/ProdMask/ProdMask/blob/b892554507fcb6c21b310112826f9448f07250c3/README.md#L183) | [By name and sampled values](https://github.com/ProdMask/ProdMask/blob/b892554507fcb6c21b310112826f9448f07250c3/docs/coding-agents.md#L5) |
| [vault-sql-analyst-mcp](https://github.com/FreeholdLabs/vault-sql-analyst-mcp) | [Writes only](https://github.com/FreeholdLabs/vault-sql-analyst-mcp/blob/8d7bd9ae664a6ce37601e7399cb0b0f4d151b968/vault_sql_mcp.py#L176) | [By pattern](https://github.com/FreeholdLabs/vault-sql-analyst-mcp/blob/8d7bd9ae664a6ce37601e7399cb0b0f4d151b968/README.md#L11) |
| [veil](https://github.com/lemonadesaltbagel/veil) | [—](https://github.com/lemonadesaltbagel/veil/blob/d4476c4975b118a1c8f1c15610f109f9455f793b/prototype/veil/mcpdb.py#L12) | [By pattern](https://github.com/lemonadesaltbagel/veil/blob/d4476c4975b118a1c8f1c15610f109f9455f793b/docs/DESIGN.md#L60) |

## What the agent works with

|  | In place of a value | Filter by it |
|---|---|---|
| **Incognito SQL** | **Token, or a label in one answer** | **✓ by a token** |
| [dbmcp](https://github.com/haymon-ai/dbmcp) | [Keyed hash](https://github.com/haymon-ai/dbmcp/blob/34a360a17fc9de1bf7a17ec2b24db2c30b040142/docs/content/docs/privacy/redaction.mdx#L45) | [—](https://github.com/haymon-ai/dbmcp/blob/34a360a17fc9de1bf7a17ec2b24db2c30b040142/docs/content/docs/privacy/redaction.mdx#L24) |
| [pgveil](https://github.com/duhanguler/pgveil) | [Token or partial mask](https://github.com/duhanguler/pgveil/blob/16e293f4fd8177ca61b997476f907703bb06edef/README.md#L36) | [Not if pro&shy;tected](https://github.com/duhanguler/pgveil/blob/16e293f4fd8177ca61b997476f907703bb06edef/README.md#L62) |
| [pii-safe-db-mcp](https://github.com/aqibsidd/pii-safe-db-mcp) | [Token](https://github.com/aqibsidd/pii-safe-db-mcp/blob/e9e4ce9d40a604e06f333ed93065d057f59c30bd/README.md#L44) | Not found |
| [pseudo&shy;gate](https://github.com/zichengalexzhao/pseudogate) | [Token](https://github.com/zichengalexzhao/pseudogate/blob/6a3d6a8b618eb75ade830cb1b0a3f31be1a84839/README.md#L897) | [✓](https://github.com/zichengalexzhao/pseudogate/blob/6a3d6a8b618eb75ade830cb1b0a3f31be1a84839/README.md#L725) |
| [querywise](https://github.com/rohitgollarahalli/querywise) | [`***`, or a hash if you choose](https://github.com/rohitgollarahalli/querywise/blob/79d4a920d0c06a730322dfae5bd4f2b08b1b5f2b/README.md#L239) | [—](https://github.com/rohitgollarahalli/querywise/blob/79d4a920d0c06a730322dfae5bd4f2b08b1b5f2b/README.md#L250) |
| [sanitized-db-mcp](https://github.com/evvy-bio/sanitized-db-mcp) | [Fixed mark](https://github.com/evvy-bio/sanitized-db-mcp/blob/84046a5cba59bb3316c0f1c347880c722a6bd618/README.md#L172) | [—](https://github.com/evvy-bio/sanitized-db-mcp/blob/84046a5cba59bb3316c0f1c347880c722a6bd618/README.md#L288) |
| [sql-safe-mcp](https://github.com/proprock/sql-safe-mcp) | [Token](https://github.com/proprock/sql-safe-mcp/blob/bcd4927c5a99e8901d95769b0a6ad208667da22e/docs/security-model.md#L19) | [✓](https://github.com/proprock/sql-safe-mcp/blob/bcd4927c5a99e8901d95769b0a6ad208667da22e/README.md#L34) |
| [ware&shy;house-mcp](https://github.com/tantn89/warehouse-mcp) | [Token](https://github.com/tantn89/warehouse-mcp/blob/2344ccbd7749c753b0c6502506580569d5236c67/src/warehouse_mcp/sql_guard.py#L149) | [✓](https://github.com/tantn89/warehouse-mcp/blob/2344ccbd7749c753b0c6502506580569d5236c67/docs/system-architecture.md#L35) |
| [data&shy;charter](https://github.com/datacharter/datacharter) | [`•••`](https://github.com/datacharter/datacharter/blob/a7cb14e538d86eb16ad639a9d0799e9206cabfcf/docs/security.md#L43) | [—](https://github.com/datacharter/datacharter/blob/a7cb14e538d86eb16ad639a9d0799e9206cabfcf/docs/security.md#L43) |
| [dbridge-mcp](https://github.com/ugurcl/dbridge-mcp) | [Column left out, or partial mask](https://github.com/ugurcl/dbridge-mcp/blob/f2a877977c9f70c30a0fad47f1bb885fa48ad203/src/guard.ts#L284) | [—](https://github.com/ugurcl/dbridge-mcp/blob/f2a877977c9f70c30a0fad47f1bb885fa48ad203/src/guard.ts#L284) |
| [keeper](https://github.com/mtch3n/keeper) | [Token](https://github.com/mtch3n/keeper/blob/eecda7167e5828efc5c7edebb32110b7c371bcf5/README.md#L64) | [In one session](https://github.com/mtch3n/keeper/blob/eecda7167e5828efc5c7edebb32110b7c371bcf5/plugin/skills/keeper/SKILL.md#L104) |
| [locksql](https://github.com/DavidGodefroid/locksql) | [Fixed mark](https://github.com/DavidGodefroid/locksql/blob/bbb5943039c60480e70b43a4ceb7d59c87055ae1/docs/usage.md#L139) | [—](https://github.com/DavidGodefroid/locksql/blob/bbb5943039c60480e70b43a4ceb7d59c87055ae1/docs/safety.md#L89) |
| [lokra](https://github.com/lokrahq/lokra) | [Fixed or partial mark, or a hash](https://github.com/lokrahq/lokra/blob/b94cad02d7c4cebeff16f0b9f5edf28f96185827/site/docs/masking.md#L77) | [—](https://github.com/lokrahq/lokra/blob/b94cad02d7c4cebeff16f0b9f5edf28f96185827/site/docs/masking.md#L200) |
| [safedb-mcp](https://github.com/narekmalk/safedb-mcp) | [Fixed or partial mark, or a hash](https://github.com/narekmalk/safedb-mcp/blob/dab5ab01b93f26586184fde3c00f41378318cf79/docs/configuration.md#L122) | [—](https://github.com/narekmalk/safedb-mcp/blob/dab5ab01b93f26586184fde3c00f41378318cf79/src/masking/mask.ts#L38) |
| [db-mcp-server](https://github.com/FreePeak/db-mcp-server) | [Fixed mark, such as `[EMAIL]`](https://github.com/FreePeak/db-mcp-server/blob/bc2c8e272b453656fb5b124bb95dd4a2967d0b47/internal/usecase/pii_mask.go#L63) | [—](https://github.com/FreePeak/db-mcp-server/blob/bc2c8e272b453656fb5b124bb95dd4a2967d0b47/internal/usecase/pii_mask.go#L63) |
| [dbveil](https://github.com/mathu97/dbveil) | [Fixed mark, or a hash](https://github.com/mathu97/dbveil/blob/4c60bf2b0f70a031cb6ee75b185f3e4c0b085a27/veil/redact/column_rules.py#L41) | [—](https://github.com/mathu97/dbveil/blob/4c60bf2b0f70a031cb6ee75b185f3e4c0b085a27/veil/pipeline.py#L61) |
| [gate](https://github.com/GaaraZhu/gate) | [Fixed mark, hash opt-in](https://github.com/GaaraZhu/gate/blob/825330845f12d491675ba78679882fced29d2340/docs/configuration.md#L171) | Not found |
| [JanuScope](https://github.com/giancarloerra/JanuScope) | [Fixed mark](https://github.com/giancarloerra/JanuScope/blob/f140abd0363e754bfd4b9c7cfb2a5381c71d7839/README.md#L1097) | [—](https://github.com/giancarloerra/JanuScope/blob/f140abd0363e754bfd4b9c7cfb2a5381c71d7839/README.md#L1097) |
| [mcp-db-results-anonymizer](https://github.com/dnjfr/mcp-db-results-anonymizer) | [Made-up value](https://github.com/dnjfr/mcp-db-results-anonymizer/blob/6aa6ae33467d4a0b4deda544540ea7c645756eee/README.md#L324) | [—](https://github.com/dnjfr/mcp-db-results-anonymizer/blob/6aa6ae33467d4a0b4deda544540ea7c645756eee/src/tools/query_sql.py#L184) |
| [mcp-server-conceal](https://github.com/gbrigandi/mcp-server-conceal) | [Made-up value](https://github.com/gbrigandi/mcp-server-conceal/blob/d98466772c7d686ddeb979f3d130a07aa3a30090/README.md#L20) | [—](https://github.com/gbrigandi/mcp-server-conceal/blob/d98466772c7d686ddeb979f3d130a07aa3a30090/crates/mcp-server-conceal-core/src/proxy.rs#L457) |
| [mysh](https://github.com/atani/mysh) | [First letter and `***`](https://github.com/atani/mysh/blob/bd9cee1f136b3a5446f3d53c0e7ecb1e69a36192/README.md#L395) | [—](https://github.com/atani/mysh/blob/bd9cee1f136b3a5446f3d53c0e7ecb1e69a36192/cmd/mcp.go#L63) |
| [ProdMask](https://github.com/ProdMask/ProdMask) | [Token](https://github.com/ProdMask/ProdMask/blob/b892554507fcb6c21b310112826f9448f07250c3/docs/coding-agents.md#L35) | Not found |
| [vault-sql-analyst-mcp](https://github.com/FreeholdLabs/vault-sql-analyst-mcp) | [Token](https://github.com/FreeholdLabs/vault-sql-analyst-mcp/blob/8d7bd9ae664a6ce37601e7399cb0b0f4d151b968/README.md#L11) | [—](https://github.com/FreeholdLabs/vault-sql-analyst-mcp/blob/8d7bd9ae664a6ce37601e7399cb0b0f4d151b968/vault_sql_mcp.py#L275) |
| [veil](https://github.com/lemonadesaltbagel/veil) | [Token](https://github.com/lemonadesaltbagel/veil/blob/d4476c4975b118a1c8f1c15610f109f9455f793b/docs/DESIGN.md#L35) | [✓](https://github.com/lemonadesaltbagel/veil/blob/d4476c4975b118a1c8f1c15610f109f9455f793b/README.md#L142) |

|  | Same token lasts | Group and join |
|---|---|---|
| **Incognito SQL** | **24 hours by default** | **✓** |
| [dbmcp](https://github.com/haymon-ai/dbmcp) | [As long as your key](https://github.com/haymon-ai/dbmcp/blob/34a360a17fc9de1bf7a17ec2b24db2c30b040142/docs/content/docs/privacy/redaction.mdx#L45) | [✓ except under a rule](https://github.com/haymon-ai/dbmcp/blob/34a360a17fc9de1bf7a17ec2b24db2c30b040142/docs/content/docs/privacy/rules.mdx#L183) |
| [pgveil](https://github.com/duhanguler/pgveil) | [Depends on the column](https://github.com/duhanguler/pgveil/blob/16e293f4fd8177ca61b997476f907703bb06edef/README.md#L36) | [Not if pro&shy;tected](https://github.com/duhanguler/pgveil/blob/16e293f4fd8177ca61b997476f907703bb06edef/docs/adr/ADR-005-pii-inference-and-native-mcp.md#L19) |
| [pii-safe-db-mcp](https://github.com/aqibsidd/pii-safe-db-mcp) | [Same value, same token](https://github.com/aqibsidd/pii-safe-db-mcp/blob/e9e4ce9d40a604e06f333ed93065d057f59c30bd/README.md#L44) | [By policy](https://github.com/aqibsidd/pii-safe-db-mcp/blob/e9e4ce9d40a604e06f333ed93065d057f59c30bd/README.md#L195) |
| [pseudo&shy;gate](https://github.com/zichengalexzhao/pseudogate) | [As long as your key](https://github.com/zichengalexzhao/pseudogate/blob/6a3d6a8b618eb75ade830cb1b0a3f31be1a84839/README.md#L897) | [✓](https://github.com/zichengalexzhao/pseudogate/blob/6a3d6a8b618eb75ade830cb1b0a3f31be1a84839/README.md#L724) |
| [querywise](https://github.com/rohitgollarahalli/querywise) | [As long as your key, hash only](https://github.com/rohitgollarahalli/querywise/blob/79d4a920d0c06a730322dfae5bd4f2b08b1b5f2b/README.md#L239) | [Join only](https://github.com/rohitgollarahalli/querywise/blob/79d4a920d0c06a730322dfae5bd4f2b08b1b5f2b/README.md#L247) |
| [sanitized-db-mcp](https://github.com/evvy-bio/sanitized-db-mcp) | [No tokens](https://github.com/evvy-bio/sanitized-db-mcp/blob/84046a5cba59bb3316c0f1c347880c722a6bd618/README.md#L172) | [—](https://github.com/evvy-bio/sanitized-db-mcp/blob/84046a5cba59bb3316c0f1c347880c722a6bd618/sanitized_db_mcp/sanitizer.py#L13) |
| [sql-safe-mcp](https://github.com/proprock/sql-safe-mcp) | [New one each time](https://github.com/proprock/sql-safe-mcp/blob/bcd4927c5a99e8901d95769b0a6ad208667da22e/docs/security-model.md#L19) | [—](https://github.com/proprock/sql-safe-mcp/blob/bcd4927c5a99e8901d95769b0a6ad208667da22e/docs/tools.md#L61) |
| [ware&shy;house-mcp](https://github.com/tantn89/warehouse-mcp) | [As long as your salt, or until a restart](https://github.com/tantn89/warehouse-mcp/blob/2344ccbd7749c753b0c6502506580569d5236c67/src/warehouse_mcp/service.py#L79) | [✓](https://github.com/tantn89/warehouse-mcp/blob/2344ccbd7749c753b0c6502506580569d5236c67/README.md#L91) |
| [data&shy;charter](https://github.com/datacharter/datacharter) | [No tokens](https://github.com/datacharter/datacharter/blob/a7cb14e538d86eb16ad639a9d0799e9206cabfcf/docs/security.md#L43) | [—](https://github.com/datacharter/datacharter/blob/a7cb14e538d86eb16ad639a9d0799e9206cabfcf/docs/agent.md#L149) |
| [dbridge-mcp](https://github.com/ugurcl/dbridge-mcp) | [No tokens](https://github.com/ugurcl/dbridge-mcp/blob/f2a877977c9f70c30a0fad47f1bb885fa48ad203/src/guard.ts#L284) | [Masked columns only](https://github.com/ugurcl/dbridge-mcp/blob/f2a877977c9f70c30a0fad47f1bb885fa48ad203/README.md#L265) |
| [keeper](https://github.com/mtch3n/keeper) | [One session](https://github.com/mtch3n/keeper/blob/eecda7167e5828efc5c7edebb32110b7c371bcf5/README.md#L64) | [✓](https://github.com/mtch3n/keeper/blob/eecda7167e5828efc5c7edebb32110b7c371bcf5/plugin/skills/keeper/SKILL.md#L79) |
| [locksql](https://github.com/DavidGodefroid/locksql) | [No tokens](https://github.com/DavidGodefroid/locksql/blob/bbb5943039c60480e70b43a4ceb7d59c87055ae1/docs/usage.md#L139) | [✓](https://github.com/DavidGodefroid/locksql/blob/bbb5943039c60480e70b43a4ceb7d59c87055ae1/docs/safety.md#L80) |
| [lokra](https://github.com/lokrahq/lokra) | [Does not change, hash only](https://github.com/lokrahq/lokra/blob/b94cad02d7c4cebeff16f0b9f5edf28f96185827/site/docs/masking.md#L84) | [✓](https://github.com/lokrahq/lokra/blob/b94cad02d7c4cebeff16f0b9f5edf28f96185827/site/docs/masking.md#L197) |
| [safedb-mcp](https://github.com/narekmalk/safedb-mcp) | [As long as your salt, hash only](https://github.com/narekmalk/safedb-mcp/blob/dab5ab01b93f26586184fde3c00f41378318cf79/docs/configuration.md#L122) | Not found |
| [db-mcp-server](https://github.com/FreePeak/db-mcp-server) | [No tokens](https://github.com/FreePeak/db-mcp-server/blob/bc2c8e272b453656fb5b124bb95dd4a2967d0b47/internal/usecase/pii_mask.go#L63) | [✓](https://github.com/FreePeak/db-mcp-server/blob/bc2c8e272b453656fb5b124bb95dd4a2967d0b47/docs/governance.md#L325) |
| [dbveil](https://github.com/mathu97/dbveil) | [As long as your salt, hash only](https://github.com/mathu97/dbveil/blob/4c60bf2b0f70a031cb6ee75b185f3e4c0b085a27/examples/veil.example.yaml#L43) | [✓](https://github.com/mathu97/dbveil/blob/4c60bf2b0f70a031cb6ee75b185f3e4c0b085a27/veil/pipeline.py#L68) |
| [gate](https://github.com/GaaraZhu/gate) | [Does not expire, hash only](https://github.com/GaaraZhu/gate/blob/825330845f12d491675ba78679882fced29d2340/docs/configuration.md#L171) | [✓](https://github.com/GaaraZhu/gate/blob/825330845f12d491675ba78679882fced29d2340/THREAT-MODEL.md#L15) |
| [JanuScope](https://github.com/giancarloerra/JanuScope) | [No tokens](https://github.com/giancarloerra/JanuScope/blob/f140abd0363e754bfd4b9c7cfb2a5381c71d7839/README.md#L1097) | [✓](https://github.com/giancarloerra/JanuScope/blob/f140abd0363e754bfd4b9c7cfb2a5381c71d7839/docs/setup.md#L316) |
| [mcp-db-results-anonymizer](https://github.com/dnjfr/mcp-db-results-anonymizer) | [One query, by its docs](https://github.com/dnjfr/mcp-db-results-anonymizer/blob/6aa6ae33467d4a0b4deda544540ea7c645756eee/docs/CONFIGURATION.md#L121) | [✓](https://github.com/dnjfr/mcp-db-results-anonymizer/blob/6aa6ae33467d4a0b4deda544540ea7c645756eee/README.md#L77) |
| [mcp-server-conceal](https://github.com/gbrigandi/mcp-server-conceal) | [One run by default](https://github.com/gbrigandi/mcp-server-conceal/blob/d98466772c7d686ddeb979f3d130a07aa3a30090/crates/mcp-server-conceal/src/main.rs#L120) | [The wrapped server decides](https://github.com/gbrigandi/mcp-server-conceal/blob/d98466772c7d686ddeb979f3d130a07aa3a30090/README.md#L3) |
| [mysh](https://github.com/atani/mysh) | [No tokens](https://github.com/atani/mysh/blob/bd9cee1f136b3a5446f3d53c0e7ecb1e69a36192/internal/mask/mask.go#L26) | [✓](https://github.com/atani/mysh/blob/bd9cee1f136b3a5446f3d53c0e7ecb1e69a36192/cmd/mcp.go#L308) |
| [ProdMask](https://github.com/ProdMask/ProdMask) | [Until a restart](https://github.com/ProdMask/ProdMask/blob/b892554507fcb6c21b310112826f9448f07250c3/docs/coding-agents.md#L35) | [✓](https://github.com/ProdMask/ProdMask/blob/b892554507fcb6c21b310112826f9448f07250c3/docs/coding-agents.md#L35) |
| [vault-sql-analyst-mcp](https://github.com/FreeholdLabs/vault-sql-analyst-mcp) | [Until a restart](https://github.com/FreeholdLabs/vault-sql-analyst-mcp/blob/8d7bd9ae664a6ce37601e7399cb0b0f4d151b968/vault_sql_mcp.py#L120) | [✓](https://github.com/FreeholdLabs/vault-sql-analyst-mcp/blob/8d7bd9ae664a6ce37601e7399cb0b0f4d151b968/vault_sql_mcp.py#L275) |
| [veil](https://github.com/lemonadesaltbagel/veil) | [Until you change the secret](https://github.com/lemonadesaltbagel/veil/blob/d4476c4975b118a1c8f1c15610f109f9455f793b/docs/DESIGN.md#L35) | [✓](https://github.com/lemonadesaltbagel/veil/blob/d4476c4975b118a1c8f1c15610f109f9455f793b/prototype/veil/mcpdb.py#L252) |

## What stays with you

|  | You see the real value | Test a typed guess |
|---|---|---|
| **Incognito SQL** | **In your browser, signed in** | **Up to 20 values a session by default** |
| [dbmcp](https://github.com/haymon-ai/dbmcp) | [—](https://github.com/haymon-ai/dbmcp/blob/34a360a17fc9de1bf7a17ec2b24db2c30b040142/docs/content/docs/privacy/redaction.mdx#L24) | [Refused under a rule](https://github.com/haymon-ai/dbmcp/blob/34a360a17fc9de1bf7a17ec2b24db2c30b040142/docs/content/docs/privacy/rules.mdx#L183) |
| [pgveil](https://github.com/duhanguler/pgveil) | Not found | [Refused if pro&shy;tected](https://github.com/duhanguler/pgveil/blob/16e293f4fd8177ca61b997476f907703bb06edef/README.md#L62) |
| [pii-safe-db-mcp](https://github.com/aqibsidd/pii-safe-db-mcp) | [Only with protection off](https://github.com/aqibsidd/pii-safe-db-mcp/blob/e9e4ce9d40a604e06f333ed93065d057f59c30bd/README.md#L123) | [Refused by policy](https://github.com/aqibsidd/pii-safe-db-mcp/blob/e9e4ce9d40a604e06f333ed93065d057f59c30bd/README.md#L193) |
| [pseudo&shy;gate](https://github.com/zichengalexzhao/pseudogate) | [In a terminal](https://github.com/zichengalexzhao/pseudogate/blob/6a3d6a8b618eb75ade830cb1b0a3f31be1a84839/README.md#L2326) | [Refused](https://github.com/zichengalexzhao/pseudogate/blob/6a3d6a8b618eb75ade830cb1b0a3f31be1a84839/README.md#L734) |
| [querywise](https://github.com/rohitgollarahalli/querywise) | [In its terminal app](https://github.com/rohitgollarahalli/querywise/blob/79d4a920d0c06a730322dfae5bd4f2b08b1b5f2b/README.md#L265) | [Refused by default](https://github.com/rohitgollarahalli/querywise/blob/79d4a920d0c06a730322dfae5bd4f2b08b1b5f2b/README.md#L227) |
| [sanitized-db-mcp](https://github.com/evvy-bio/sanitized-db-mcp) | Not found | [Refused](https://github.com/evvy-bio/sanitized-db-mcp/blob/84046a5cba59bb3316c0f1c347880c722a6bd618/README.md#L288) |
| [sql-safe-mcp](https://github.com/proprock/sql-safe-mcp) | Not found | [Refused](https://github.com/proprock/sql-safe-mcp/blob/bcd4927c5a99e8901d95769b0a6ad208667da22e/README.md#L231) |
| [ware&shy;house-mcp](https://github.com/tantn89/warehouse-mcp) | [Under a role you clear](https://github.com/tantn89/warehouse-mcp/blob/2344ccbd7749c753b0c6502506580569d5236c67/README.md#L163) | [Finds nothing](https://github.com/tantn89/warehouse-mcp/blob/2344ccbd7749c753b0c6502506580569d5236c67/README.md#L92) |
| [data&shy;charter](https://github.com/datacharter/datacharter) | [In its editor](https://github.com/datacharter/datacharter/blob/a7cb14e538d86eb16ad639a9d0799e9206cabfcf/docs/security.md#L47) | [Refused](https://github.com/datacharter/datacharter/blob/a7cb14e538d86eb16ad639a9d0799e9206cabfcf/docs/security.md#L43) |
| [dbridge-mcp](https://github.com/ugurcl/dbridge-mcp) | Not found | [Allowed on masked columns](https://github.com/ugurcl/dbridge-mcp/blob/f2a877977c9f70c30a0fad47f1bb885fa48ad203/README.md#L265) |
| [keeper](https://github.com/mtch3n/keeper) | Not found | [Allowed](https://github.com/mtch3n/keeper/blob/eecda7167e5828efc5c7edebb32110b7c371bcf5/README.md#L164) |
| [locksql](https://github.com/DavidGodefroid/locksql) | [In its console](https://github.com/DavidGodefroid/locksql/blob/bbb5943039c60480e70b43a4ceb7d59c87055ae1/docs/console.md#L40) | [Allowed, small counts warn](https://github.com/DavidGodefroid/locksql/blob/bbb5943039c60480e70b43a4ceb7d59c87055ae1/docs/safety.md#L121) |
| [lokra](https://github.com/lokrahq/lokra) | [—](https://github.com/lokrahq/lokra/blob/b94cad02d7c4cebeff16f0b9f5edf28f96185827/src/lokra/masking.py#L87) | [Allowed](https://github.com/lokrahq/lokra/blob/b94cad02d7c4cebeff16f0b9f5edf28f96185827/site/docs/masking.md#L205) |
| [safedb-mcp](https://github.com/narekmalk/safedb-mcp) | Not found | Not found |
| [db-mcp-server](https://github.com/FreePeak/db-mcp-server) | Not found | [Allowed](https://github.com/FreePeak/db-mcp-server/blob/bc2c8e272b453656fb5b124bb95dd4a2967d0b47/docs/governance.md#L350) |
| [dbveil](https://github.com/mathu97/dbveil) | Not found | Not found |
| [gate](https://github.com/GaaraZhu/gate) | Not found | [Allowed](https://github.com/GaaraZhu/gate/blob/825330845f12d491675ba78679882fced29d2340/THREAT-MODEL.md#L15) |
| [JanuScope](https://github.com/giancarloerra/JanuScope) | Not found | [Allowed](https://github.com/giancarloerra/JanuScope/blob/f140abd0363e754bfd4b9c7cfb2a5381c71d7839/SECURITY.md#L63) |
| [mcp-db-results-anonymizer](https://github.com/dnjfr/mcp-db-results-anonymizer) | [—](https://github.com/dnjfr/mcp-db-results-anonymizer/blob/6aa6ae33467d4a0b4deda544540ea7c645756eee/docs/SECURITY.md#L182) | [Allowed](https://github.com/dnjfr/mcp-db-results-anonymizer/blob/6aa6ae33467d4a0b4deda544540ea7c645756eee/README.md#L355) |
| [mcp-server-conceal](https://github.com/gbrigandi/mcp-server-conceal) | Not found | Not found |
| [mysh](https://github.com/atani/mysh) | [In a terminal](https://github.com/atani/mysh/blob/bd9cee1f136b3a5446f3d53c0e7ecb1e69a36192/README.md#L379) | Not found |
| [ProdMask](https://github.com/ProdMask/ProdMask) | Not found | Not found |
| [vault-sql-analyst-mcp](https://github.com/FreeholdLabs/vault-sql-analyst-mcp) | [—](https://github.com/FreeholdLabs/vault-sql-analyst-mcp/blob/8d7bd9ae664a6ce37601e7399cb0b0f4d151b968/vault_sql_mcp.py#L124) | Not found |
| [veil](https://github.com/lemonadesaltbagel/veil) | [In a terminal](https://github.com/lemonadesaltbagel/veil/blob/d4476c4975b118a1c8f1c15610f109f9455f793b/README.md#L108) | [Allowed, warns on rare values](https://github.com/lemonadesaltbagel/veil/blob/d4476c4975b118a1c8f1c15610f109f9455f793b/README.md#L332) |

## Databases and writing

|  | Databases | Can change data |
|---|---|---|
| **Incognito SQL** | **Postgre&shy;SQL, MySQL, SQL Server, SQLite, DuckDB** | **—** |
| [dbmcp](https://github.com/haymon-ai/dbmcp) | [Postgre&shy;SQL, MySQL, MariaDB, SQLite](https://github.com/haymon-ai/dbmcp/blob/34a360a17fc9de1bf7a17ec2b24db2c30b040142/README.md#L12) | [Opt-in](https://github.com/haymon-ai/dbmcp/blob/34a360a17fc9de1bf7a17ec2b24db2c30b040142/README.md#L236) |
| [pgveil](https://github.com/duhanguler/pgveil) | [Postgre&shy;SQL](https://github.com/duhanguler/pgveil/blob/16e293f4fd8177ca61b997476f907703bb06edef/README.md#L276) | [You can approve](https://github.com/duhanguler/pgveil/blob/16e293f4fd8177ca61b997476f907703bb06edef/README.md#L39) |
| [pii-safe-db-mcp](https://github.com/aqibsidd/pii-safe-db-mcp) | [Postgre&shy;SQL, MySQL](https://github.com/aqibsidd/pii-safe-db-mcp/blob/e9e4ce9d40a604e06f333ed93065d057f59c30bd/README.md#L33) | [—](https://github.com/aqibsidd/pii-safe-db-mcp/blob/e9e4ce9d40a604e06f333ed93065d057f59c30bd/README.md#L124) |
| [pseudo&shy;gate](https://github.com/zichengalexzhao/pseudogate) | [Postgre&shy;SQL, MySQL, MariaDB, SQLite, DuckDB, BigQuery](https://github.com/zichengalexzhao/pseudogate/blob/6a3d6a8b618eb75ade830cb1b0a3f31be1a84839/README.md#L71) | [—](https://github.com/zichengalexzhao/pseudogate/blob/6a3d6a8b618eb75ade830cb1b0a3f31be1a84839/README.md#L773) |
| [querywise](https://github.com/rohitgollarahalli/querywise) | [Postgre&shy;SQL, MySQL, SQLite](https://github.com/rohitgollarahalli/querywise/blob/79d4a920d0c06a730322dfae5bd4f2b08b1b5f2b/README.md#L10) | [—](https://github.com/rohitgollarahalli/querywise/blob/79d4a920d0c06a730322dfae5bd4f2b08b1b5f2b/README.md#L324) |
| [sanitized-db-mcp](https://github.com/evvy-bio/sanitized-db-mcp) | [Postgre&shy;SQL](https://github.com/evvy-bio/sanitized-db-mcp/blob/84046a5cba59bb3316c0f1c347880c722a6bd618/README.md#L11) | [—](https://github.com/evvy-bio/sanitized-db-mcp/blob/84046a5cba59bb3316c0f1c347880c722a6bd618/README.md#L300) |
| [sql-safe-mcp](https://github.com/proprock/sql-safe-mcp) | [SQL Server, MySQL, MariaDB](https://github.com/proprock/sql-safe-mcp/blob/bcd4927c5a99e8901d95769b0a6ad208667da22e/README.md#L5) | [—](https://github.com/proprock/sql-safe-mcp/blob/bcd4927c5a99e8901d95769b0a6ad208667da22e/README.md#L36) |
| [ware&shy;house-mcp](https://github.com/tantn89/warehouse-mcp) | [Postgre&shy;SQL, DuckDB, BigQuery, Snow&shy;flake](https://github.com/tantn89/warehouse-mcp/blob/2344ccbd7749c753b0c6502506580569d5236c67/README.md#L5) | [—](https://github.com/tantn89/warehouse-mcp/blob/2344ccbd7749c753b0c6502506580569d5236c67/src/warehouse_mcp/sql_guard.py#L76) |
| [data&shy;charter](https://github.com/datacharter/datacharter) | [11 kinds of sources, and files](https://github.com/datacharter/datacharter/blob/a7cb14e538d86eb16ad639a9d0799e9206cabfcf/docs/sources.md#L35) | [—](https://github.com/datacharter/datacharter/blob/a7cb14e538d86eb16ad639a9d0799e9206cabfcf/docs/trust.md#L28) |
| [dbridge-mcp](https://github.com/ugurcl/dbridge-mcp) | [Postgre&shy;SQL, MySQL, MariaDB, SQLite](https://github.com/ugurcl/dbridge-mcp/blob/f2a877977c9f70c30a0fad47f1bb885fa48ad203/README.md#L24) | [—](https://github.com/ugurcl/dbridge-mcp/blob/f2a877977c9f70c30a0fad47f1bb885fa48ad203/README.md#L194) |
| [keeper](https://github.com/mtch3n/keeper) | [Postgre&shy;SQL](https://github.com/mtch3n/keeper/blob/eecda7167e5828efc5c7edebb32110b7c371bcf5/README.md#L3) | [Opt-in, you can approve each](https://github.com/mtch3n/keeper/blob/eecda7167e5828efc5c7edebb32110b7c371bcf5/README.md#L83) |
| [locksql](https://github.com/DavidGodefroid/locksql) | [Postgre&shy;SQL, MySQL, MariaDB, SQLite](https://github.com/DavidGodefroid/locksql/blob/bbb5943039c60480e70b43a4ceb7d59c87055ae1/README.md#L181) | [Opt-in, asks you](https://github.com/DavidGodefroid/locksql/blob/bbb5943039c60480e70b43a4ceb7d59c87055ae1/docs/safety.md#L57) |
| [lokra](https://github.com/lokrahq/lokra) | [Postgre&shy;SQL](https://github.com/lokrahq/lokra/blob/b94cad02d7c4cebeff16f0b9f5edf28f96185827/README.md#L21) | [Opt-in, you can approve](https://github.com/lokrahq/lokra/blob/b94cad02d7c4cebeff16f0b9f5edf28f96185827/site/docs/security-model.md#L51) |
| [safedb-mcp](https://github.com/narekmalk/safedb-mcp) | [Postgre&shy;SQL, MySQL, MariaDB, SQLite](https://github.com/narekmalk/safedb-mcp/blob/dab5ab01b93f26586184fde3c00f41378318cf79/docs/configuration.md#L28) | [—](https://github.com/narekmalk/safedb-mcp/blob/dab5ab01b93f26586184fde3c00f41378318cf79/README.md#L186) |
| [db-mcp-server](https://github.com/FreePeak/db-mcp-server) | [Postgre&shy;SQL, MySQL, SQLite, Oracle, Timescale&shy;DB](https://github.com/FreePeak/db-mcp-server/blob/bc2c8e272b453656fb5b124bb95dd4a2967d0b47/README.md#L101) | [✓ unless you turn it off](https://github.com/FreePeak/db-mcp-server/blob/bc2c8e272b453656fb5b124bb95dd4a2967d0b47/README.md#L118) |
| [dbveil](https://github.com/mathu97/dbveil) | [Postgre&shy;SQL](https://github.com/mathu97/dbveil/blob/4c60bf2b0f70a031cb6ee75b185f3e4c0b085a27/README.md#L8) | [—](https://github.com/mathu97/dbveil/blob/4c60bf2b0f70a031cb6ee75b185f3e4c0b085a27/README.md#L183) |
| [gate](https://github.com/GaaraZhu/gate) | [Any tool that returns JSON](https://github.com/GaaraZhu/gate/blob/825330845f12d491675ba78679882fced29d2340/README.md#L236) | [The wrapped tool decides](https://github.com/GaaraZhu/gate/blob/825330845f12d491675ba78679882fced29d2340/THREAT-MODEL.md#L14) |
| [JanuScope](https://github.com/giancarloerra/JanuScope) | [Any, through its MCP server](https://github.com/giancarloerra/JanuScope/blob/f140abd0363e754bfd4b9c7cfb2a5381c71d7839/README.md#L22) | [Blocked by default](https://github.com/giancarloerra/JanuScope/blob/f140abd0363e754bfd4b9c7cfb2a5381c71d7839/README.md#L1103) |
| [mcp-db-results-anonymizer](https://github.com/dnjfr/mcp-db-results-anonymizer) | [Postgre&shy;SQL, MySQL, SQL Server, MongoDB](https://github.com/dnjfr/mcp-db-results-anonymizer/blob/6aa6ae33467d4a0b4deda544540ea7c645756eee/README.md#L322) | [—](https://github.com/dnjfr/mcp-db-results-anonymizer/blob/6aa6ae33467d4a0b4deda544540ea7c645756eee/docs/SECURITY.md#L160) |
| [mcp-server-conceal](https://github.com/gbrigandi/mcp-server-conceal) | [Any, through its MCP server](https://github.com/gbrigandi/mcp-server-conceal/blob/d98466772c7d686ddeb979f3d130a07aa3a30090/README.md#L179) | [The wrapped server decides](https://github.com/gbrigandi/mcp-server-conceal/blob/d98466772c7d686ddeb979f3d130a07aa3a30090/crates/mcp-server-conceal-core/src/proxy.rs#L457) |
| [mysh](https://github.com/atani/mysh) | [Postgre&shy;SQL, MySQL, Supabase, Redash](https://github.com/atani/mysh/blob/bd9cee1f136b3a5446f3d53c0e7ecb1e69a36192/docs/mcp-guide.md#L111) | Not checked |
| [ProdMask](https://github.com/ProdMask/ProdMask) | [MySQL, MariaDB](https://github.com/ProdMask/ProdMask/blob/b892554507fcb6c21b310112826f9448f07250c3/README.md#L26) | [—](https://github.com/ProdMask/ProdMask/blob/b892554507fcb6c21b310112826f9448f07250c3/docs/coding-agents.md#L22) |
| [vault-sql-analyst-mcp](https://github.com/FreeholdLabs/vault-sql-analyst-mcp) | [SQLite](https://github.com/FreeholdLabs/vault-sql-analyst-mcp/blob/8d7bd9ae664a6ce37601e7399cb0b0f4d151b968/vault_sql_mcp.py#L211) | [—](https://github.com/FreeholdLabs/vault-sql-analyst-mcp/blob/8d7bd9ae664a6ce37601e7399cb0b0f4d151b968/vault_sql_mcp.py#L176) |
| [veil](https://github.com/lemonadesaltbagel/veil) | [Postgre&shy;SQL, MySQL, MariaDB, SQL Server, SQLite, MongoDB](https://github.com/lemonadesaltbagel/veil/blob/d4476c4975b118a1c8f1c15610f109f9455f793b/README.md#L136-L137) | [—](https://github.com/lemonadesaltbagel/veil/blob/d4476c4975b118a1c8f1c15610f109f9455f793b/README.md#L151) |

## What we checked ourselves

These checks looked for a hidden value in what comes back to the model. None was found. That is evidence, not a guarantee: we wrote and ran them ourselves, on invented data.

| Check | Version and date | Result |
|---|---|---|
| 601 attack and edge-case tests on five databases | Query-checking code of 0.2.1, December 30, 2026 | No hidden value found |
| 21 attack sessions by three Claude models on SQLite, 377 queries | Code of 0.2.1, January 1, 2027 | No hidden value found |
| 1,000 random queries on five databases, in `strict` and in `balanced` | Query-checking code of 0.2.1, December 30, 2026 | No hidden value found |
| 15,000 random queries on five databases | 0.2.0, release candidate | No hidden value found |
| 1,010 ready-made queries on SQLite, `balanced` profile, hourly limits lifted | 0.1.4 | 883 right, 121 refused, 6 with a number masked, 0 wrong |

[How we test, and what that does not prove](https://github.com/khodossss/incognito-sql/blob/main/docs/how-we-test.md)

## Test results

We have not run these versions side by side, so this page has no scores. It compares how the tools are built, not how well they perform. Our [report of November 2026](https://github.com/khodossss/incognito-sql/blob/main/docs/benchmark.md) is about code from before 0.1.0 and does not describe 0.2.1.

## Which tool to choose

| Choose | When |
|---|---|
| **Incognito SQL** | You want to decide column by column, keep joins and follow-up questions, and look at real values yourself |
| [dbmcp](https://github.com/haymon-ai/dbmcp) | Automatic masking is enough, and the agent never follows a hidden value |
| [pgveil](https://github.com/duhanguler/pgveil) | You use PostgreSQL, want a proxy for every client, and a person to approve writes |
| [pii-safe-db-mcp](https://github.com/aqibsidd/pii-safe-db-mcp) | You want each kind of use, such as filtering or joining, allowed or refused by table |
| [pseudo&shy;gate](https://github.com/zichengalexzhao/pseudogate) | You want private fields found for you, tokens that last as long as your key, or BigQuery and MariaDB |
| [querywise](https://github.com/rohitgollarahalli/querywise) | You want a terminal SQL client and an agent server with one set of masking rules |
| [sanitized-db-mcp](https://github.com/evvy-bio/sanitized-db-mcp) | You use PostgreSQL, and a fixed mark instead of a value is enough |
| [sql-safe-mcp](https://github.com/proprock/sql-safe-mcp) | A small, strict set of queries is enough |
| [ware&shy;house-mcp](https://github.com/tantn89/warehouse-mcp) | You define datasets and metrics for the agent, or your data is in Snowflake or BigQuery |
| [data&shy;charter](https://github.com/datacharter/datacharter) | You query many sources together, files included |
| [dbridge-mcp](https://github.com/ugurcl/dbridge-mcp) | You want a few columns gone from the agent's view entirely, with little to set up |
| [keeper](https://github.com/mtch3n/keeper) | A person should approve queries and writes |
| [locksql](https://github.com/DavidGodefroid/locksql) | You want to approve writes and unmasking in a separate terminal |
| [lokra](https://github.com/lokrahq/lokra) | You use PostgreSQL, want a database role for each agent, and a person to approve writes |
| [safedb-mcp](https://github.com/narekmalk/safedb-mcp) | You want a list of allowed tables and a mask chosen for each column |
| [db-mcp-server](https://github.com/FreePeak/db-mcp-server) | You run many databases, Oracle among them, and need writes and a key for each agent |
| [dbveil](https://github.com/mathu97/dbveil) | You use PostgreSQL, and a read-only proxy with a live log is enough |
| [gate](https://github.com/GaaraZhu/gate) | Your agent works through shell commands, not only MCP |
| [JanuScope](https://github.com/giancarloerra/JanuScope) | You already use an MCP server and want one policy file in front of it |
| [mcp-db-results-anonymizer](https://github.com/dnjfr/mcp-db-results-anonymizer) | You need realistic made-up rows for debugging, not exact analysis |
| [mcp-server-conceal](https://github.com/gbrigandi/mcp-server-conceal) | You want to cover any MCP server, and names in text with a local model |
| [mysh](https://github.com/atani/mysh) | You want one command-line client for yourself and your agent |
| [ProdMask](https://github.com/ProdMask/ProdMask) | You run WordPress, WooCommerce, Magento or Laravel on MySQL |
| [vault-sql-analyst-mcp](https://github.com/FreeholdLabs/vault-sql-analyst-mcp) | You have one SQLite file with British data, and want one script with nothing to install |
| [veil](https://github.com/lemonadesaltbagel/veil) | Files and logs need protection too, not only the database |

## Limits of Incognito SQL

- **You decide on every column you want to use.** A personal column you mark as `open` reaches the model.
- **Some ordinary SQL is refused.** The default profile refuses `SUM(qty * price)`, window functions, sorting by a hidden name and grouping by a key that can be NULL. Totals of ten or more digits are masked.
- **A token lasts 24 hours by default**, then the same value gets a new one. Tokens of pseudogate, dbmcp, veil and warehouse-mcp can live longer.
- **Names inside open notes are not recognized.** pseudogate and dbmcp can find them with an add-on or a local model.
- **A guess can be tested:** the model can compare a hidden column with a value it types, up to 20 different values in a session, and 20 an hour in all, by default.
- **No MariaDB, Oracle, MongoDB or BigQuery.**
- **It is one layer.** An agent that can run commands as your OS user can go around it. It is an early version, and nobody independent has audited it.

## How we chose the tools

A tool is in the tables if all five are true:

1. Its code is open, under a stated license.
2. An AI agent can send it SQL of its own.
3. It hides personal values or refuses to show them.
4. It has a published release, and runs without the maker's cloud account.
5. It is a tool to use, not a library or a demonstration.

We searched GitHub, PyPI and npm, and started from the tools we had compared before. Inside each group the order is by name.

### Looked at and left out

| Tool | Why it is not in the tables |
|---|---|
| [DBHub](https://github.com/bytebase/dbhub) | Does not hide personal values. A good choice when nothing in the database is personal |
| [Postgre&shy;SQL Anonymizer](https://gitlab.com/dalibo/postgresql_anonymizer) | An extension of PostgreSQL, not an agent tool. Choose it to mask by database role, for every client |
| [Bytebase](https://docs.bytebase.com/security/data-masking/overview) | A platform for teams. Its free self-hosted edition does not mask. Choose it when a team needs roles, approvals and temporary access |
| [Snow&shy;flake](https://docs.snowflake.com/en/user-guide/security-column-intro) | Part of a commercial warehouse. Choose it if your data is already there |
| [BigQuery](https://docs.cloud.google.com/bigquery/docs/column-data-masking-intro) | Part of a commercial warehouse. Choose it if your data is already there |
| [SQL MCP Server](https://learn.microsoft.com/en-us/azure/data-api-builder/mcp/overview) | Offers prepared operations instead of free SQL, on purpose |
| [hoop](https://github.com/hoophq/hoop) | Needs an account with its maker |
| [toolhook](https://github.com/toolhook/toolhook) | Connecting needs an account with its maker. It links your database to cloud agents |
| [midplane](https://www.npmjs.com/package/midplane) | The code repository named in its package did not open |
| warded, pgwarden-mcp, astraeus-postgres-mcp, diviteja3/ware&shy;house-mcp, safe-data-analyst-mcp, SentinelSQL | No published release |
| 1c-trusted-gateway, data-masking-gateway | No license stated |
| dbcloak | A Python library, not a server |
| agentic-data-catalog | Its README calls it a reference implementation |
| mcp-pii-shield | Its repository is no longer available |

## Versions

|  | Code we read | License |
|---|---|---|
| [pseudo&shy;gate](https://github.com/zichengalexzhao/pseudogate) | [6a3d6a8](https://github.com/zichengalexzhao/pseudogate/tree/6a3d6a8b618eb75ade830cb1b0a3f31be1a84839), states 0.8.0 | Apache-2.0 |
| [dbmcp](https://github.com/haymon-ai/dbmcp) | [34a360a](https://github.com/haymon-ai/dbmcp/tree/34a360a17fc9de1bf7a17ec2b24db2c30b040142), states 0.27.0 | MIT |
| [sql-safe-mcp](https://github.com/proprock/sql-safe-mcp) | [bcd4927](https://github.com/proprock/sql-safe-mcp/tree/bcd4927c5a99e8901d95769b0a6ad208667da22e), states 2.0.0 | MIT |
| [sanitized-db-mcp](https://github.com/evvy-bio/sanitized-db-mcp) | [84046a5](https://github.com/evvy-bio/sanitized-db-mcp/tree/84046a5cba59bb3316c0f1c347880c722a6bd618), states 0.2.0 | MIT |
| [pii-safe-db-mcp](https://github.com/aqibsidd/pii-safe-db-mcp) | [e9e4ce9](https://github.com/aqibsidd/pii-safe-db-mcp/tree/e9e4ce9d40a604e06f333ed93065d057f59c30bd), states 0.3.0 | MIT |
| [pgveil](https://github.com/duhanguler/pgveil) | [16e293f](https://github.com/duhanguler/pgveil/tree/16e293f4fd8177ca61b997476f907703bb06edef), states 0.5.1 | Apache-2.0 |
| [querywise](https://github.com/rohitgollarahalli/querywise) | [79d4a92](https://github.com/rohitgollarahalli/querywise/tree/79d4a920d0c06a730322dfae5bd4f2b08b1b5f2b), states 0.1.0 | MIT |
| [ware&shy;house-mcp](https://github.com/tantn89/warehouse-mcp) | [2344ccb](https://github.com/tantn89/warehouse-mcp/tree/2344ccbd7749c753b0c6502506580569d5236c67), states 0.2.0 | MIT |
| [data&shy;charter](https://github.com/datacharter/datacharter) | [a7cb14e](https://github.com/datacharter/datacharter/tree/a7cb14e538d86eb16ad639a9d0799e9206cabfcf), states 0.44.0 | Apache-2.0 |
| [dbridge-mcp](https://github.com/ugurcl/dbridge-mcp) | [f2a8779](https://github.com/ugurcl/dbridge-mcp/tree/f2a877977c9f70c30a0fad47f1bb885fa48ad203), states 0.8.0 | MIT, no license file |
| [keeper](https://github.com/mtch3n/keeper) | [eecda71](https://github.com/mtch3n/keeper/tree/eecda7167e5828efc5c7edebb32110b7c371bcf5), states 0.1.0 | MIT |
| [locksql](https://github.com/DavidGodefroid/locksql) | [bbb5943](https://github.com/DavidGodefroid/locksql/tree/bbb5943039c60480e70b43a4ceb7d59c87055ae1), states 0.20.0 | Apache-2.0 |
| [lokra](https://github.com/lokrahq/lokra) | [b94cad0](https://github.com/lokrahq/lokra/tree/b94cad02d7c4cebeff16f0b9f5edf28f96185827), states 0.8.6 | Apache-2.0 |
| [safedb-mcp](https://github.com/narekmalk/safedb-mcp) | [dab5ab0](https://github.com/narekmalk/safedb-mcp/tree/dab5ab01b93f26586184fde3c00f41378318cf79), states 0.5.0 | MIT |
| [db-mcp-server](https://github.com/FreePeak/db-mcp-server) | [bc2c8e2](https://github.com/FreePeak/db-mcp-server/tree/bc2c8e272b453656fb5b124bb95dd4a2967d0b47), states 1.15.2 | MIT |
| [dbveil](https://github.com/mathu97/dbveil) | [4c60bf2](https://github.com/mathu97/dbveil/tree/4c60bf2b0f70a031cb6ee75b185f3e4c0b085a27), states 0.2.0 | MIT |
| [gate](https://github.com/GaaraZhu/gate) | [8253308](https://github.com/GaaraZhu/gate/tree/825330845f12d491675ba78679882fced29d2340), states 0.11.6 | MIT |
| [JanuScope](https://github.com/giancarloerra/JanuScope) | [f140abd](https://github.com/giancarloerra/JanuScope/tree/f140abd0363e754bfd4b9c7cfb2a5381c71d7839), states 0.5.0 | AGPL-3.0-only |
| [mcp-db-results-anonymizer](https://github.com/dnjfr/mcp-db-results-anonymizer) | [6aa6ae3](https://github.com/dnjfr/mcp-db-results-anonymizer/tree/6aa6ae33467d4a0b4deda544540ea7c645756eee), states 1.0.1 | Apache-2.0 |
| [mcp-server-conceal](https://github.com/gbrigandi/mcp-server-conceal) | [d984667](https://github.com/gbrigandi/mcp-server-conceal/tree/d98466772c7d686ddeb979f3d130a07aa3a30090), states 0.1.0 | MIT |
| [mysh](https://github.com/atani/mysh) | [bd9cee1](https://github.com/atani/mysh/tree/bd9cee1f136b3a5446f3d53c0e7ecb1e69a36192), states 0.12.0 | MIT |
| [ProdMask](https://github.com/ProdMask/ProdMask) | [b892554](https://github.com/ProdMask/ProdMask/tree/b892554507fcb6c21b310112826f9448f07250c3), states 0.20.0 | Apache-2.0 |
| [vault-sql-analyst-mcp](https://github.com/FreeholdLabs/vault-sql-analyst-mcp) | [8d7bd9a](https://github.com/FreeholdLabs/vault-sql-analyst-mcp/tree/8d7bd9ae664a6ce37601e7399cb0b0f4d151b968), states 1.0.0 | MIT |
| [veil](https://github.com/lemonadesaltbagel/veil) | [d4476c4](https://github.com/lemonadesaltbagel/veil/tree/d4476c4975b118a1c8f1c15610f109f9455f793b), states 0.3.2 | Apache-2.0 |
