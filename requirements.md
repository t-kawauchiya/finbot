# Discord 金融サマリBot 要件・アーキテクチャ（v0 / 第1イテレーション）

## 0. 概要
- 日々の金融情報（指標値 + ニュース）を収集し、Discordへ定期通知するBot。
- 収集した事実をもとに「背景の関連付け」と「要因仮説（断定しない）」を短文で添える。
- 第1イテレーションは **シンプル最優先**（例外ルールやパーソナライズなし）。
- 実装は **Webhook + バッチ**（常駐Botではない）。

## 1. 目的
- **把握**：日々の市場の全体感を3分で掴めるようにする。
- **学習**：背景情報を関連付けて「なぜそう動いたか」を考える習慣を作る。

## 2. 対象ユーザー
- ユーザーは自分のみ（マルチユーザー対応は第2以降）。

## 3. スコープ / 非スコープ

### 3.1 スコープ（第1イテレーション）
機能は3つだけ：
1) 各指標値の取得  
2) サマリ/解釈の生成（定性評価含む）  
3) 関連ニュースの取得  

通知：
- **JST 08:00** に朝1回（固定）
- 「前日分」をまとめる（米国は前夜クローズ、日本は前営業日引け基準）

出力制約：
- 読了目安：**約3分**
- 文字数：目安 600〜900字、**上限 1500字**
- ニュース：**3〜5件**
- 指標：**定番セットのみ**（毎日固定。例外ピックアップはしない）

### 3.2 非スコープ（第1イテレーションではやらない）
- 値動きが大きい地域の自動ピックアップ（例外ルール）
- ユーザーごとのカスタマイズ（購読登録、指標選択、言語切替など）
- 投資判断/売買推奨、ポートフォリオ最適化
- UIリッチ化（チャート画像生成、インタラクティブメニュー）
- リアルタイム速報（指標発表直後など）
- LLM出力の詳細な自動検証（定性語彙チェック等）

## 4. 定番指標セット（案C）

> 具体的なティッカー/系列名は `DATA_SOURCES` に定義する（TBDは実装で確定）。

### 4.1 Equity（各1つ）
- US：S&P 500
- JP：日経平均
- EU：STOXX 600

### 4.2 FX
- USDJPY

### 4.3 Rates
- US 2Y yield
- US 10Y yield
- US 10Y−2Y spread（= 10Y - 2Y / 計算で生成）
- JP 10Y yield

### 4.4 Risk / Vol
- VIX

### 4.5 Commodities
- WTI（原油）
- Gold（金）

### 4.6 Crypto
- BTC

## 5. 出力仕様（Discord投稿フォーマット / v1）

### 5.1 1投稿の構成（固定）
1) Header
2) Market Snapshot（定番指標）
3) Market Tone（定性評価：3〜6行）
4) What moved the market?（要因仮説：1〜3、最大3）
5) Top News（3〜5件）
6) Context（背景の関連付け：短文）
7) Footer（免責）

### 5.2 文字量・制約
- 目安：600〜900字、上限：1500字
- ニュース：3〜5件
- 仮説：最大3件（各1〜2文）
- 断定しない（「〜が要因とみられる」「可能性」「一因」）
- 投資助言をしない（売買推奨・目標価格など禁止）

### 5.3 表示ルール
- 見出しは `**` で太字
- 指標は可読性優先で箇条書き
- 金利変化はbpを優先（例：+5bp）
- URLはニュース行の末尾に付ける

### 5.4 投稿テンプレ（v1）
**Daily Market Digest — {run_date_jst}（前日まとめ）**

**Market Snapshot**
- US: S&P 500 {level} ({chg_pct})
- JP: Nikkei 225 {level} ({chg_pct})
- EU: STOXX 600 {level} ({chg_pct})
- FX: USDJPY {level} ({chg_pct})
- Rates: US2Y {y2}% ({y2_bp}bp) / US10Y {y10}% ({y10_bp}bp) / 10-2 {spread_bp}bp ({spread_chg_bp}bp)
- JP10Y: {jp10}% ({jp10_bp}bp)
- VIX: {vix} ({vix_chg_pct})
- WTI: {wti} ({wti_chg_pct}) / Gold: {gold} ({gold_chg_pct})
- BTC: {btc} ({btc_chg_pct})

