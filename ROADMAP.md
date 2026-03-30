# TradeFlow 發展藍圖

**版本：** 1.0  
**日期：** 2026-03-30  
**狀態：** 進行中

---

## 🎯 願景

TradeFlow 成為一個**智能、穩定、可持續進化**的股票交易系統，幫助用戶在市場中持續獲利。

---

## 📊 當前狀態

### 已完成 ✅

| 功能 | 說明 |
|------|------|
| **獨立 Daemon** | 持續運行，自動重啟 |
| **Signal Engine** | RSI/MACD/成交量三層 Filter |
| **Alpaca API** | Paper Trade 執行 |
| **Risk Management** | ATR 止損、動態倉位 |
| **Circuit Breaker** | 防止極端行情失控 |
| **Watchdog** | 自動監控 Daemon 進程 |

### 進行中 🔄

| 功能 | 說明 |
|------|------|
| **AI 分析** | 需要接入 API Key |
| **Multi-Provider Fallback** | AI 失敗時自動切換 |

### 待開發 📋

| 功能 | 優先級 |
|------|--------|
| 健康檢查 Endpoint | 🟡 中 |
| Smart Cache | 🟡 中 |
| RAG 知識庫 | 🟢 低 |

---

## 🗺️ 發展階段

### Phase 1: 穩定性 (1-2 個月)

**目標：** 系統穩定可靠，唔好崩

| 任務 | 負責 | 狀態 |
|------|------|------|
| Watchdog 機制 | CEO | ✅ 完成 |
| AI Fallback | CEO | ✅ 完成 |
| LLM 整合介面 | CEO | ✅ 完成 |
| 健康檢查 Endpoint | CTO | 📋 |
| Smart Cache | CTO | 📋 |

### Phase 2: 智能化 (3-4 個月)

**目標：** 加入 AI 增強分析能力

| 功能 | 說明 | 優先級 |
|------|------|--------|
| **LLM 接入** | 需要 API Key (Ollama/Qwen/OpenAI) | 🔴 高 |
| **RAG 知識庫** | 歷史交易記錄分析 | 🟡 中 |
| **情緒分析** | Finnhub + FinBERT | 🟡 中 |
| **回測系統** | 策略歷史驗證 | 🟡 中 |

### Phase 3: 規模化 (6+ 個月)

**目標：** 支持更大規模、更複雜策略

| 功能 | 說明 |
|------|------|
| **多策略并行** | 同時運行多個策略 |
| **Portfolio Optimizer** | 自動優化倉位配置 |
| **Real-time Dashboard** | WebSocket 即時行情 |
| **商業化 API** | 對外提供 API |

---

## 🔑 LLM API Key 配置

要啟用 AI 分析功能，需要配置以下任一 API Key：

```bash
# 方式 1: Ollama (本地，免費)
# 安裝：curl -fsSL https://ollama.com/install.sh | sh
# 模型：ollama pull llama3.2
export OLLAMA_HOST=http://localhost:11434

# 方式 2: Qwen (便宜，淘寶有)
export QWEN_API_KEY=sk-xxxx

# 方式 3: OpenAI (穩定)
export OPENAI_API_KEY=sk-xxxx

# 方式 4: Claude (高質量)
export ANTHROPIC_API_KEY=sk-ant-xxxx
```

---

## 🔧 技術棧

### 當前

```
Python 3.12
├── Alpaca API (Paper Trade)
├── Yahoo Finance (數據)
├── Pandas/NumPy (數據處理)
├── scikit-learn (機器學習)
└── Streamlit (Dashboard)
```

### 未來

```
加入：
├── PostgreSQL (數據庫)
├── Redis (Cache)
├── Prometheus + Grafana (監控)
├── Docker Swarm (部署)
└── Qdrant (Vector DB for RAG)
```

---

## 📈 數據需求

| 數據類型 | 用途 | 來源 |
|----------|------|------|
| **實時行情** | 價格監控 | Alpaca WebSocket |
| **基本面** | 估值分析 | Yahoo Finance |
| **新聞情緒** | AI 分析 input | NewsAPI |
| **宏觀經濟** | 市場判斷 | FRED API |
| **社交媒體** | 社群情緒 | Twitter/Reddit |

---

## 🎓 學習與進化

### 每月Review

- 回顧交易表現
- 分析錯誤决策
- 更新知識庫
- 調整策略參數

### 季度規劃

- 評估Phase完成度
- 製定下季度目標
- 回測策略表現
- 優化風險參數

---

## 💰 目標

### 短期 (1-3 個月)

- [ ] Paper Trade 穩定獲利
- [ ] 勝率 > 55%
- [ ] 最大回撤 < 15%

### 中期 (3-6 個月)

- [ ] Live Trade 測試
- [ ] 半自動模式穩定
- [ ] 月增長 > 5%

### 長期 (6-12 個月)

- [ ] 全自動模式
- [ ] 多策略并行
- [ ] 商業化

---

## ⚠️ 風險管理

| 風險 | 緩解措施 |
|------|----------|
| AI 幻覺 | 人工審核重要决策 |
| 市場崩潰 | Circuit Breaker |
| 系統故障 | Watchdog + 備份 |
| 模型過擬合 | 持續回測驗證 |

---

## 📞 聯繫

- **CEO：** 老麥 (Lao Mai)
- **團隊：** GTTD Agents
- **系統：** TradeFlow

---

*最後更新：2026-03-30*
