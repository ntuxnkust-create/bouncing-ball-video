# Ocean Emoji Merge

OddlyFlow 第二支 Shorts 的正式成品可下載。[emoji-ocean-merge.mp4](downloads/ocean-emoji/emoji-ocean-merge.mp4)

🦐 Shrimp → 🐠 Tropical Fish → 🐢 Turtle → 🐬 Dolphin → 🦈 Shark → 🐳 Whale

海洋版共用 Space 的物理、已校正的玻璃內壁、事件音效混音與影片驗證流程。投放隨進度解鎖至海豚，鯊魚和鯨魚由同級實際碰撞合成。泡泡與光暈只出現在渲染層。音軌只含碰撞與合併音效。

## 渲染與驗證

需要 Python 3.12、FFmpeg／FFprobe（libx264、AAC）與 DejaVu Sans 字型。

```bash
bash scripts/setup.sh
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m space_emoji --theme ocean
```

預設輸出 `outputs/emoji-ocean-merge.mp4`，共 30 秒、900 影格，1080 × 1920、30 FPS、H.264 與立體聲 AAC。渲染器會先完整解碼驗證，再寫入正式檔名，並另存事件記錄、驗證報告及代表性影格。使用 `--simulate-only` 可先檢查投放與合併節奏。

正式成品使用種子 42，投放 33 顆、合併 27 次，同時在場最多 11 顆。首次鯊魚在 16.125 秒誕生，24.429 秒由兩隻鯊魚實際接觸合成鯨魚。AAC 解碼後的真峰值約為 −3.8 dBTP。37 項自動測試均通過，涵蓋海洋、宇宙與汽車版。

## 增加主題

在 `space_emoji/config.py` 以 `SpaceConfig` 為基礎增加預設並登錄到 `THEMES`。每個主題可指定圖示順序、半徑、素材路徑、標題、投放參數、視覺樣式、音效與獨立輸出路徑。`max_feed_level` 從 0 計算，投放半徑須符合對應玻璃入口。輸出前可用種子與 `--simulate-only` 檢查最終合併的時間。

原有 `python -m space_emoji` 仍預設 Space。汽車版仍由 `main.py` 啟動。Emoji 圖案使用 Twemoji，來源與授權見[素材說明](assets/emoji/README.md)。
