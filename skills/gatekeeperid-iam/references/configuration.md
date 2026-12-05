# Configuration

## application.yml

```yaml
gatekeeper:
  enabled: true
  base-url: ${GATEKEEPER_BASE_URL:https://api.gatekeeperid.cloud/sdk/integration/v1}
  tenant-id: ${GATEKEEPER_TENANT_ID:}
  client-id: ${GATEKEEPER_CLIENT_ID:}
  application-name: orders-api           # API name, shown in the console
  environment: ${GATEKEEPER_ENVIRONMENT:default}
  fail-mode: DENY
  auth:
    login-path: /auth/login              # YOUR API's login path (sent in the X-Gatekeeper-Login-Url header on 401)
    gk-role-default-register: ${GATEKEEPER_GK_ROLE_DEFAULT_REGISTER:USER}
    auto-generate-external-id: true
  sync:
    enabled: ${GATEKEEPER_SYNC_ENABLED:true}
    dry-run: ${GATEKEEPER_SYNC_DRY_RUN:false}
    fail-on-error: ${GATEKEEPER_SYNC_FAIL_ON_ERROR:false}
  hmac:
    enabled: ${GATEKEEPER_HMAC_ENABLED:true}
    secret: ${GATEKEEPER_HMAC_SECRET:}
```

| Property | Purpose |
|---|---|
| `base-url` | SDK API. Includes `/sdk/integration/v1`. |
| `tenant-id`, `client-id`, `hmac.secret` | Tenant credentials (console → Start integration). |
| `application-name` | Identifies the application in the integration plan. |
| `environment` | Separates plans per environment (e.g. `dev`, `prod`). |
| `fail-mode` | `DENY` (default): if GatekeeperID does not answer, deny. `ALLOW`: let it through. |
| `auth.login-path` | Used in the `X-Gatekeeper-Login-Url` header of 401 responses. |
| `auth.gk-role-default-register` | GK_ROLE given to users who sign up without a role. Must exist as a role in the console. |
| `auth.auto-generate-external-id` | Generates `gk-{uuid}` when sign-up has no `external_id`. |
| `sync.enabled` | Sends the integration plan at startup. |
| `sync.dry-run` | Computes the plan and only logs it, without sending. |
| `sync.fail-on-error` | If `true`, the application does not start when sending the plan fails or no annotated routes exist. |
| `hmac.enabled` | Signs calls to GatekeeperID. Required in production. |

## Dev profile (`application-dev.yml`)

So the plan is not sent on every restart while code is changing:

```yaml
gatekeeper:
  sync:
    dry-run: ${GATEKEEPER_SYNC_DRY_RUN:true}
logging:
  level:
    cloud.gatekeeper: DEBUG
```

Turn dry-run off once routes are stable and it is time to approve the plan.

## .env.example

```
GATEKEEPER_TENANT_ID=
GATEKEEPER_CLIENT_ID=
GATEKEEPER_HMAC_SECRET=
GATEKEEPER_ENVIRONMENT=dev
GATEKEEPER_SYNC_DRY_RUN=true
```

Make sure `.env` is in `.gitignore`. Never commit real values.

## Projects with Spring Security

The GatekeeperID filter decides on annotated routes. The `SecurityFilterChain` must not require Spring authentication on those routes, or Spring blocks the request first:

```java
@Bean
SecurityFilterChain securityFilterChain(HttpSecurity http) throws Exception {
  http
      .csrf(AbstractHttpConfigurer::disable)
      .cors(Customizer.withDefaults())
      .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
      .authorizeHttpRequests(auth -> auth.anyRequest().permitAll());
  return http.build();
}
```

If the user has other Spring Security rules they want to keep (e.g. an internal admin area with another login), keep only those and leave the GatekeeperID routes as `permitAll`.

In CORS, expose the headers the front end uses to react to 401/403:

```java
config.setExposedHeaders(List.of("X-Gatekeeper-Login-Url", "X-Gatekeeper-Error-Code", "X-Request-ID"));
```

Without Spring Security in the project there is nothing to add: the SDK registers its filter by itself.
