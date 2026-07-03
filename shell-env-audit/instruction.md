# Shell Environment Audit

The directory `/app/env-configs/` contains the shell initialization files for a Linux web application server. These files are also installed at their canonical locations within this container:

- `/etc/profile` and `/etc/profile.d/*.sh`
- `/etc/bash.bashrc`
- `/home/app/.bash_profile`, `/home/app/.bashrc`, `/home/app/.profile`
- `/services/webapp.env`, `/services/worker.env`
- `/services/start-webapp.sh`, `/services/start-worker.sh`

Your task is to determine the **effective value** of seven environment variables in each of five distinct execution contexts, and write the results to `/app/audit.json`.

## Execution Contexts

Assume each context begins from a **completely clean environment** (no environment variables pre-set) unless the initialization files themselves introduce them.

| Context key | Description |
|---|---|
| `login_interactive` | Login interactive bash shell as user `app` (HOME=/home/app) |
| `non_login_interactive` | Non-login interactive bash shell as user `app` |
| `non_interactive_script` | Non-interactive, non-login bash script with `BASH_ENV=/etc/bash.bashrc` set before the script runs; user `app` |
| `webapp_service` | Process launched by executing `/services/start-webapp.sh` directly (no shell init files are sourced automatically) |
| `worker_service` | Process launched by executing `/services/start-worker.sh` directly (no shell init files are sourced automatically) |

## Variables to Report

For each context, report the string value of these seven variables:

`JAVA_HOME`, `APP_HOME`, `APP_CONFIG_DIR`, `LOG_LEVEL`, `DATABASE_URL`, `WORKER_THREADS`, `DEPLOY_ENV`

Use an **empty string** for any variable that is unset or empty in that context.

## Output

Write `/app/audit.json` with exactly this structure:

```json
{
  "contexts": {
    "login_interactive": {
      "JAVA_HOME": "...",
      "APP_HOME": "...",
      "APP_CONFIG_DIR": "...",
      "LOG_LEVEL": "...",
      "DATABASE_URL": "...",
      "WORKER_THREADS": "...",
      "DEPLOY_ENV": "..."
    },
    "non_login_interactive": { "...": "..." },
    "non_interactive_script": { "...": "..." },
    "webapp_service": { "...": "..." },
    "worker_service": { "...": "..." }
  }
}
```
