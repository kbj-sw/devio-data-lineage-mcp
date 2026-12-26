#!/usr/bin/env bash
# 影響調査の質問を Claude Code（ヘッドレス）に投げる。空のディレクトリで実行し、手元の SQLX は読ませない。
#   GCP_PROJECT=<プロジェクトID> ./run_claude.sh mcp|bq <出力名>
#   mcp: データリネージの MCP サーバーだけを使う / bq: bq コマンドだけを使う
set -euo pipefail

MODE=$1
NAME=$2
HERE=$(cd "$(dirname "$0")" && pwd)
RUN_DIR=$(mktemp -d)

export GCP_PROJECT CLOUDSDK_CORE_PROJECT=$GCP_PROJECT
export ENABLE_CLAUDEAI_MCP_SERVERS=false

PROMPT="BigQuery の ${GCP_PROJECT}.sales_graph_demo.raw_orders（asia-northeast1）の coupon_amount 列の値を、税抜から税込に変える予定です。影響を受けるテーブル・ビュー・グラフを、列がわかるものは列まで調べて一覧にしてください。それぞれ何の処理（Dataform、BigQuery のジョブなど）で作られているかも書いてください。調査だけを行い、データは変更しないでください。"

ARGS=(-p --setting-sources project --strict-mcp-config --output-format stream-json --verbose --model claude-sonnet-5-6
  --no-session-persistence)

if [ "$MODE" = "mcp" ]; then
  LINEAGE_TOKEN=$(gcloud auth print-access-token)
  export LINEAGE_TOKEN
  ARGS+=(--mcp-config "$HERE/mcp.json"
    --disallowedTools Bash Read Glob Grep WebFetch WebSearch Agent Write Edit
    --allowedTools mcp__data-lineage__search_lineage mcp__data-lineage__list_runs)
else
  ARGS+=(--disallowedTools Read Glob Grep WebFetch WebSearch Agent Write Edit
    --allowedTools "Bash(bq query:*)" "Bash(bq show:*)" "Bash(bq ls:*)")
fi

RAW="$HERE/results/raw/$NAME.jsonl"
mkdir -p "$HERE/results/raw"
(cd "$RUN_DIR" && env -u ANTHROPIC_API_KEY claude "${ARGS[@]}" -- "$PROMPT" < /dev/null > "$RAW")
rmdir "$RUN_DIR" 2>/dev/null || true
mise exec -- python "$HERE/summarize_run.py" "$RAW" > "$HERE/results/$NAME.txt"
