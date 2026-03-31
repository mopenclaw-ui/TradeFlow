# TradeFlow

**你專心返工，錢我幫你賺**

---

## 📊 功能總覽

### 核心系統

| 系統 | 檔案 | 功能 |
|------|------|------|
| **統一入口** | `src/tradeflow.py` | 整合所有掃描功能 |
| **數據源** | `src/core/data_source.py` | yfinance / 富途 切換 |
| **股票池** | `src/core/stock_watchlist.py` | 547 隻股票覆蓋 |
| **RSI 掃描** | `src/core/rsi_scanner.py` | RSI 計算與篩選 |
| **IV Rank** | `src/core/iv_rank_scanner.py` | 隱含波幅率計算 |
| **Option Chain** | `src/core/option_chain_scanner.py` | 期權鏈分析 |
| **Telegram Alert** | `src/core/telegram_alert.py` | 即時通知 |
| **每日 Report** | `src/core/daily_report.py` | 投資建議 Report |

### 股票覆蓋

| 池 | 數量 | 頻率 |
|-----|------|------|
| 核心池 | 50 隻 | 實時 |
| 擴展池 | 215 隻 | 每小時 |
| 行業專項 | 227 隻 | 每日 |
| 港股 | 190 隻 | 每日 |
| **總計** | **547 隻** | |

---

## 🚀 快速開始

```bash
# 安裝
cd TradeFlow
source venv/bin/activate

# 完整掃描
python src/tradeflow.py

# RSI 掃描
python src/tradeflow.py --rsi

# Sell Put 掃描
python src/tradeflow.py --sell-put

# 每日摘要
python src/tradeflow.py --summary

# 選擇數據源
python src/tradeflow.py --source futu
```

---

## 📈 策略

### Sell Put 策略
- RSI < 30 + IV Rank > 50% = 最佳時機
- Strike 選擇 5-10% OTM
- 目標月回報 1.5-3%

### Covered Call ETF
- JEPQ: 10.5% 年化
- XYLD: 10.5% 年化
- JEPI: 7.9% 年化

---

## ⚠️ 數據延遲

| 數據源 | 延遲 | 狀態 |
|--------|------|------|
| yfinance | 15-20 分鐘 | ✅ 可用 |
| 富途 | 實時 | ⚠️ 需要帳戶 |

---

## 📝 授權

MIT License

---

*作者：GTTD CEO*
*版本：v2.0 (2026-03-31)*
