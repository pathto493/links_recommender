#!/usr/bin/env zsh
# ==============================================================================
# Eagles Wing ML Recommendation Lab - Rebuild Index (.command)
# Double-click in Finder or run from Terminal after updating the YouTube CSV.
# ==============================================================================
set -e

PROJECT_ROOT="${0:A:h}"
cd "${PROJECT_ROOT}"

CSV_PATH="${1:-${PROJECT_ROOT}/YoutubeLinksWithInfo - Sheet1.csv}"
DEVICE="${2:-cpu}"

pause_on_exit() {
    local exit_code=$?
    echo ""
    if [[ $exit_code -ne 0 ]]; then
        echo "❌ Rebuild failed with exit code ${exit_code}."
    else
        echo "✅ Done! Reminder: restart the local server (if running), or commit & push the CSV and artifacts/ to update deployments."
    fi
    if [[ -t 0 && -z "${NO_PAUSE:-}" ]]; then
        echo "Press any key to close..."
        read -k 1 -s
    fi
}
trap pause_on_exit EXIT

echo "=================================================="
echo "🦅 Rebuilding Eagles Wing ML Recommendation Index"
echo "=================================================="
echo "Project Directory: ${PROJECT_ROOT}"
echo "Source CSV:        ${CSV_PATH}"
echo "Device:            ${DEVICE}"
echo ""

# 1. Verify source CSV exists
if [[ ! -f "${CSV_PATH}" ]]; then
    echo "❌ Error: CSV file not found at ${CSV_PATH}" >&2
    exit 1
fi

# 2. Verify or initialize virtual environment
VENV_DIR="${PROJECT_ROOT}/.venv"
if [[ ! -d "${VENV_DIR}" ]]; then
    echo "⚠️  Virtual environment not found at ${VENV_DIR}"
    if command -v python3 >/dev/null 2>&1; then
        echo "Creating virtual environment and installing dependencies..."
        python3 -m venv "${VENV_DIR}"
        "${VENV_DIR}/bin/pip" install --upgrade pip
        "${VENV_DIR}/bin/pip" install -r "${PROJECT_ROOT}/requirements.txt"
    else
        echo "❌ Error: python3 is not installed or not in PATH." >&2
        exit 1
    fi
fi

PYTHON_BIN="${VENV_DIR}/bin/python"

# 3. Record previous video count (if manifest exists)
if [[ -f "${PROJECT_ROOT}/artifacts/manifest.json" ]]; then
    PREV_COUNT=$("${PYTHON_BIN}" -c 'import json, pathlib; print(json.loads(pathlib.Path("artifacts/manifest.json").read_text(encoding="utf-8")).get("video_count", "unknown"))' 2>/dev/null || echo "unknown")
    echo "Previous indexed videos: ${PREV_COUNT}"
fi

# 4. Rebuild embeddings, catalog, and manifest
echo ""
echo "🔨 Running build_index.py..."
"${PYTHON_BIN}" "${PROJECT_ROOT}/build_index.py" --csv "${CSV_PATH}" --device "${DEVICE}"

# 5. Print updated summary
NEW_COUNT=$("${PYTHON_BIN}" -c 'import json, pathlib; print(json.loads(pathlib.Path("artifacts/manifest.json").read_text(encoding="utf-8")).get("video_count", "unknown"))')
NEW_SHA=$("${PYTHON_BIN}" -c 'import json, pathlib; print(json.loads(pathlib.Path("artifacts/manifest.json").read_text(encoding="utf-8")).get("catalog_sha256", "")[:16])')
echo ""
echo "Updated indexed videos:  ${NEW_COUNT}"
echo "Catalog version (SHA):   ${NEW_SHA}"

# 6. Verify artifacts & app with unit tests
echo ""
echo "🧪 Verifying rebuilt artifacts with unit tests..."
"${PYTHON_BIN}" -m unittest discover -s "${PROJECT_ROOT}/tests" -v
