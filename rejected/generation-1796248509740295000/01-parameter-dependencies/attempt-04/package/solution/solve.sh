#!/bin/sh
set -eu
cd /app
git apply --ignore-whitespace --check /solution/reference.patch
git apply --ignore-whitespace /solution/reference.patch
