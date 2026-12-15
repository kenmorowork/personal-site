# 朝夕のまとめ（News digest）

ニュースページ（/ja/news/）の上段に出る、朝と夕方の厳選まとめの作り方です。

## 何を出すか

- **朝のまとめ**：毎朝 7:15（日本時間）ごろ。前日夕方以降のニュースから。
- **夕方のまとめ**：毎夕 18:15 ごろ。東証の適時開示が出そろった後。
- 1回5〜6本。各本に「なぜ重要か」を1行添える。
- 末尾に「※投資判断を促すものではありません」。売買の推奨はしない。

## 選び方（scripts/digest/make_digest.py が自動で行う）

1. 候補：その日と前日の日付のニュースのうち、重複（duplicateOf）でなく、前のまとめでまだ使っていないもの。
2. 点数：
   - Ken のカバレッジ分野（機械・重工、電力・エネルギー、素材・化学）+3
   - 半導体 +2（装置・材料の話ならさらに +1）
   - 日本のマクロ（日銀・短観・国内統計など）+2、AI・データセンター +1
   - 日本の上場会社でコードつき +2
   - カバレッジ55社の名前が出てくる +2
   - 見出しに数字がある +1
3. 同じカテゴリは2本まで。上から6本。
4. 「なぜ重要か」は各ニュース本文の「なぜ重要か」をそのまま使う。

## 自動で作る仕組み

`.github/workflows/digest.yml`（GitHub Actions）が毎日 07:12 と 18:12（日本時間）に動き、
その回のまとめを作って main に push する。
このbotのpushではCloudflareのビルドが始まらないため、push のあとにリポジトリのシークレット
`CF_DEPLOY_HOOK`（CloudflareのDeploy HookのURL）を呼んでビルドさせる。未設定だと、次に誰かが main に push するまで本番に出ない。
GitHub は予約した実行を数十分遅らせたり、飛ばしたりすることがある（12/15朝の初回は30分近く始まらなかった）。
そのため朝は 07:42 と 08:12、夕方は 18:42 と 19:12 にもう一度ずつ動く。すでにその回のまとめがあれば何もしないので、二重にはできない。
それでも出ないときは、Actions の「News digest」から date と slot を指定して手で動かす。

- その回のファイルがすでにあれば何もしない（手で作った回を上書きしない）。
- 候補が3本未満なら、その回は作らず、実行を失敗にする。GitHubから失敗のメールが届き、ログには対象期間の全ニュースと、それぞれが外れた理由が出る（12/15夕方は、Museが入れた日本語版ファイルが英語だったため全件外れ、何も知らせずに飛ばされた）。
- 手動で動かすときは Actions の「News digest」→ Run workflow。日付・朝夕・dry run を選べる。
- 候補になるのは、日本語版と英語版の両方の本文に「**なぜ重要か：**」「**Why it matters:**」の行があるニュースだけ。
- ニュースのファイルが main に入るたびに `.github/workflows/news-check.yml` が日本語版を確かめる（見出しと要約が日本語か、「なぜ重要か」の行があるか）。だめなら赤いチェックになり、メールが届く。手元では `python3 scripts/digest/check_news.py ファイル名` で同じ確認ができる。
- カテゴリの別名（Services、Machinery など）は、サイトと同じ `src/data/news-sectors.ts` の対応表で正式なカテゴリに直してから選ぶ。

## 作り方（手動）

```sh
python3 scripts/digest/make_digest.py --date 2026-12-15 --slot am   # 朝
python3 scripts/digest/make_digest.py --date 2026-12-15 --slot pm   # 夕方
python3 scripts/digest/make_digest.py --date 2026-12-15 --slot am --dry-run   # 書き出さずに確認
```

書き出されるもの：

- `src/content/digest/YYYY-MM-DD-{am,pm}-ja.md` と `-en.md`
- `public/og/digest/YYYY-MM-DD-{am,pm}-ja.png` と `-en.png`（X・Threads のリンクカード用、1200×630）

選んだ記事や見出し・リードは、書き出したファイルを手で直してかまいません。
リンクカード画像がない回は `public/og/digest-{am,pm}-{ja,en}.png` が使われます。

必要なもの：Python 3.9 以上、PyYAML、Pillow、日本語フォント（IPAゴシックなど）。
