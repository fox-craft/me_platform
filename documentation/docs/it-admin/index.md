# IT administration

For the people who run the platform: architecture, deployment, monitoring, restarts, backups and single sign-on.

| I need to… | Go to |
|---|---|
| Understand the parts and how they talk | [Platform architecture](architecture.md) |
| See how it sits on a server, behind nginx and TLS | [Deployment architecture](deployment-architecture.md) |
| Install it on a server | [Deploying to a server](deploying.md) |
| Release a new version, or go back | [Updating and rolling back](updating.md) |
| Know whether it is healthy | [Monitoring](monitoring.md) |
| Restart a service or recover from a failure | [Restarting and recovering](restart-and-recovery.md) |
| Protect the data | [Backups and restore](backups.md) |
| Rotate keys and passwords | [Secrets and credentials](secrets.md) |
| Connect the institution's Microsoft sign-in | [Single sign-on](sso.md) |
| Run or fix KoboToolbox | [KoboToolbox operations](kobo-operations.md) |
| Diagnose a problem | [Troubleshooting](troubleshooting.md) |
| Run it on a laptop | [Local development](local-development.md) |
| Edit or rebuild these pages | [Documentation site](documentation-site.md) |

!!! info "Source of truth"
    The repository's `DEPLOYMENT.md` is the full production runbook with every command; these pages summarise and
    organise it by task. When they differ, `DEPLOYMENT.md` and the code win.
