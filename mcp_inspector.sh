#!/bin/bash

npx @modelcontextprotocol/inspector --cli http://localhost:8000/mcp --transport http --method tools/list

npx @modelcontextprotocol/inspector \
  --cli http://localhost:8000/mcp \
  --transport http \
  --method tools/call \
  --tool-name new_note \
  --tool-arg 'conversation=[{"role":"AI","text":"hello"},{"role":"User","text":"hello"}]' \
  --header "Authorization: Bearer $your_bearer_token"
