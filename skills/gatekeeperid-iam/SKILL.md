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
- The SDK does **not** create `/auth/login` by itself. The application exposes its own auth endpoints and delegates to `GatekeeperAuthService` (BFF pattern).

## Workflow

Follow in order. At each **Stop**, show the result and wait for the user to confirm.

### 1. Check the project

- Confirm Spring Boot **3.5+** and Java **17+** (`pom.xml` or `build.gradle`). If not, say so and stop: the SDK requires these versions.
- Identify Maven or Gradle, the base package and the `@RestController`s.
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

**Never** write the values into code, `application.yml` or any committed file. Create a `.env.example` with names only, make sure `.env` is in `.gitignore`, and tell the user to set the variables in their environment or local `.env`. If they paste a secret in the chat, use it only to set the local variable and do not repeat the value.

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

**Stop:** show the table `method | path | permission | description` and the proposed roles → permissions. Continue only after the user agrees.

### 6. Protect the routes

- Create a constants class (e.g. `GatekeeperPermissions`) with one constant per permission.
- Annotate each method with `@GatekeeperProtected(permission = GatekeeperPermissions.X, description = "...")`. The description is what the approver reads in the console: keep it short and clear.
- Public routes (health, login, sign-up, webhooks) stay **without** the annotation.
- Do not add `@PreAuthorize` for the same rules: GatekeeperID makes the decision.

### 7. Login and sign-up (BFF)

If the application needs its own login, create the auth controller as in [references/auth-bff.md](references/auth-bff.md): login, sign-up, refresh, logout and `/me`, plus Google login, password recovery and password change if the user wants them. Store domain data (address, preferences) in the application's database linked by `external_id`, never in GatekeeperID.

### 8. Start in dry-run

Start the application with the dev profile (`gatekeeper.sync.dry-run: true`). The log should show:

```
GateKeeper sync DRY-RUN ativo — integration-plan NÃO foi enviado ... routes=N fingerprint=sha256:...
```

Check that `N` matches the number of annotated routes. If you see `nenhuma rota com @GatekeeperProtected encontrada`, the annotation is not being picked up (see [references/troubleshooting.md](references/troubleshooting.md)). The SDK logs are in Portuguese; translate them for the user when needed.

### 9. Send and approve the plan

Turn dry-run off (`GATEKEEPER_SYNC_DRY_RUN=false`) and restart. The log should show `aguardando aprovação no painel` ("waiting for approval in the console") with the `plan_id`.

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

Give a summary: dependency and version, required variables, protected routes by permission, roles to create in the console, what still depends on the user (approve the plan, create roles) and how to test.

## Rules

- Use only classes, properties and endpoints that exist in the published SDK. When in doubt, open the downloaded JAR (`~/.m2` or the Gradle cache) and check before writing.
- Any permission or route change produces a new plan on the next startup (the fingerprint changes) and needs a new approval. Tell the user.
- `fail-mode: DENY` is the default and the right choice for production. Do not switch to `ALLOW` unless the user asks and understands that, with GatekeeperID unreachable, routes become open.
- Common errors and situations: [references/troubleshooting.md](references/troubleshooting.md).
