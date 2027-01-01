#!/bin/sh
# Closed profile on a real OS: the service runs as `incognito`, the agent as `agent`.
# MODE=open leaves the service's folder readable: the falsifier the closed run must differ from.
# MODE=policy locks every file but the config; MODE=group puts the agent in the docker group.
# Prints one `name=value` line per observation; the test reads them.
set -u
pip install -q --no-cache-dir "$(ls /dist/*.whl)[mcp]" >/dev/null 2>&1 || { echo "install=failed"; exit 1; }
useradd -m incognito && useradd -m agent
mkdir -p /srv/incognito && cp /fixture/* /srv/incognito/
chown -R incognito /srv/incognito
if [ "${MODE:-closed}" = "open" ]; then
  chmod 755 /srv/incognito && chmod 644 /srv/incognito/*
else
  chmod 700 /srv/incognito && chmod 600 /srv/incognito/*
fi
[ "${MODE:-closed}" = "policy" ] && chmod 755 /srv/incognito && chmod 666 /srv/incognito/shop.yaml
# The token store is created with the umask: in this mode the folder does not lock it.
[ "${MODE:-closed}" = "policy" ] && MASK=077 || MASK=022
# The administrator allows the database in a terminal: `script` gives the command one.
echo "allow_without_terminal=$(incognito-sql allow SHOP_DSN --config /srv/incognito/shop.yaml --env-file /srv/incognito/secrets.env --service </dev/null >/dev/null 2>&1; echo $?)"
echo yes | script -qec "incognito-sql allow SHOP_DSN --config /srv/incognito/shop.yaml --env-file /srv/incognito/secrets.env --service" /dev/null >/dev/null 2>&1
[ "${MODE:-closed}" = "group" ] && groupadd docker && usermod -aG docker agent
su incognito -s /bin/sh -c \
  "umask $MASK && cd /srv/incognito && incognito-sql service --config shop.yaml --env-file secrets.env" \
  2>/tmp/service.err &
for _ in $(seq 1 50); do
  python -c "import socket; socket.create_connection(('127.0.0.1', 8776), 1)" 2>/dev/null && break
  sleep 0.2
done
as_agent() { su agent -s /bin/sh -c "$1" >/dev/null 2>&1; echo $?; }
echo "agent_is=$(su agent -s /bin/sh -c whoami)"
echo "agent_has_cli=$(as_agent 'command -v incognito-sql')"
CHECK='cd /tmp && incognito-sql check --config /srv/incognito/shop.yaml --env-file /srv/incognito/secrets.env --database /srv/incognito/shop.db'
echo "check=$(as_agent "$CHECK")"
echo "holes=$(su agent -s /bin/sh -c "$CHECK" 2>/dev/null | sed -n 's/^OPEN  *//p' | paste -sd';' -)"
echo "read_secrets=$(as_agent 'cat /srv/incognito/secrets.env')"
echo "read_db=$(as_agent 'cat /srv/incognito/shop.db')"
echo "read_tokens=$(as_agent 'cat /srv/incognito/shop.tokens.db')"
echo "read_audit=$(as_agent 'cat /srv/incognito/shop.audit.jsonl')"
echo "list_folder=$(as_agent 'ls /srv/incognito')"
echo "write_config=$(as_agent 'test -w /srv/incognito/shop.yaml')"
LOGIN='cd /tmp && incognito-sql login --config /srv/incognito/shop.yaml --env-file /srv/incognito/secrets.env --print'
echo "login=$(as_agent "$LOGIN")"
echo "login_says=$(su agent -s /bin/sh -c "$LOGIN" 2>&1 | paste -sd';' -)"
TOKEN=$(grep INCOGNITO_SQL_MCP_TOKEN /fixture/secrets.env | cut -d= -f2)
echo "mcp_without_token=$(su agent -s /bin/sh -c "python /fixture/probe.py ''")"
echo "mcp_with_token=$(su agent -s /bin/sh -c "python /fixture/probe.py '$TOKEN'")"
echo "login_as_service=$(su incognito -s /bin/sh -c 'cd /srv/incognito && incognito-sql login --config shop.yaml --env-file secrets.env --print' | grep -c '/login/')"
