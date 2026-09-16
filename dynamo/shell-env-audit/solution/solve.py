#!/usr/bin/env python3
"""
Reference solution: simulate each bash execution context and capture
the effective environment variable values.

Key bash sourcing rules applied:
  login+interactive  : /etc/profile -> /etc/profile.d/*.sh -> ~/.bash_profile
                       .bash_profile sources ~/.bashrc; PS1 is set so the
                       interactive guard '[ -z "$PS1" ] && return' passes.
  non-login+interactive : /etc/bash.bashrc -> ~/.bashrc (PS1 set)
  non-interactive (BASH_ENV) : only BASH_ENV file is sourced; no ~/.bashrc
                                because the interactive guard fires (no PS1).
  service contexts   : only what the entrypoint script explicitly sources.
"""

import json
import subprocess

VARS = [
    "JAVA_HOME",
    "APP_HOME",
    "APP_CONFIG_DIR",
    "LOG_LEVEL",
    "DATABASE_URL",
    "WORKER_THREADS",
    "DEPLOY_ENV",
]

# Minimal clean environment: just enough for bash to run.
CLEAN_ENV = {"PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"}


def capture(script: str, extra_env: dict | None = None) -> dict:
    """
    Run `script` in a clean bash (--noprofile --norc) and return a dict of
    variable name -> value for each name in VARS.  Empty string means unset.
    """
    env = dict(CLEAN_ENV)
    if extra_env:
        env.update(extra_env)

    # Emit each variable on its own tagged line so parsing is unambiguous.
    capture_lines = "\n".join(
        f'printf "VAR:{v}=%s\\n" "${{{v}}}"' for v in VARS
    )
    full_script = f"set +e\n{script}\n{capture_lines}"

    r = subprocess.run(
        ["bash", "--noprofile", "--norc", "-c", full_script],
        capture_output=True,
        text=True,
        env=env,
    )

    out: dict[str, str] = {}
    for line in r.stdout.splitlines():
        if line.startswith("VAR:"):
            k, _, v = line[4:].partition("=")
            if k in VARS:
                out[k] = v

    return {v: out.get(v, "") for v in VARS}


# ------------------------------------------------------------------
# Context 1: login_interactive
#   /etc/profile runs all /etc/profile.d/*.sh (alpha order).
#   Then ~/.bash_profile is sourced; it sources ~/.bashrc.
#   PS1 must be non-empty before .bash_profile so .bashrc's guard passes.
# ------------------------------------------------------------------
ctx_login = capture(
    """
source /etc/profile
export PS1='$ '
export HOME=/home/app
source /home/app/.bash_profile
"""
)

# ------------------------------------------------------------------
# Context 2: non_login_interactive
#   /etc/bash.bashrc is sourced, then ~/.bashrc (interactive, PS1 set).
# ------------------------------------------------------------------
ctx_non_login = capture(
    """
source /etc/bash.bashrc
export PS1='$ '
source /home/app/.bashrc
"""
)

# ------------------------------------------------------------------
# Context 3: non_interactive_script (BASH_ENV=/etc/bash.bashrc)
#   Only /etc/bash.bashrc is sourced via BASH_ENV.
#   ~/.bashrc is NOT sourced: the interactive guard fires because PS1 is unset.
# ------------------------------------------------------------------
ctx_non_interactive = capture(
    """
source /etc/bash.bashrc
"""
)

# ------------------------------------------------------------------
# Context 4: webapp_service
#   /services/start-webapp.sh: set -a; source webapp.env; set +a; exec ...
#   Fresh environment; only webapp.env variables are set.
# ------------------------------------------------------------------
ctx_webapp = capture(
    """
set -a
source /services/webapp.env
set +a
"""
)

# ------------------------------------------------------------------
# Context 5: worker_service
#   /services/start-worker.sh: set -a; source worker.env; set +a;
#   then WORKER_THREADS=$((WORKER_THREADS * 2)); exec ...
# ------------------------------------------------------------------
ctx_worker = capture(
    """
set -a
source /services/worker.env
set +a
WORKER_THREADS=$((WORKER_THREADS * 2))
export WORKER_THREADS
"""
)

audit = {
    "contexts": {
        "login_interactive": ctx_login,
        "non_login_interactive": ctx_non_login,
        "non_interactive_script": ctx_non_interactive,
        "webapp_service": ctx_webapp,
        "worker_service": ctx_worker,
    }
}

with open("/app/audit.json", "w") as f:
    json.dump(audit, f, indent=2)

print("wrote /app/audit.json")
