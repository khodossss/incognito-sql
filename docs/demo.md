# The full demo

<!-- full video -->

<picture>
  <source media="(prefers-reduced-motion: reduce) and (max-width: 600px)" srcset="assets/demo-narrow-cover.png">
  <source media="(prefers-reduced-motion: reduce)" srcset="assets/demo-wide-cover.png">
  <source media="(max-width: 600px)" srcset="assets/demo-narrow.gif">
  <img src="assets/demo-wide.gif" width="100%" alt="An agent asks a shop database who spent the most. The model gets tokens instead of the four names, with cities and amounts. It uses one token to list that customer's two orders. Queries that upper-case, cut or search the name are refused. In your browser, signed in, the token opens as Mira Quellbrandt.">
</picture>

An agent answers *"Who spent the most?"* about a shop and never gets a customer's name. You open the name in your own browser.

## Step by step

**1. The agent writes ordinary SQL.**

```sql
SELECT c.full_name, c.city, SUM(o.total) AS spent
FROM customers c JOIN orders o ON o.customer_id = c.id
GROUP BY c.full_name, c.city ORDER BY spent DESC
```

**2. The model gets tokens in place of names.** `full_name` is declared personal. City and amounts are open, so the model sees them.

| full_name | city | spent |
|---|---|---|
| `tk_mdfvkkaxbisohnla` | Tellport | 320.5 |
| `tk_cx4lrgmftlmnilez` | Brindle | 310.0 |
| `tk_j747ocpsjgppvqck` | Fenmouth | 129.9 |
| `tk_nsr7i3srt3kf6shi` | Tellport | 45.0 |

Each token comes as a link, such as `http://127.0.0.1:8924/v/tk_mdfvkkaxbisohnla`. Tokens and the port are different on every setup.

**3. It can still work with a token.** The two orders add up to 320.5:

```sql
SELECT o.id, o.total FROM orders o JOIN customers c ON o.customer_id = c.id
WHERE c.full_name = 'tk_mdfvkkaxbisohnla' ORDER BY o.total DESC
```

| id | total |
|---|---|
| 10 | 240.0 |
| 11 | 80.5 |

**4. The same name in another shape is refused.** All four get `pii_operation`, before the query runs, in the default profile `balanced`:

```sql
SELECT upper(full_name) FROM customers
SELECT substr(full_name, 1, 3) FROM customers
SELECT full_name FROM customers WHERE full_name LIKE 'M%'
SELECT length(full_name) FROM customers
```

`permissive` allows `LIKE` and `length()`. [What that costs](configuration.md#protection-profiles)

**5. You open the real name.** Signed in, the link shows this card. Without the sign-in it answers `401` and shows no name.

![The real card in the browser: Mira Quellbrandt, with the matching row of the customers table](assets/card.png)

## What is real

- **Every query, token, number and refusal.** We sent the calls to the 0.2.0 release candidate, on the demo it brings with it, and saved the answers: [demo-calls.json](assets/demo-calls.json). Version 0.2.0 from PyPI gives the same answers, only the tokens and the port differ. Folder paths are shortened.
- **The two answers of the card link:** `401` without a sign-in, the name with one.

## What we prepared

- **No language model took part.** A script sent the calls. A real agent may write other SQL.
- **The question, the tables and the browser card in the video are drawn.** The picture of the card in step 5 is real.
- **The shop is tiny and invented:** 4 customers and 6 orders. Links are shortened to their tokens.

## What it does not show

- That your own columns are declared correctly. An open column reaches the model as it is.
- Protection from an agent that can run commands or drive your browser. The demo runs as your OS user. [What closes this](deployment.md)
- That no leak exists. [How we test](how-we-test.md)

## Try it

Follow the [Quick start](../README.md#quick-start) and ask your agent: *Show me incognito-sql on the demo.*
