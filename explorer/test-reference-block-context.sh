#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 work/test_reference_block_context.py
python3 work/reference_block_context.py
python3 work/verify_reference_block_context.py