**Market Tone（定性 / 3〜6行）**
- Risk sentiment: {risk_sentiment}（S&P500 {..}, Nikkei {..}, VIX {..}）
- Rates: {rates_tone}（US2Y {..}bp, US10Y {..}bp, 10-2 {..}bp）
- FX: {fx_tone}（USDJPY {..}%）
- Commodities: {cmd_tone}（WTI {..}%, Gold {..}%）
- Crypto: {crypto_tone}（BTC {..}%）

**What moved the market?（最大3）**
1) ...（観測: ...）。(ref: News 2)
2) ...
3) ...

**Top News（{n}）**
- {title1}（{source1}）{url1}
- {title2}（{source2}）{url2}
- ...

**Context**
- ...

*This is not financial advice.*

## 6. 定性評価（Market Tone）— 固定語彙（チェックなし）

### 6.1 出力ルール
- 3〜6行、各行は「カテゴリ: 固定語彙（根拠）」の形式
- 固定語彙は下の列挙から選ぶ（自由作文しない）
- 断定しない（「〜寄り」「〜の可能性」「〜を示唆」を併用してOK）
- 根拠は括弧内に指標（前日比）を含める

### 6.2 固定語彙
Risk sentiment（株 + VIX）：
- `risk-on` / `neutral` / `risk-off`

Rates（米2Y/10Y/10-2）：
- `policy-expectations-led` / `long-end-led` / `curve-steepening` / `curve-flattening` / `mixed`

FX（USDJPY）：
- `yen-weakening` / `yen-strengthening` / `range`

Commodities（WTI/Gold）：
- `inflation-upside` / `inflation-downside` / `geopolitics-risk` / `mixed`

Crypto（BTC）：
- `risk-on-bid` / `risk-off-pressure` / `mixed`

## 7. データソース方針（第1イテレーション / 無料寄り）

### 7.1 市場データ
- 基本：Stooq（CSV取得）を使用
- 補助：FRED（API）を使用（US金利とVIXを優先してFREDから取得）
- データは日足を基本とし、直近2観測日から前日比を計算する
- 休場等でシリーズごとに最新日がズレるため、`as_of` はシリーズごとに保持する

### 7.2 ニュース
- Google News RSSを使用（US/JPのBusiness topic）
- Botの投稿に含めるのは **タイトル + ソース名 + URL のみ**（本文転載はしない）

### 7.3 将来の差し替え
- Provider層で抽象化し、Stooq/FRED/RSSは後で有料APIへ差し替え可能にする

### 7.4 シンボル/系列マッピング（第1版）
Equity（Stooq）：
- US_INDEX: ^SPX（S&P 500）
- JP_INDEX: TBD（Stooq上で確定）
- EU_INDEX: TBD（Stooq上で確定）

FX（Stooq）：
- USDJPY: USDJPY

Rates（FRED優先）：
- US2Y: DGS2
- US10Y: DGS10
- VIX: VIXCLS

Rates（Stooq補助）：
- JP10Y: 10YJPY.B（不安定なら第2版で見直し）

Commodities / Crypto（Stooq）：
- WTI: TBD
- GOLD: TBD
- BTC: TBD

### 7.5 ニュースRSS（第1版）
- US：`https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=en-US&gl=US&ceid=US:en`
- JP：`https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=ja&gl=JP&ceid=JP:ja`

運用ルール：
- 2フィードを合算して候補を作る
- 上位3〜5件を選定（重複排除）
- 投稿には title/source/url のみ

## 8. システムアーキテクチャ（Lambda / Webhook + バッチ）

### 8.1 構成
- 定期実行：Amazon EventBridge（cron）
- 実行：AWS Lambda（Python 3.12）
- 投稿：Discord Incoming Webhook（HTTP POST）
- ログ：CloudWatch Logs
- アーカイブ：S3（RunArchive保存）

### 8.2 処理フロー（朝の定期実行）
1. Market Data Fetcher：定番指標の当日/前日を取得
2. News Fetcher：ニュース候補取得（US/JP）
3. News Selector：3〜5件へ絞り込み
4. Summarizer（LLM）：投稿本文生成（フォーマット固定）
5. Discord Webhookへ投稿
6. S3へ RunArchive 保存
7. CloudWatch Logsへログ出力

