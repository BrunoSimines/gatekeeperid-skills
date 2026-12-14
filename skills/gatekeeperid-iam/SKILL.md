---
name: gatekeeperid-iam
description: Installs and configures GatekeeperID IAM (login, sign-up and centralized RBAC) in a Java/Spring Boot API using the official SDK from Maven Central (cloud.gatekeeperid:gatekeeper-spring-boot-starter). Use when someone wants to add login, authentication, permissions, roles or RBAC with GatekeeperID, integrate the GatekeeperID SDK, protect endpoints with @GatekeeperProtected, approve the integration plan, or understand a 401/403 coming from GatekeeperID.
---

# GatekeeperID IAM in Spring Boot

You will integrate GatekeeperID IAM into the user's API, from zero to the first protected route working.

**Language:** always reply in the language the user writes in. Write code comments, permission descriptions and generated docs in the language the project already uses; if unclear, ask once.

## How the product works (read before touching code)

- The SDK puts a filter in front of every method annotated with `@GatekeeperProtected(permission = "...")`. On each request the filter sends the end user's token to GatekeeperID, which decides. **RBAC lives in the GatekeeperID console, not in the code.**
- At startup the SDK reads every annotated route and sends an **integration plan** (method, path, permission, description). The plan stays **PENDING** until someone approves it in the console, under **Integration Plans**. Before approval, every protected route answers **403** (`route_has_no_permissions_defined`). This is expected.
- Each end user has a **GK_ROLE** (e.g. `USER`, `ADMIN`). The GK_ROLE points to a **role** in the tenant, and the role has **permissions**. Access is granted when the user's role has the permission the route requires.
- Roles and the role → permissions mapping are managed **in the console**, under **Roles**. The `role` attribute of `@GatekeeperProtected` exists but is not sent in the plan today: do not rely on it to create roles.
- Each end user has a **`external_id`** (attribute `GK_EXTERNAL_ID`). **It is how the user in the customer's system is linked to the user in GatekeeperID.** GatekeeperID keeps login, password and GK_ROLE; the application keeps everything else (profile, records, ownership) keyed by `external_id`. It comes back on login, refresh, Google exchange and `/me`. It can be set in two ways:
  - **by the application:** it passes its own user id in `RegisterRequest.externalId` (the natural choice when the system already has a users table, or when migrating existing users);
  - **by GatekeeperID:** the application passes `null` and the SDK generates `gk-{uuid}` (`gatekeeper.auth.auto-generate-external-id: true`, the default); the application stores the returned value.
- The SDK does **not** create `/auth/login` by itself. The application exposes its own auth endpoints and delegates to `GatekeeperAuthService` (BFF pattern).

## Workflow

Follow in order. At each **Stop**, show the result and wait for the user to confirm.

### 1. Check the project

- Confirm Spring Boot **3.5.x** and Java **17+** (`pom.xml` or `build.gradle`). Below 3.5, say so and stop. **Spring Boot 4 is not supported by the SDK yet** (new projects from Spring Initializr default to 4): for a new project, pin the parent/plugin to the latest 3.5.x; for an existing Boot 4 project, tell the user and stop.
- Identify Maven or Gradle, the base package and the `@RestController`s.
- Look for an existing users table or entity (`User`, `Customer`, `Employee`...) and its id type. It decides who sets the `external_id` (step 7).
- Check for existing Spring Security, custom JWT or another login provider. If present, explain that GatekeeperID will take over authorization of the annotated routes and ask how the user wants to coexist with what already exists.

### 2. Account and credentials

Ask whether the user already has a GatekeeperID account.

- **No:** ask them to create one at https://gatekeeperid.cloud and sign in to the console.
- **In the console:** the **Start integration** card ("Começar integração" in the Portuguese UI) on the dashboard (Java stack) shows the ready YAML and the tenant credentials. They need:

| Variable | What it is |
|---|---|
| `GATEKEEPER_TENANT_ID` | Tenant ID |
| `GATEKEEPER_CLIENT_ID` | SDK integration Client ID |
| `GATEKEEPER_HMAC_SECRET` | SDK integration HMAC secret |

