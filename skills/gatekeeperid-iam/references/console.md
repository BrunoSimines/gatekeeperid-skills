# What the user does in the console

Console: https://gatekeeperid.cloud (sign in with the tenant account). The console UI may be in Portuguese or English; screen names below are the ones shown in the menu.

## Credentials

**Dashboard → Start integration** ("Começar integração"), Java stack: ready YAML with `tenant-id`, `client-id` and the HMAC secret. Values go to environment variables, never to code.

## Approve the integration plan

After the application starts with dry-run off:

1. **Integration Plans:** a `PENDING` plan appears with the application name (`application-name`) and environment.
2. Open the plan: list of routes with method, path, permission and description.
3. **Approve all**, or select only the right routes and approve. Approved routes and their permissions become active in the tenant.
4. Reject if something is wrong; fixing the code and restarting produces another plan.

Changed a route, permission or description in code? The next startup produces a new plan that must be approved again. With no changes, the log shows `NO_CHANGES`.

## Create roles

**Roles:** create each agreed role (the name is the GK_ROLE value, e.g. `USER`, `ADMIN`) and tick its permissions. Permissions appear after the plan is approved.

The default sign-up role (`gk-role-default-register`) must exist.

## Users

**Users:** see end users and each one's GK_ROLE. For testing, have at least one user whose role has the permission and one whose role does not.

## Other useful screens

- **Permissions** and **Routes:** check what became active after approval.
- **Clients:** the application's redirect URIs.
- **Social Login:** Google credentials for social login.