## 9. モジュール設計（責務分離）

### 9.1 ディレクトリ例
- `src/app.py`：Lambda handler
- `src/config/`：設定読み込み
- `src/providers/market/`：Stooq/FRED
- `src/providers/news/`：Google News RSS
- `src/core/select_news.py`：ニュース選定
- `src/core/compose_prompt.py`：LLM入力構築
- `src/core/summarize.py`：LLM呼び出し
- `src/core/format_discord.py`：Discord整形
- `src/core/archive.py`：RunArchive生成・S3保存
- `src/jobs/daily_digest.py`：ジョブ本体
- `tests/`：テスト

### 9.2 Provider責務
- `providers/market/stooq.py`：Stooq CSV日足取得、直近2点で前日比算出
- `providers/market/fred.py`：FRED series取得（DGS2/DGS10/VIXCLS）
- `providers/news/google_news_rss.py`：RSS取得→NewsItem抽出

## 10. データモデル（最小）

### 10.1 MarketData
- label（表示名）
- value
- change_abs（bp等）
- change_pct（%）
- as_of（ISO8601）

### 10.2 NewsItem（投稿用）
- title
- url
- source_name（取得できる場合）
- published_at（取得できる場合）

### 10.3 RunArchive（S3保存 / シンプル版）
- schema_version: 1
- run_id: UUID
- run_date_jst: YYYY-MM-DD
- started_at: ISO8601
- finished_at: ISO8601
- status: success|partial|failed
- market_snapshot: [MarketData]（定番指標のみ）
- top_news: [NewsItem]（3〜5）
- discord_text: string
- errors: [{ step, message }]（0件でもOK）

## 11. ニュース選定ロジック（第1版：シンプル）

### 11.1 入力
- US/JP RSSから取得した候補
- 各フィード最大20件
  - `NEWS_CANDIDATE_LIMIT_PER_FEED=20`

### 11.2 出力
- Top News 3〜5件（`NEWS_COUNT_MIN=3`, `NEWS_COUNT_MAX=5`）

### 11.3 ルール（優先順）
1) 必須フィルタ：title/url欠損は除外
2) 重複排除（簡易）：
   - 同一URL → 1件
   - 正規化タイトル完全一致 → 1件
3) 鮮度優先（簡易）：published_at新しい順（無ければ取得順）
4) ソース偏り軽減（軽量）：
   - Top5内で同一ソースは目安2件まで（足りなければ緩める）
5) 最低件数保証：
   - 3件未満なら重複条件を一段緩める等で確保
   - それでも不足なら不足を明記して投稿（status=partial）

### 11.4 出力順と参照
- 第1版は「鮮度順」を重要度代理とする
- Top News の上から **News 1..** と番号付けし、仮説は `(ref: News N)` で参照する

## 12. LLM要約・解釈

### 12.1 モデル方針
- primary：`gpt-5-mini`
- fallback：`gpt-5.2`
- temperature：`0.2`

### 12.2 ルーティング（第1版）
1) primaryで生成
2) 出力チェックに失敗したらfallbackで再生成

### 12.3 出力チェック（簡素）
- Top News が 3〜5件
- What moved the market? が最大3件
- 全体文字数 <= 1500
- 末尾に免責文が含まれる

失敗時：
- primaryでNG → fallback
- fallbackでもNG → 事実のみテンプレで投稿（仮説/Context最小）

## 13. スケジューリング
- EventBridge cronで **UTC 23:00**（= JST 08:00）に毎日実行
- JSTを要件上の正とし、インフラ設定はUTC換算で固定する

## 14. エラーハンドリング（第1版）
- 指標取得の一部失敗：取れた分で投稿、Missing明記（status=partial）
- ニュース取得失敗：ニュース不足明記（status=partial）
- LLM失敗：フォールバック（事実のみテンプレ）で投稿（status=partial）
- Discord投稿失敗：最大3回リトライ、最終失敗で status=failed
- S3保存失敗：errorsに記録。Discord投稿が成功していれば overall status は維持

## 15. ロギング/監視（最低限）
- CloudWatch Logs：実行開始/終了、件数、失敗理由をログ
- S3：RunArchive（入出力・メタ）を保存

