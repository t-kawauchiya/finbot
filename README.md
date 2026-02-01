# finbot — Daily Market Digest Bot

AWS Lambda バッチで毎朝 JST 08:00 に金融ダイジェストを Discord へ投稿する。

## アーキテクチャ

```
EventBridge (cron UTC 23:00)
  → Lambda (Python 3.12)
    → Stooq CSV / FRED API (市場データ)
    → Google News RSS (ニュース)
    → OpenAI API (要約生成)
    → Discord Webhook (投稿)
    → S3 (RunArchive 保存)
```

## ローカル実行

### 1. 依存インストール

```bash
pip install -r requirements.txt
```

### 2. 環境変数を設定

```bash
export DISCORD_WEBHOOK_URL="https://discord.com/api/webhooks/..."
export OPENAI_API_KEY="sk-..."
export FRED_API_KEY="your-fred-api-key"
export ARCHIVE_TO_S3="false"
export S3_BUCKET_NAME=""
```

### 3. 単発実行

```bash
cd src
python -c "
from config import Config
from jobs.daily_digest import run_daily_digest
import json, logging
logging.basicConfig(level=logging.INFO)
cfg = Config()
result = run_daily_digest(cfg)
print(json.dumps({'status': result['status'], 'errors': result['errors']}, indent=2))
"
```

## Parameter Store に入れるキー

| パラメータ名 | 型 | 内容 |
|---|---|---|
| `/finbot/DISCORD_WEBHOOK_URL` | SecureString | Discord Incoming Webhook URL |
| `/finbot/OPENAI_API_KEY` | SecureString | OpenAI API キー |
| `/finbot/FRED_API_KEY` | SecureString | FRED API キー |

```bash
aws ssm put-parameter \
  --name "/finbot/DISCORD_WEBHOOK_URL" \
  --type SecureString \
  --value "https://discord.com/api/webhooks/..."

aws ssm put-parameter \
  --name "/finbot/OPENAI_API_KEY" \
  --type SecureString \
  --value "sk-..."

aws ssm put-parameter \
  --name "/finbot/FRED_API_KEY" \
  --type SecureString \
  --value "your-fred-key"
```

## SAM デプロイ

```bash
# ビルド
sam build

# デプロイ（初回はガイド付き）
sam deploy --guided

# 2回目以降
sam deploy
```

## テスト

```bash
pip install pytest
pytest tests/ -v
```

## 期待する Discord 投稿例

```
**Daily Market Digest — 2026-02-01（前日まとめ）**

**Market Snapshot**
- US: S&P 500 5,120 (+0.85%)
- JP: Nikkei 225 N/A (N/A)
- EU: STOXX 600 N/A (N/A)
- FX: USDJPY 149.32 (-0.22%)
- Rates: US2Y 4.21% (+3.0bp) / US10Y 4.52% (+5.0bp) / 10-2 +31bp (+2.0bp)
- JP10Y: 1.05% (+1.0bp)
- VIX: 16.50 (-3.20%)
- WTI: N/A (N/A) / Gold: N/A (N/A)
- BTC: N/A (N/A)

**Market Tone（定性 / 3〜6行）**
- Risk sentiment: risk-on（S&P500 +0.85%, VIX -3.20%）
- Rates: long-end-led（US2Y +3bp, US10Y +5bp, 10-2 +2bp）
- FX: yen-strengthening（USDJPY -0.22%）
- Commodities: mixed（WTI N/A, Gold N/A）
- Crypto: mixed（BTC N/A）

**What moved the market?（最大3）**
1) 米雇用統計が予想を上回り利下げ期待が後退。(ref: News 1)
2) テック決算が好調で市場心理を押し上げた可能性。(ref: News 3)

**Top News（4）**
- US jobs report beats expectations（Reuters） https://...
- BOJ holds rates steady（Nikkei） https://...
- Tech earnings surprise to upside（Bloomberg） https://...
- Oil prices stabilize amid OPEC talks（AP） https://...

**Context**
- 米労働市場の底堅さが金利見通しに影響し、ドル円・債券利回りに波及。

*This is not financial advice.*
```

## 設定項目（ENV）

| 変数 | デフォルト | 説明 |
|---|---|---|
| `DISCORD_WEBHOOK_PARAM` | `/finbot/DISCORD_WEBHOOK_URL` | SSM パラメータ名 |
| `OPENAI_KEY_PARAM` | `/finbot/OPENAI_API_KEY` | SSM パラメータ名 |
| `FRED_API_KEY_PARAM` | `/finbot/FRED_API_KEY` | SSM パラメータ名 |
| `NEWS_COUNT_MIN` | `3` | Top News 最低件数 |
| `NEWS_COUNT_MAX` | `5` | Top News 最大件数 |
| `LLM_PRIMARY_MODEL` | `gpt-5-mini` | OpenAI primary モデル |
| `LLM_FALLBACK_MODEL` | `gpt-5.2` | OpenAI fallback モデル |
| `LLM_TEMPERATURE` | `0.2` | LLM temperature |
| `ARCHIVE_TO_S3` | `true` | S3 アーカイブ有効/無効 |
| `S3_BUCKET_NAME` | (SAM生成) | S3 バケット名 |
