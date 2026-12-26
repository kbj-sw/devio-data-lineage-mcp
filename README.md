# devio-data-lineage-mcp

## このリポジトリについて

DevelopersIO（dev.classmethod.jp）の記事で使ったサンプルコードです。

アカウント ID・プロジェクト ID・リソース名などはプレースホルダ（`your-project-id`）に置き換えてあります。自分の環境の値に書き換えて使ってください。

調べる対象のテーブルとグラフは、別リポジトリ `devio-dataform-property-graph` のコードで作成します（`setup/raw.sql`、`deploy_and_run.py`、`setup/graph_no_ref.sql`、`setup/monthly_report.sql` の順に実行）。実行前に環境変数 `GCP_PROJECT` に自分のプロジェクト ID を設定してください。`run_claude.sh` には `claude`・`gcloud`・`bq`・`mise` が必要です。