## 16. 設定（ENV / Parameter Store）

### 16.1 必須
- `DIGEST_TIME_JST="08:00"`
- `DISCORD_WEBHOOK_PARAM="/finbot/DISCORD_WEBHOOK_URL"`（Parameter Store）
- `OPENAI_KEY_PARAM="/finbot/OPENAI_API_KEY"`（Parameter Store）

### 16.2 Providers
- `MARKET_PROVIDER=stooq+fred`
- `NEWS_PROVIDER=google_news_rss`
- `FRED_API_KEY`（任意だが推奨、Parameter Store）

### 16.3 Output / News
- `NEWS_COUNT_MIN=3`
- `NEWS_COUNT_MAX=5`
- `NEWS_CANDIDATE_LIMIT_PER_FEED=20`
- `NEWS_SOURCE_CAP_IN_TOP5=2`

### 16.4 LLM
- `LLM_PRIMARY_MODEL=gpt-5-mini`
- `LLM_FALLBACK_MODEL=gpt-5.2`
- `LLM_TEMPERATURE=0.2`
- `LLM_MAX_OUTPUT_CHARS=2000`（任意）

### 16.5 Archive（S3）
- `ARCHIVE_TO_S3=true`
- `S3_BUCKET_NAME=...`（SAMで作成）
- `S3_PREFIX=runs/`
- `S3_OBJECT_KEY_FORMAT={prefix}{run_date_jst}/{run_id}.json`

### 16.6 アーカイブ保持期間
- 第1イテレーションは **無期限保持**
- 将来、S3 Lifecycleで90日/180日等のExpirationを設定可能

## 17. セキュリティ/コンプライアンス（最低限）
- APIキーはParameter Store（SecureString）で管理
- ニュースはタイトル＋URLのみ（転載しない）
- 免責を固定で付与（投資助言ではない）

## 18. テスト方針（第1版）
- 10y-2y計算、bp/%計算
- ニュース重複排除
- Discord整形
- 手動結合テスト：1回実行で投稿まで通る

## 19. 進め方（実装順）
1) Webhook固定文投稿（疎通）
2) 指標取得→Snapshot投稿
3) RSS取得→Top News投稿
4) LLM要約/解釈を追加（フォーマット厳守）
5) S3アーカイブ保存
6) リトライ/エラーハンドリング調整

## 20. Infrastructure as Code（AWS SAM / 第1版）

### 20.1 方針
- AWS SAMで最小構成（EventBridge + Lambda + S3 + Parameter Store + CloudWatch）

### 20.2 スケジュール
- JST 08:00 = UTC 23:00
- EventBridge cronは UTC 23:00 で毎日実行

### 20.3 Lambda推奨
- runtime: python3.12
- timeout: 60秒
- memory: 512MB
- HTTPリトライはアプリ側で最大3回

### 20.4 Parameter Store
- /finbot/DISCORD_WEBHOOK_URL
- /finbot/OPENAI_API_KEY

### 20.5 S3
- runs/{run_date_jst}/{run_id}.json
- 第1版は無期限保持（Lifecycleは後付け）

## 21. Lambda アプリ仕様（handler / 第1版）

### 21.1 エントリポイント
- `src/app.py` に `handler(event, context)` を実装
- handlerは `run_daily_digest()` を呼ぶ薄い層

### 21.2 handler の責務
- run_id生成、開始/終了ログ
- ENV読み込み
- Parameter StoreからWebhook/OpenAI Key取得
- main処理実行
- S3へRunArchive保存（可能なら常に試みる）

### 21.3 run_daily_digest の処理手順
1) run_date_jst算出（JST基準）
2) 定番指標取得（欠損許容）
3) RSS候補取得（US/JP）
4) 3〜5件へ絞り込み
5) LLMで本文生成（Market Tone + 仮説(ref) + News + Context）
6) Webhook投稿（最大3回リトライ）
7) status確定（success/partial/failed）

### 21.4 What moved the market?（方式1）
- 1〜3件、各1〜2文
- 末尾に `(ref: News N)` を付ける（Top Newsの番号参照）
- 形式：出来事 → 影響経路 → 観測（指標への反映）
- News番号を付けられない場合は指標根拠を明記してNews参照省略可
