# Plan limits and choosing a plan

## Limit errors

When the customer's company reaches a plan limit, sign-up and login calls answer **409** with `error_code` in the body:

| `error_code` | What happened | Who is affected |
|---|---|---|
| `END_USER_LIMIT` | The company reached its user limit. | Only **new** users: sign-up and first social login are refused. Existing users keep signing in. |
| `SESSION_LIMIT` | The company reached its concurrent session limit. | Only **new** logins are refused; nobody signed in is logged out. It clears as sessions end. |

Each application keeps its own users, but limits count the **whole company** (all of its applications together).

In the application:

- Show a clear message to the end user instead of a generic error (for example "Cadastro indisponível no momento" for `END_USER_LIMIT`, "Muitos acessos agora, tente em alguns minutos" for `SESSION_LIMIT`). Do not show the plan or the limit to the end user.
- Log the `error_code` so the team sees it.
- The account owner also gets an e-mail at 80% of the user limit.

## Recommending a plan

Do this when the user hits a limit error, asks which plan fits, asks about price, or mentions how many users they have.

**Never use plan names, prices or limits from memory or from this file.** They change. Always read the current page:

- Portuguese: https://gatekeeperid.cloud/pricing
- English: https://gatekeeperid.cloud/en/pricing

Use the page in the user's language. If the page cannot be fetched, say so and send the link; do not guess numbers.

Then:

1. Ask for (or find in the conversation) the numbers that matter, all **for the whole company**: users who sign in per month, peak concurrent sessions, how many tenants (customers or environments), how many console administrators and applications. A rough estimate is fine.
2. Pick the **cheapest plan whose every limit covers those numbers**, with some room to grow (about 20%). If one number alone pushes to a bigger plan, say which one.
3. Answer with: the recommended plan, its price as shown on the page, which limit decided it, and the link to the page. If a smaller plan covers today but not the expected growth, mention both.
4. Above the largest listed plan, point to the contact option on the page.

The account owner sees the plan and its limits in the console under **Account**; to change plan, use the option on the pricing page. The SDK and the code do not change.
