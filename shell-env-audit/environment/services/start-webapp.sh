#!/bin/bash
# Webapp service entrypoint.
# No shell init files are sourced automatically by this script.
set -a
source /services/webapp.env
set +a
exec java -jar /opt/webapp/webapp.jar "$@"
