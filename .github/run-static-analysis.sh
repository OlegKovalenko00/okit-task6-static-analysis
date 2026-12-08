#!/usr/bin/env bash
set -euo pipefail

report=${1:-static-analysis.md}
printf '# Статический анализ и тесты\n' > "$report"

check_black() {
    local file status=0
    shopt -s globstar
    for file in src/**/*.py tests/**/*.py vulture_whitelist.py; do
        printf '$ black --check --diff %q\n' "$file"
        black --check --diff "$file" || status=$?
    done
    return "$status"
}

run() {
    local name=$1 status=0
    shift
    {
        printf '\n## %s\n\n```text\n$' "$name"
        printf ' %q' "$@"
        printf '\n'
    } >> "$report"
    "$@" 2>&1 | tee -a "$report" || status=$?
    printf '\nКод возврата %d\n```\n' "$status" >> "$report"
    return "$status"
}

run '1. Black' check_black
run '2. Flake8' flake8 src --extend-ignore=CCR001
run '3. Когнитивная сложность' flake8 src --select=CCR001 --max-cognitive-complexity=7
run '4. Pyrefly' pyrefly check --config pyrefly.toml
run '5. Vulture' vulture src vulture_whitelist.py
run '6. Bandit' bandit -r src
run '7. Pytest' python -m pytest -q
