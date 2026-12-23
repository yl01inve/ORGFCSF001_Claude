# 斬魂 ZANKON（ORGFCSF001_Claude）

任天堂紅白機原創刀劍對戰遊戲。**NROM / Mapper 0**：32KB PRG + 8KB CHR-ROM，無 mapper、無擴充音源、無卡帶 RAM。
本專案是「不用特殊晶片」的對照組。

![標題](docs/title.png) ![選人](docs/select.png) ![對戰](docs/fight.png)

## 遊玩
- ROM：`zankon.nes`
- **線上試玩：https://yl01inve.github.io/ORGFCSF001_Claude/demo/**
- 本機網頁版：`python3 -m http.server -d docs/demo 8000`（本機）

模式：1P 對 CPU（三段難度）、雙人對打、**雙 CPU 對打**。標題閒置約 13 秒進入自動展示。

| 操作 | 指令 |
|---|---|
| 移動／跳／蹲 | 十字鍵 |
| 衝刺／後撤 | 連按兩下前／後 |
| 防禦 | 按住後（下段招需蹲防，空中斬需站防） |
| 輕斬／重斬／下段斬 | A／前+A／下+A |
| 突刺／掃腿／投技 | B／下+B／貼身 前+B |
| 劍氣 | 按下，接著 前+A |
| 居合突進 | 按下，接著 後+B |
| 超必殺 | 怒氣全滿時 A+B |

選角（四人立繪）：左右選自己；1P／觀戰模式用上下選對手；雙人模式上下換列；SELECT 切難度；B 返回。場景依 2P（對手）角色決定。START 暫停，暫停中按 SELECT 回標題。
網頁鍵盤：1P = WASD + J(B) K(A)；2P = 方向鍵 + 數字鍵 1(B) 2(A)；Enter = START，Shift = SELECT。

## 內容
4 名原創角色（HAYATO 太刀、SHIZUKA 薙刀、KAGE 小太刀、GOUKI 大太刀），刀長、速度、傷害、劍氣速度不同；
拚刀、下段／空中判定、擊倒、怒氣、三戰兩勝、DPCM 打擊與金屬聲。
角色專屬場景：HAYATO 富士夕照與鳥居、SHIZUKA 紅葉紙窗長廊（燭光搖曳）、KAGE 月下竹林、GOUKI 雷雨荒山（閃電）。
四個場景共用一張 CHR-ROM 圖塊表（用了 255/256），動態效果以調色盤切換達成。
選人畫面用 sprite 0 在畫面中途切換圖塊表，以便在 8KB CHR 內放下四張 56×56 立繪。

## 建置與測試
需要 cc65、Python 3 + Pillow、Noto Serif CJK 字型（產生標題漢字）、Node.js。
```
npm install
make                      # 產生 zankon.nes 並複製到 docs/demo/
make test                 # jsnes：招式、格擋、勝負顯示、聲音、16 組 CPU 對戰、掉幀
python3 tools/crosscheck.py   # cynes（pip install cynes）：第二模擬器、暫停、自動展示
python3 tools/webtest.py      # Playwright：網頁版
node tools/tune.js 14         # 角色平衡搜尋
```

## 已知限制
- **未在實機測試**，只用 jsnes、cynes 驗證。
- **有閃爍**：抽樣 CPU 對戰中約 9% 的精靈掃描線超過 8 個，約 45% 的畫面至少有一條；以輪替繪製順序分攤。
- 動畫格數少：走路 3 格，攻擊多為 2–3 個姿勢。場景不捲動，動態效果僅限調色盤切換。
- 平衡數值只以 CPU 對戰調整（各角色約 41–54%），**尚無真人試玩**。

競品比較見 [docs/research.md](docs/research.md)。網頁模擬器核心為 [jsnes](https://github.com/bfirsh/jsnes)（Apache-2.0，授權檔在 `docs/demo/`）。

## 版權與授權
Copyright (C) 2026 YuLiangSun

以 [GPL-3.0](LICENSE) 授權；依第 7(b) 條附加署名要求：散布或修改版本須保留「Copyright (C) 2026 YuLiangSun」，詳見 [NOTICE](NOTICE)。
第三方元件 jsnes 維持其原授權（Apache-2.0）。
