#!/usr/bin/env bash
# Pre-flight: verify key, model list and tool calling BEFORE the demo.
set -euo pipefail
: "${AIG_API_KEY:?export AIG_API_KEY first}"
BASE=${AIG_BASE_URL:-https://ai.aiven.io/v1}
echo "== models granted to this key =="
curl -sS "$BASE/models" -H "Authorization: Bearer $AIG_API_KEY" | python3 -c \
 'import sys,json; [print(m["id"]) for m in json.load(sys.stdin)["data"]]'
echo "== router hello =="
curl -sS "$BASE/chat/completions" -H "Authorization: Bearer $AIG_API_KEY" \
 -H "Content-Type: application/json" \
 -d '{"model":"aiven-model","messages":[{"role":"user","content":"Say hello"}]}'
echo; echo "== tool-calling check on chosen model =="
curl -sS "$BASE/chat/completions" -H "Authorization: Bearer $AIG_API_KEY" \
 -H "Content-Type: application/json" \
 -d "{\"model\":\"${AIG_MODEL:-aiven-model}\",\"messages\":[{\"role\":\"user\",\"content\":\"Call the ping tool\"}],\"tools\":[{\"type\":\"function\",\"function\":{\"name\":\"ping\",\"description\":\"ping\",\"parameters\":{\"type\":\"object\",\"properties\":{}}}}],\"tool_choice\":\"auto\"}"
echo
