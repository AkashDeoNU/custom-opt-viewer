#!/bin/bash

# run-opt-pipeline.sh -- Automate collection of LLVM optimisation-remark YAML files
# and feed them through the parsing + analysing pipeline.
#
# Usage:
#   run-opt-pipeline.sh <input-root> [output-dir]
#
# Arguments:
#   input-root : Directory that will be searched recursively for *.opt.yaml files
#   output-dir : Directory where the pipeline results will be written. If omitted,
#                a new directory named "opt-analysis-<date>" will be created under
#                <input-root>.
#
# Requirements: parsing-yml-files.sh and analyzing-yml-files.sh must live next to
# this script or be accessible on PATH.

set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <input-root> [output-dir]" >&2
  exit 1
fi

input_root=$(realpath "$1")
output_dir=${2:-"$input_root/opt-analysis-$(date +%Y%m%d-%H%M%S)"}
output_dir=$(realpath "$output_dir")

mkdir -p "$output_dir"

echo "[1/3] Collecting *.opt.yaml files from $input_root to $output_dir ..."
find "$input_root" \( -path "$output_dir" -prune \) -o \( -type f -name '*.opt.yaml' -exec cp {} "$output_dir" \; \)

# The parsing script writes its outputs into the cwd, so we run it inside
# $output_dir. Assume it sits next to this script.
script_dir="$(cd -- "$(dirname "$0")" && pwd)"

pushd "$output_dir" >/dev/null

echo "[2/3] Parsing optimisation-remark YAML files ..."
"$script_dir/parsing-yml-files.sh"

echo "[3/3] Analysing parsed results ..."
"$script_dir/analyzing-yml-files.sh" "analyzing-"*.txt

popd >/dev/null

echo "Pipeline completed. Reports are in $output_dir"
