#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 work/test_reference_path_constraints.py
python3 work/test_reference_groups.py
python3 work/reference_full_paths.py
python3 work/verify_reference_full_paths.py
