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

## Sign-up

`RegisterRequest(email, password, externalId, name, lastName, gkRole)`. `externalId` and `gkRole` may be `null`: the SDK applies `gk-role-default-register` and generates the `external_id`.

If the application has its own profile (address, phone, preferences), sign up in GatekeeperID first and store the profile in the application's database with the returned `external_id`:

```java
RegisterResponse gk = gatekeeper.register(
    new RegisterRequest(body.email(), body.password(), null, body.firstName(), body.lastName(), null));
profiles.create(gk.externalId(), body.address());
```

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

## Errors

The SDK throws `GatekeeperException` (with `errorCode()` and `httpStatus()`). At least handle `INVALID_CREDENTIALS` on login to return a friendly message without revealing whether the email exists.
