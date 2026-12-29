#!/usr/bin/env bash
# Installs each given package file into a new virtual environment, and runs the tests against it.
set -euo pipefail

repo="$(cd "$(dirname "$0")/.." && pwd)"

for package in "$@"; do
  echo "== $package"
  package="$(realpath "$package")"
  # outside of the repository, so that the tests import the installed package
  dir="$(mktemp -d)"
  python -m venv "$dir/venv"
  "$dir/venv/bin/pip" install --quiet "$package"
  (
    cd "$dir"
    venv/bin/python -c '
import importlib.util, sys
if importlib.util.find_spec("tests"):
    sys.exit("The package installs the tests")
'
    venv/bin/pip install --quiet -r "$repo/test_requirements.txt"
    cp -r "$repo/tests" tests
    venv/bin/python -m pytest -q tests
    venv/bin/python -c 'import py_range_parse; print(py_range_parse.__file__)'
  )
done
