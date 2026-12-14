# Login, sign-up and session (BFF)

The SDK does not publish auth routes. The user's API exposes its own and delegates to `GatekeeperAuthService` (package `cloud.gatekeeper.spring`), which the starter registers as a bean. DTOs live in `cloud.gatekeeper.sdk.dto`.

These routes are **public** (no `@GatekeeperProtected`), except the ones that need a signed-in user.

## Minimal controller

```java
@RestController
@RequestMapping("/auth")
public class AuthController {

  private final GatekeeperAuthService gatekeeper;

  public AuthController(GatekeeperAuthService gatekeeper) {
    this.gatekeeper = gatekeeper;
  }

  @PostMapping("/login")
  public AuthSessionResponse login(@RequestBody LoginRequest request) {
    return gatekeeper.login(request);
  }

  @PostMapping("/register")
  public RegisterResponse register(@RequestBody RegisterRequest request) {
    return gatekeeper.register(request);
  }

  @PostMapping("/refresh")
  public AuthSessionResponse refresh(@RequestBody RefreshTokenRequest request) {
    return gatekeeper.refresh(request);
  }

  @PostMapping("/logout")
  public void logout(@RequestBody LogoutRequest request) {
    gatekeeper.logout(request);
  }

  @GetMapping("/me")
  @GatekeeperProtected(permission = GatekeeperPermissions.SESSION_USE, description = "Signed-in user data")
  public MeResponse me(@RequestHeader(HttpHeaders.AUTHORIZATION) String authorization) {
    return gatekeeper.me(bearer(authorization));
  }

  private static String bearer(String authorization) {
    return authorization.startsWith("Bearer ") ? authorization.substring(7).trim() : authorization.trim();
  }
}
```

`login`, `refresh` and `exchangeSocialCode` return `AuthSessionResponse`, always in snake_case:

```json
{ "access_token": "...", "refresh_token": "...", "expires_in": 300, "external_id": "gk-..." }
```

## external_id: linking your user to GatekeeperID

`external_id` (attribute `GK_EXTERNAL_ID`) is the key that links the user in the application's database to the user in GatekeeperID. GatekeeperID holds login, password and GK_ROLE. The application holds the rest, keyed by `external_id`. It comes back in `login`, `refresh`, `exchangeSocialCode` and `me`.

Who sets it:

| Option | When | How |
|---|---|---|
| The application | It already has users, or wants its own id as the key | Pass the id in `RegisterRequest.externalId` |
| GatekeeperID (SDK) | New application, no users table yet | Pass `null`; the SDK generates `gk-{uuid}` (needs `gatekeeper.auth.auto-generate-external-id: true`, the default). Store the returned value |
| GatekeeperID (Google) | User's first sign-in with Google | Created from the Google account id. Read it from `me()` and create the local record on first login |

Rules:

- **Unique in the tenant.** GatekeeperID does not reject a duplicate. With two users on the same value, `updateUserGkRole` acts on one of them.
- **Stable.** Do not change it after the user exists. An admin can edit it in the console, but the application's records stay on the old value.
- **Never from the request.** For "my own data", take it from `me()` with the user's token, never from a body or query parameter.

## Sign-up

`RegisterRequest(email, password, externalId, name, lastName, gkRole)`. `gkRole` may be `null`: the SDK applies `gk-role-default-register`. For `externalId`, see the table above.

**The application sets the id** (it already has a users table):

```java
User user = users.create(body.email(), body.firstName(), body.lastName()); // id from the application
gatekeeper.register(new RegisterRequest(
    body.email(), body.password(), user.getId().toString(), body.firstName(), body.lastName(), null));
```

If GatekeeperID rejects the sign-up (e-mail already in use, weak password), undo the local insert, or create the local user only after `register` succeeds.

**GatekeeperID generates the id** (new application):

```java
RegisterResponse gk = gatekeeper.register(
    new RegisterRequest(body.email(), body.password(), null, body.firstName(), body.lastName(), null));
profiles.create(gk.externalId(), body.address()); // column external_id, unique
```

**Existing users** (migration): create each one in GatekeeperID with `externalId` = their current id. The application's tables do not change.

## Change a user's role

From the backend (e.g. the application's admin screen). It revokes the user's active sessions:

```java
gatekeeper.updateUserGkRole(externalId, "ADMIN");
```

## Password

```java
@PostMapping("/password/forgot")
public ForgotPasswordResponse forgot(@RequestBody ForgotPasswordRequest request) {
  return gatekeeper.forgotPassword(request);   // optional redirectUri: returns to the app after the reset
}

@PostMapping("/password/reset")
public ResetPasswordResponse reset(@RequestBody ResetPasswordRequest request) {
  return gatekeeper.resetPassword(request);
}

@PostMapping("/password/change")
public ChangePasswordResponse change(@RequestHeader(HttpHeaders.AUTHORIZATION) String authorization,
                                     @RequestBody ChangePasswordRequest request) {
  return gatekeeper.changePassword(bearer(authorization), request);
}
```

Delete one's own account: `gatekeeper.deleteAccount(token, new DeleteAccountRequest(...))` (requires the password).

## Google login

1. In the console, under **Social Login**, the user registers the Google credentials of their own project.
2. In the API:

```java
@GetMapping("/social/{provider}/start")
public SocialLoginStartResponse socialStart(@PathVariable String provider,
                                            @RequestParam String redirectUri,
                                            @RequestParam(required = false) String state) {
  return gatekeeper.startSocialLogin(provider, redirectUri, state);
}

@PostMapping("/social/{provider}/exchange")
public AuthSessionResponse socialExchange(@PathVariable String provider,
                                          @RequestBody Map<String, String> body) {
  return gatekeeper.exchangeSocialCode(provider, body.get("code"));
}
```

The front end calls `start`, redirects to the returned URL and, on return, sends the `code` to `exchange`. The provider is `google`.

After `exchange`, call `me()` with the new token and look up the local record by `externalId()`. If none exists, it is the user's first Google sign-in: create the record now. A user who already had an e-mail and password account keeps their `external_id` when they sign in with Google for the first time.

## Errors

The SDK throws `GatekeeperException` (with `errorCode()` and `httpStatus()`). At least handle `INVALID_CREDENTIALS` on login to return a friendly message without revealing whether the email exists.
