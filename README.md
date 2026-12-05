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

## Project requirements

- Java 17+ and Spring Boot 3.5+
- A GatekeeperID account with a tenant (https://gatekeeperid.cloud)
- Python 3, for the endpoint listing script
