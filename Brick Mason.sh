#!/bin/sh
set -eu
cd "$(dirname "$0")/brick-mason"
exec python3 -B ./brick_mason.py >> ./last-run.log 2>&1
