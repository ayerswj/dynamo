# /etc/profile.d/50-app.sh: webapp application environment
export APP_HOME=/opt/webapp
export APP_CONFIG_DIR=${APP_HOME}/config
export LOG_LEVEL=warn
export DEPLOY_ENV=${DEPLOY_ENV:-staging}
