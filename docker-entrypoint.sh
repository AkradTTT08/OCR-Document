#!/bin/sh
# Runs before the backend and the MCP server start (see Dockerfile.backend).
set -e

PT=/app/backend/playwright_tests
SEED=/opt/pw/seed
mkdir -p "$PT"

# Scripts and config from git: add new files and replace older ones in the volume.
# A file changed on the server after the image was built is kept (it is newer).
if [ -d "$SEED" ]; then
  cp -ru "$SEED"/. "$PT"/
fi

# Node packages always come from the image, so a rebuilt image reaches an existing volume.
if [ -e "$PT/node_modules" ] && [ ! -L "$PT/node_modules" ]; then
  rm -rf "$PT/node_modules"
fi
ln -sfn /opt/pw/node_modules "$PT/node_modules"

exec "$@"
