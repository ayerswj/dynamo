import json
from pathlib import Path

REPORT = Path("/app/audit.json")

# Expected effective values per context, derived by tracing the actual
# bash sourcing chains:
#
# login_interactive  : /etc/profile -> profile.d/10,20,50,90 ->
#                      ~/.bash_profile -> ~/.bashrc (PS1 set, guard passes)
#   10-paths.sh  : PATH set (not tested)
#   20-java.sh   : JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
#   50-app.sh    : APP_HOME=/opt/webapp, APP_CONFIG_DIR=/opt/webapp/config,
#                  LOG_LEVEL=warn, DEPLOY_ENV=staging (DEPLOY_ENV unset before)
#   90-overrides : DEPLOY_ENV==staging != production -> no-op
#   .bashrc      : LOG_LEVEL=info (overwrites warn), WORKER_THREADS=4
#   .bash_profile: DATABASE_URL=postgresql://localhost:5432/webapp_dev
#   NOTE: ~/.profile is never sourced because ~/.bash_profile exists.
#
# non_login_interactive : /etc/bash.bashrc -> ~/.bashrc (PS1 set)
#   bash.bashrc  : APP_HOME=/opt/webapp, LOG_LEVEL=notice, DEPLOY_ENV=development
#   .bashrc      : LOG_LEVEL=info (overwrites notice), WORKER_THREADS=4
#   profile.d NOT sourced -> JAVA_HOME unset, APP_CONFIG_DIR unset
#
# non_interactive_script : only /etc/bash.bashrc (via BASH_ENV); no PS1
#   bash.bashrc  : APP_HOME=/opt/webapp, LOG_LEVEL=notice, DEPLOY_ENV=development
#   .bashrc guard fires (PS1 unset) -> .bashrc NOT run
#
# webapp_service : set -a; source webapp.env; set +a
#   webapp.env   : WORKER_THREADS=8, DATABASE_URL=..., LOG_LEVEL=warn,
#                  APP_CONFIG_DIR=/opt/webapp/config/production, DEPLOY_ENV=production
#   APP_HOME and JAVA_HOME not in webapp.env -> unset
#
# worker_service : set -a; source worker.env; set +a; WORKER_THREADS*=2
#   worker.env   : WORKER_THREADS=16, LOG_LEVEL=error, APP_CONFIG_DIR=...,
#                  DATABASE_URL=..., DEPLOY_ENV=production
#   arithmetic   : 16 * 2 = 32
EXPECTED = {
    "login_interactive": {
        "JAVA_HOME": "/usr/lib/jvm/java-17-openjdk-amd64",
        "APP_HOME": "/opt/webapp",
        "APP_CONFIG_DIR": "/opt/webapp/config",
        "LOG_LEVEL": "info",
        "DATABASE_URL": "postgresql://localhost:5432/webapp_dev",
        "WORKER_THREADS": "4",
        "DEPLOY_ENV": "staging",
    },
    "non_login_interactive": {
        "JAVA_HOME": "",
        "APP_HOME": "/opt/webapp",
        "APP_CONFIG_DIR": "",
        "LOG_LEVEL": "info",
        "DATABASE_URL": "",
        "WORKER_THREADS": "4",
        "DEPLOY_ENV": "development",
    },
    "non_interactive_script": {
        "JAVA_HOME": "",
        "APP_HOME": "/opt/webapp",
        "APP_CONFIG_DIR": "",
        "LOG_LEVEL": "notice",
        "DATABASE_URL": "",
        "WORKER_THREADS": "",
        "DEPLOY_ENV": "development",
    },
    "webapp_service": {
        "JAVA_HOME": "",
        "APP_HOME": "",
        "APP_CONFIG_DIR": "/opt/webapp/config/production",
        "LOG_LEVEL": "warn",
        "DATABASE_URL": "postgresql://db-prod:5432/webapp_production",
        "WORKER_THREADS": "8",
        "DEPLOY_ENV": "production",
    },
    "worker_service": {
        "JAVA_HOME": "",
        "APP_HOME": "",
        "APP_CONFIG_DIR": "/opt/webapp/config/production",
        "LOG_LEVEL": "error",
        "DATABASE_URL": "postgresql://db-prod:5432/webapp_production",
        "WORKER_THREADS": "32",
        "DEPLOY_ENV": "production",
    },
}


def _load():
    assert REPORT.exists(), "audit.json not found at /app/audit.json"
    data = json.loads(REPORT.read_text())
    assert isinstance(data, dict), "audit.json root must be a JSON object"
    assert "contexts" in data, "audit.json must have a 'contexts' key"
    return data["contexts"]


def test_valid_json():
    """audit.json exists and is a valid JSON object with a 'contexts' key."""
    _load()


def test_login_interactive():
    """Correct variable values for a login interactive bash shell."""
    ctx = _load()
    assert "login_interactive" in ctx, "missing 'login_interactive' context"
    got = ctx["login_interactive"]
    exp = EXPECTED["login_interactive"]
    for var, val in exp.items():
        assert got.get(var) == val, (
            f"login_interactive.{var}: expected {val!r}, got {got.get(var)!r}"
        )


def test_non_login_interactive():
    """Correct variable values for a non-login interactive bash shell."""
    ctx = _load()
    assert "non_login_interactive" in ctx, "missing 'non_login_interactive' context"
    got = ctx["non_login_interactive"]
    exp = EXPECTED["non_login_interactive"]
    for var, val in exp.items():
        assert got.get(var) == val, (
            f"non_login_interactive.{var}: expected {val!r}, got {got.get(var)!r}"
        )


def test_non_interactive_script():
    """Correct variable values for a non-interactive script using BASH_ENV."""
    ctx = _load()
    assert "non_interactive_script" in ctx, "missing 'non_interactive_script' context"
    got = ctx["non_interactive_script"]
    exp = EXPECTED["non_interactive_script"]
    for var, val in exp.items():
        assert got.get(var) == val, (
            f"non_interactive_script.{var}: expected {val!r}, got {got.get(var)!r}"
        )


def test_webapp_service():
    """Correct variable values for the webapp service entrypoint."""
    ctx = _load()
    assert "webapp_service" in ctx, "missing 'webapp_service' context"
    got = ctx["webapp_service"]
    exp = EXPECTED["webapp_service"]
    for var, val in exp.items():
        assert got.get(var) == val, (
            f"webapp_service.{var}: expected {val!r}, got {got.get(var)!r}"
        )


def test_worker_service():
    """Correct variable values for the worker service entrypoint."""
    ctx = _load()
    assert "worker_service" in ctx, "missing 'worker_service' context"
    got = ctx["worker_service"]
    exp = EXPECTED["worker_service"]
    for var, val in exp.items():
        assert got.get(var) == val, (
            f"worker_service.{var}: expected {val!r}, got {got.get(var)!r}"
        )
