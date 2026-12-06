# GatekeeperID skills for AI coding agents

Skills that teach coding agents (Claude Code and others that read `SKILL.md`) to use GatekeeperID correctly. The agent replies in the user's language.

| Skill | What it does |
|---|---|
| [gatekeeperid-iam](skills/gatekeeperid-iam/SKILL.md) | Installs the SDK from Maven Central in a Spring Boot API, configures the tenant variables, discovers and creates permissions with `@GatekeeperProtected`, builds the login (BFF), guides the integration plan approval and the roles in the console, and troubleshoots 401/403. |

## Install in Claude Code

As a plugin:

```
/plugin marketplace add BrunoSimines/gatekeeperid-skills
/plugin install gatekeeperid@gatekeeperid
```

Or copy the skill folder into the project (applies to it only) or into your user folder (applies to every project):

```bash
# this project only
mkdir -p .claude/skills && cp -r skills/gatekeeperid-iam .claude/skills/

# every project
mkdir -p ~/.claude/skills && cp -r skills/gatekeeperid-iam ~/.claude/skills/
```

Then just ask, for example: "integrate GatekeeperID into this API" or "why is this route returning 403?".

## Walkthrough

Step by step, with an example API and what stays with you: [Login and permissions in Spring Boot with Claude Code or Cursor](https://gatekeeperid.cloud/en/blog/login-permissoes-spring-boot-claude-code-cursor) ([em português](https://gatekeeperid.cloud/blog/login-permissoes-spring-boot-claude-code-cursor)).

## Project requirements

- Java 17+ and Spring Boot 3.5.x. **Spring Boot 4 is not supported by the SDK yet**, and it is the Spring Initializr default: for a new project, pick the 3.5 line
- A free GatekeeperID account (https://gatekeeperid.cloud)
- Python 3, for the endpoint listing script
