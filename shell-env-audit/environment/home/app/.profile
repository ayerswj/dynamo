# ~/.profile: sourced by sh and by bash ONLY when ~/.bash_profile does not exist.
# Because ~/.bash_profile exists for this user, bash will NOT source this file.
export JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64
export DATABASE_URL=postgresql://localhost:5432/legacy_db
export WORKER_THREADS=2
