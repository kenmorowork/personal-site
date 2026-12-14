# 朝夕のまとめ（News digest）

ニュースページ（/ja/news/）の上段に出る、朝と夕方の厳選まとめの作り方です。

## 何を出すか

- **朝のまとめ**：毎朝 7:30（日本時間）ごろ。前日夕方以降のニュースから。
- **夕方のまとめ**：毎夕 18:30 ごろ。東証の適時開示が出そろった後。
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

## 作り方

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
