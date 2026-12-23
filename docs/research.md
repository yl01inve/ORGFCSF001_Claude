# 競品與技法紀錄

## 競品畫面
來源：libretro-thumbnails 的 NES 實機截圖（每款僅一張，僅供觀察，未收入本專案）。
**沒有實際遊玩任何競品**，因此手感、操作、AI 無法比較。

看過：Samurai Shodown III、真侍魂2、武士魂、KOF 96/97、Street Fighter III / Zero 2、Mortal Kombat II / 4、
Fatal Fury 2、TMNT Tournament Fighters、Joy Mech Fight、Yie Ar Kung-Fu、Kart Fighter 等。

| 項目 | 競品截圖所見 | 本作 |
|---|---|---|
| 角色大小 | 多數明顯較高大、細節較多 | 約 56px 高，較小 **（落後）** |
| 場景 | 多款有人群、建築等高密度背景 | 一張富士黃昏場景、三配色 **（落後）** |
| 角色數 | 部分盜版作品標榜 9–18 人 | 4 人 **（落後）** |
| Mapper | 未逐款查證 | NROM |

結論：以截圖看，本作在美術份量上**沒有達到「不輸競品」**。可主張的只有本作自身實測項目：
抽樣對戰零掉幀、招式判定有自動測試、內建雙 CPU 模式。這些未與競品做過對照。

## 操作參考
Yie Ar Kung-Fu（維基百科）：站、蹲、跳搭配按鍵，分高中低段。本作採相同的高／低段觀念，
並加入格鬥遊戲常見的前後衝、指令技、怒氣超必殺。

## 技法（NESdev Wiki）
| 技法 | 是否採用 |
|---|---|
| [NROM](https://www.nesdev.org/wiki/NROM) 規格 | 採用 |
| [8x8 與 8x16 精靈](https://www.nesdev.org/wiki/Sprite_size) | 8x8，利於部件重用 |
| [DPCM](https://www.nesdev.org/wiki/APU_DMC) | 打擊／金屬聲；手把重讀避免干擾 |
| [Sprite cel streaming](https://www.nesdev.org/wiki/Sprite_cel_streaming) | 不可用：需要 CHR-RAM |
| [畫面中途換色](https://www.nesdev.org/wiki/Palette_change_mid_frame) | 未採用 |

自用手法：部件拼裝（頭、軀幹、腿、刀分離）；每列獨立對齊以減少精靈數；刀身以少量線段圖塊加翻轉組成。
本次沒有做到有系統的「近年 FC 開發技法」蒐集；上表是基礎文件，不代表近年進展。
