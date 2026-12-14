# Troubleshooting

Filter error responses have the body `{"code": "...", "error": "..."}` and the `X-Gatekeeper-Error-Code` header. A 401 also carries `X-Gatekeeper-Login-Url`. With `logging.level.cloud.gatekeeper: DEBUG`, the denial reason shows up in the application log (`decision=... reason=...`). SDK log messages are in Portuguese; translate them for the user.

## 401

| Code | Cause | What to do |
|---|---|---|
| `MISSING_BEARER_TOKEN` | No `Authorization: Bearer ...` header | The front end must send the login `access_token`. |
| `INVALID_END_USER_TOKEN` (or another authentication code) | Expired token, token from another tenant, or invalid | Refresh with `/auth/refresh` or sign in again. Check the token came from the configured tenant. |

## 403

Check in this order:

1. **Was the plan approved?** Before approval every protected route is denied (`route_has_no_permissions_defined`). See Integration Plans in the console.
2. **Is the approved plan the current one?** If the code changed after approval, there is a new `PENDING` plan.
3. **Does the user's role have the permission?** Check the user's GK_ROLE (Users) and that role's permissions (Roles). Log reason: `permission_denied`.
4. **Does the user's GK_ROLE exist as a role?** Sign-up with `gk-role-default-register` pointing to a role that was never created leaves the user with no permissions.
5. **Is the permission spelled the same?** `orders:read` in code and `order:read` in the role are different permissions.

After a user's role changes, their sessions are revoked: they must sign in again.

## Startup

| Log (Portuguese, as printed by the SDK) | Meaning |
|---|---|
| `nenhuma rota com @GatekeeperProtected encontrada` | No annotated routes found: no method annotated, annotation placed on the class (it only works on methods), or controller outside component scan. |
| `DRY-RUN ativo — integration-plan NÃO foi enviado` | `sync.dry-run: true`. Normal in dev. |
| `aguardando aprovação no painel` | Plan sent, waiting for approval in the console. |
| `NO_CHANGES` | Nothing changed since the last plan. |
| `integration-plan sync failed` | Wrong credentials, HMAC off in production, or no network. Check `tenant-id`, `client-id`, `hmac.secret` and `base-url`. |

## 409 with `END_USER_LIMIT` or `SESSION_LIMIT`

The company reached a plan limit. See [plans-and-limits.md](plans-and-limits.md): handle the error in the app and recommend a plan from the live pricing page.

## 5xx or unavailable

With `fail-mode: DENY`, if GatekeeperID does not answer, the route returns the error status (or 503). This is the safe behavior. Check network and `base-url` before considering `ALLOW`.

## A route that should be protected is not

The filter only acts on routes with `@GatekeeperProtected`. Run `scripts/list_endpoints.py` to find endpoints without the annotation.
