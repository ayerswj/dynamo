# ~/.bashrc: sourced by bash for interactive non-login shells.
# Guard: exit immediately if not interactive.
[ -z "$PS1" ] && return

export LOG_LEVEL=info
export WORKER_THREADS=4
