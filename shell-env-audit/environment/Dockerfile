FROM python:3.12-slim@sha256:423ed6ab25b1921a477529254bfeeabf5855151dc2c3141699a1bfc852199fbf

RUN pip install --no-cache-dir pytest==8.4.1 pytest-json-ctrf==0.3.5

# Create the app user (HOME=/home/app)
RUN useradd -m -s /bin/bash app

# Install shell init files at their canonical paths
COPY etc/profile /etc/profile
COPY etc/bash.bashrc /etc/bash.bashrc
COPY etc/profile.d/10-paths.sh /etc/profile.d/10-paths.sh
COPY etc/profile.d/20-java.sh  /etc/profile.d/20-java.sh
COPY etc/profile.d/50-app.sh   /etc/profile.d/50-app.sh
COPY etc/profile.d/90-overrides.sh /etc/profile.d/90-overrides.sh

COPY home/app/.bash_profile /home/app/.bash_profile
COPY home/app/.bashrc       /home/app/.bashrc
COPY home/app/.profile      /home/app/.profile
RUN chown app:app /home/app/.bash_profile /home/app/.bashrc /home/app/.profile

COPY services/webapp.env       /services/webapp.env
COPY services/worker.env       /services/worker.env
COPY services/start-webapp.sh  /services/start-webapp.sh
COPY services/start-worker.sh  /services/start-worker.sh
RUN chmod +x /services/start-webapp.sh /services/start-worker.sh

# Mirror all configs into /app/env-configs/ for the agent to inspect
RUN mkdir -p /app/env-configs/etc/profile.d \
             /app/env-configs/home/app \
             /app/env-configs/services

COPY etc/profile                    /app/env-configs/etc/profile
COPY etc/bash.bashrc                /app/env-configs/etc/bash.bashrc
COPY etc/profile.d/10-paths.sh      /app/env-configs/etc/profile.d/10-paths.sh
COPY etc/profile.d/20-java.sh       /app/env-configs/etc/profile.d/20-java.sh
COPY etc/profile.d/50-app.sh        /app/env-configs/etc/profile.d/50-app.sh
COPY etc/profile.d/90-overrides.sh  /app/env-configs/etc/profile.d/90-overrides.sh
COPY home/app/.bash_profile         /app/env-configs/home/app/.bash_profile
COPY home/app/.bashrc               /app/env-configs/home/app/.bashrc
COPY home/app/.profile              /app/env-configs/home/app/.profile
COPY services/webapp.env            /app/env-configs/services/webapp.env
COPY services/worker.env            /app/env-configs/services/worker.env
COPY services/start-webapp.sh       /app/env-configs/services/start-webapp.sh
COPY services/start-worker.sh       /app/env-configs/services/start-worker.sh

WORKDIR /app