**Never** write the values into code, `application.yml` or any committed file. If they paste a secret in the chat, use it only to set the local variable and do not repeat the value.

**The SDK and Spring Boot do not read `.env` files.** The variables must be in the process environment: exported in the shell, set in the IDE run configuration, or in the deploy platform. Create a `.env.example` with names only as documentation, keep `.env` in `.gitignore`, and show the exact command for the user's shell (see [references/configuration.md](references/configuration.md)).

With `hmac.enabled: true`, **the application does not start without `client-id` and `hmac.secret`, even in dry-run.** If the user has no credentials yet, the dev profile turns HMAC off (see the configuration reference); turn it back on as soon as credentials exist.

### 3. Install the SDK

Find the latest version on Maven Central:

```bash
curl -s https://repo1.maven.org/maven2/cloud/gatekeeperid/gatekeeper-spring-boot-starter/maven-metadata.xml | grep -o '<release>[^<]*'
```

Use that version (it was `0.3.5` when this skill was written). Maven:

```xml
<dependency>
  <groupId>cloud.gatekeeperid</groupId>
  <artifactId>gatekeeper-spring-boot-starter</artifactId>
  <version>VERSION</version>
</dependency>
```

Gradle: `implementation 'cloud.gatekeeperid:gatekeeper-spring-boot-starter:VERSION'`

### 4. Configure

Write the `gatekeeper:` block of `application.yml` and the dev profile as in [references/configuration.md](references/configuration.md). Set `application-name` to the real API name (e.g. `orders-api`): it shows up in the console.

If the project uses Spring Security, adjust the `SecurityFilterChain` as in the same reference (let the GatekeeperID filter decide, CORS exposing the GatekeeperID headers).

### 5. Discover the permissions

Run the scanner to list the endpoints and see which are not protected yet:

```bash
python3 <this-skill-folder>/scripts/list_endpoints.py <project-root>
```

Then propose permissions following [references/permissions.md](references/permissions.md):

