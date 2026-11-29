#!/bin/sh
# Build the deck: pptxgenjs from ./node_modules, theme applied by the pptx skill helper, then the notes fix.
set -e
cd "$(dirname "$0")"
NODE_PATH="$PWD/node_modules" PPTX_SKILL="${PPTX_SKILL:-/Users/leenabdallah/Library/Application Support/Claude/local-agent-mode-sessions/skills-plugin/0cdf922a-cb18-4447-b4b5-ed2fd7068981/3ab8089b-a3d8-431c-8836-4354f1568820/skills/pptx}" node build_deck.js
python3 fix_notes.py ../AISecLab-Areas-1-4.pptx
