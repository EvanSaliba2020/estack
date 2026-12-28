#!/usr/bin/env bash
set -euo pipefail

STACK_DIR="${AGENT_STACK_DIR:-$HOME/.agent-stack}"
PSTACK_REPO="https://github.com/backnotprop/pstack.git"

if [[ -d "$STACK_DIR/upstream-pstack/.git" ]]; then
  echo "Pulling latest upstream pstack ($PSTACK_REPO)..."
  git -C "$STACK_DIR/upstream-pstack" pull --ff-only
else
  echo "Cloning upstream pstack ($PSTACK_REPO) into $STACK_DIR/upstream-pstack..."
  git clone --depth 1 "$PSTACK_REPO" "$STACK_DIR/upstream-pstack"
fi

echo "Wiring stack and linking skills..."
"$STACK_DIR/install.sh"
