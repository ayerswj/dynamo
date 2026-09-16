# /etc/profile.d/90-overrides.sh: tighten settings in production
if [ "$DEPLOY_ENV" = "production" ]; then
    export LOG_LEVEL=error
    export APP_CONFIG_DIR=/etc/webapp/config
fi
