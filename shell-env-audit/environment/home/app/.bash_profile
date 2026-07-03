# ~/.bash_profile: sourced by bash for login shells.
# Sources .bashrc to share interactive settings, then adds login-only vars.
if [ -f "$HOME/.bashrc" ]; then
    . "$HOME/.bashrc"
fi
export PATH=$PATH:$APP_HOME/bin:/home/app/.local/bin
export DATABASE_URL=postgresql://localhost:5432/webapp_dev