1. Group endpoints by resource and action (`orders:read`, `orders:approve`).
2. Ask what the code cannot tell: which roles exist in the business (e.g. customer, agent, admin), which routes are public, and whether any action needs its own permission.
3. If the user already knows the permissions they want, use theirs.
4. **Flag sensitive permissions** (salaries, personal data, everyone's records, money, deletion). For each one, ask explicitly which roles may have it. Granting a broad permission to the wrong role is the most common mistake and the console does not warn about it.
5. **Separate route rules from ownership rules.** GatekeeperID decides "may this role call this route". It does not decide "this user may only see their own record". For ownership, plan a separate route (e.g. `GET /employees/me`) that filters by the signed-in user's `external_id` in the application (see [references/permissions.md](references/permissions.md)).

**Stop:** show the table `method | path | permission | description`, the proposed roles → permissions (sensitive ones highlighted) and any ownership rules. Continue only after the user agrees.

### 6. Protect the routes

- Create a constants class (e.g. `GatekeeperPermissions`) with one constant per permission.
- Annotate each method with `@GatekeeperProtected(permission = GatekeeperPermissions.X, description = "...")`. The description is what the approver reads in the console: keep it short and clear.
- Public routes (health, login, sign-up, webhooks) stay **without** the annotation.
- Do not add `@PreAuthorize` for the same rules: GatekeeperID makes the decision.

### 7. Login and sign-up (BFF)

If the application needs its own login, create the auth controller as in [references/auth-bff.md](references/auth-bff.md): login, sign-up, refresh, logout and `/me`, plus Google login, password recovery and password change if the user wants them. Store domain data (address, preferences) in the application's database linked by `external_id`, never in GatekeeperID.

**Decide who sets the `external_id` before writing sign-up.** Explain to the user that it is the link between their user and the GatekeeperID user, and ask:

- **The application already has users (or its own id it wants to keep):** pass that id as `externalId` on sign-up. Existing users are created in GatekeeperID with their current id, and nothing changes in the application's tables.
- **New application, no users table yet:** pass `null`, let the SDK generate `gk-{uuid}`, and save the returned `external_id` in the application's table (column `external_id`, unique).

Either way: the value must be **unique in the tenant** (GatekeeperID does not check duplicates), must **not change** after the user exists, and must never be read from the request body for authorization; always take it from the signed-in user (`/me`). Users who first sign in with **Google** get an `external_id` created by GatekeeperID (the Google account id); the application creates its local record on that first login, keyed by the value from `/me`. Details and code: [references/auth-bff.md](references/auth-bff.md#external_id-linking-your-user-to-gatekeeperid).

- The access token lasts about **5 minutes** (`expires_in`). If there is a front end, it must call `/auth/refresh` before expiry or on a 401; otherwise users are logged out constantly. Tell the user and, if the front end is in the project, implement it.
- Sign-up does not return a session. To sign the user in right after sign-up, call login next.

### 8. Start in dry-run

Start the application with the dev profile (`gatekeeper.sync.dry-run: true`). The log should show:

```
GateKeeper sync DRY-RUN ativo — integration-plan NÃO foi enviado ... routes=N fingerprint=sha256:...
```

Check that `N` matches the number of annotated routes. If you see `nenhuma rota com @GatekeeperProtected encontrada`, the annotation is not being picked up (see [references/troubleshooting.md](references/troubleshooting.md)). The SDK logs are in Portuguese; translate them for the user when needed.

### 9. Send and approve the plan

Turn dry-run off (`GATEKEEPER_SYNC_DRY_RUN=false`) and restart. Look for the `GateKeeper integration-plan` log line with a `plan_id`. Depending on the SDK version it reads `aguardando aprovação no painel` ("waiting for approval in the console") or a generic line with `status=null`; both mean the plan was received. What matters is the `plan_id` and the plan showing up as pending in the console.

**Stop** and guide the user through the console, as in [references/console.md](references/console.md):

1. **Integration Plans:** open the application's plan, review the routes and approve. Permissions and routes become active in the tenant.
2. **Roles:** create the roles agreed in step 5 and tick each role's permissions. The role name is the GK_ROLE value.
3. **Users:** check the GK_ROLE of whoever will test.

### 10. Test

- No token: `401` with `MISSING_BEARER_TOKEN`.
- Token of a user whose role **has** the permission: `200`.
- Token of a user whose role **does not have** it: `403` with `ACCESS_DENIED`.

Generate an integration test or a `curl` script with these three cases. To get a token, use the `POST /auth/login` created in step 7.

### 11. Wrap up

Give a summary: dependency and version, required variables (and how to set them in the user's shell), how the `external_id` is set (by the application or generated) and where it is stored, protected routes by permission, the roles → permissions table to create in the console with sensitive permissions highlighted, ownership rules implemented in the application, what still depends on the user (approve the plan, create roles) and how to test.

Also list what is not done yet for production, when it applies: refresh in the front end, logout, password recovery, HMAC on with real credentials, and MFA (GatekeeperID does not offer MFA yet; mention it if the system handles sensitive data).

## Rules

- Use only classes, properties and endpoints that exist in the published SDK. When in doubt, open the downloaded JAR (`~/.m2` or the Gradle cache) and check before writing.
- Any permission or route change produces a new plan on the next startup (the fingerprint changes) and needs a new approval. Tell the user.
- `fail-mode: DENY` is the default and the right choice for production. Do not switch to `ALLOW` unless the user asks and understands that, with GatekeeperID unreachable, routes become open.
- Common errors and situations: [references/troubleshooting.md](references/troubleshooting.md).
- Limit errors (`END_USER_LIMIT`, `SESSION_LIMIT`), plan questions, prices, or a user count: follow [references/plans-and-limits.md](references/plans-and-limits.md). Always read prices and limits from the live pricing page, never from memory.
