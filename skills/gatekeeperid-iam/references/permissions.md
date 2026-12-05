# Permissions and roles

## Format

`resource:action`, lowercase, hyphen inside words. If the API has distinct areas (e.g. student and admin), use `area:resource:action`.

| Good | Avoid |
|---|---|
| `orders:read` | `ORDERS_READ` |
| `orders:approve` | `order` (no action) |
| `admin:users:manage` | `admin` (a role, not a permission) |

Pick one language for permission names and keep it across the project. If the project already has permissions, follow its convention.

## Deriving them from code

1. Group endpoints by the resource in the path (`/orders`, `/orders/{id}`, `/orders/{id}/approve` → `orders`).
2. Action from the HTTP method and the verb in the path:

| Endpoint | Suggested permission |
|---|---|
| `GET /orders`, `GET /orders/{id}` | `orders:read` |
| `POST /orders` | `orders:create` |
| `PUT/PATCH /orders/{id}` | `orders:update` |
| `DELETE /orders/{id}` | `orders:delete` |
| `POST /orders/{id}/approve` | `orders:approve` |

3. One permission can cover several routes. Do not create one permission per route if the business rule is the same.
4. Endpoints every signed-in user may use (e.g. `/auth/me`, `/profile`) get a shared permission such as `session:use`, granted to every role.
5. Public routes stay unannotated: health, login, sign-up, password recovery, callbacks and webhooks.

## Questions for the user

Ask only what the code does not answer:

- Which kinds of users exist? (e.g. customer, agent, admin)
- What can each kind do? Use the proposed permission table for them to tick.
- Should any currently open route require login? Should any route be public?
- Does any user need special actions (approve, export, see everyone's data)?

## Constants

```java
public final class GatekeeperPermissions {
  private GatekeeperPermissions() {}

  public static final String SESSION_USE = "session:use";
  public static final String ORDERS_READ = "orders:read";
  public static final String ORDERS_CREATE = "orders:create";
  public static final String ORDERS_APPROVE = "orders:approve";
}
```

```java
@GetMapping("/orders")
@GatekeeperProtected(permission = GatekeeperPermissions.ORDERS_READ, description = "List orders")
public List<Order> list() { ... }

@PostMapping("/orders/{id}/approve")
@GatekeeperProtected(permission = GatekeeperPermissions.ORDERS_APPROVE, description = "Approve order")
public Order approve(@PathVariable Long id) { ... }
```

## Roles

Roles are created in the console (Roles), not in code. Give the user a ready table to copy:

| Role (GK_ROLE) | Permissions |
|---|---|
| `USER` | `session:use`, `orders:read`, `orders:create` |
| `ADMIN` | all of the above + `orders:approve` |

The default sign-up role (`gatekeeper.auth.gk-role-default-register`) must be in this table.

## Sensitive permissions

Mark permissions that expose salaries, personal data, everyone's records, money or deletion. In the roles table, highlight them and confirm with the user, role by role, who may have them. The console grants whatever is ticked without warning, so a broad permission such as `employees:read` on the default role exposes everyone's data to every signed-in user. Prefer giving the default sign-up role only the minimum.

## Ownership rules (row level)

GatekeeperID answers "may this role call this route?". It does not answer "may this user see this record?". Keep that in the application:

- Create a dedicated route for "my own data", protected by a narrow permission, that ignores ids from the request and uses the signed-in user's `external_id`:

```java
@GetMapping("/employees/me")
@GatekeeperProtected(permission = GatekeeperPermissions.EMPLOYEES_READ_OWN, description = "Read own employee record")
public Employee me(@RequestHeader(HttpHeaders.AUTHORIZATION) String authorization) {
  String externalId = gatekeeper.me(bearer(authorization)).externalId();
  return employees.findByExternalId(externalId).orElseThrow();
}
```

- Keep the broad list (`GET /employees`) under a broad permission given only to the roles that may see everyone.
- Never trust an id or `external_id` sent by the client for ownership checks.

