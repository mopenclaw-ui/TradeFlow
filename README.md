# TradeFlow

**AI-Powered Trading - 你專心返工，錢我幫你賺**

🤖 *專業指標 + AI 分析 + 自動化交易*

---

## 🎯 係咩？

TradeFlow 係一個 AI 驅動的股票交易系統，專為散戶投資者設計。

- 📊 智能技術分析 (RSI, MACD, Bollinger Bands)
- 🤖 AI 分析建議 (可接入 OpenAI/Claude/Qwen)
- 🛡️ 完整的風險管理
- 📈 支持 Paper Trade 和 Live Trade

---

## 🚀 快速開始

### 1. 克隆項目

```bash
git clone https://github.com/yourusername/tradeflow.git
cd tradeflow
```

### 2. 安裝

```bash
chmod +x install.sh
./install.sh
```

### 3. 配置

```bash
# 複製配置模板
cp .env.example .env

# 編輯 .env，填入你的 API Keys
nano .env
```

### 4. 啟動

```bash
# 方式 A: 直接運行
source .env && source venv/bin/activate && python3 daemon.py --start

# 方式 B: crontab 自動啟動
./scripts/deploy.sh --start
```

---

## 💰 收費模式

| 版本 | 價格 | 功能 |
|------|------|------|
| **Free** | 免費 | Paper Trade（模擬交易）|
| **Pro** | $299/月 | 真實交易 + 全部功能 |

### 為什麼免費版只能 Paper Trade？
- ✅ 安全 — 用戶可以充分測試策略
- ✅ 無風險 — 避免新手錯誤
- ✅ 信心 — 見到成效再付費

---

## ⚙️ 配置

```env
# Alpaca API (股票交易)
ALPACA_API_KEY=your_alpaca_key
ALPACA_SECRET_KEY=your_alpaca_secret
ALPACA_PAPER=true

# Telegram Bot (通知)
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_ALLOWED_USERS=your_user_id
```

### 可選配置 (AI 分析)

```env
# OpenAI (推薦)
OPENAI_API_KEY=sk-...

# Claude
ANTHROPIC_API_KEY=sk-ant-...

# Qwen (淘寶)
QWEN_API_KEY=sk-...

# 或本地 Ollama
OLLAMA_HOST=http://localhost:11434
```

---

## 📁 項目結構

```
tradeflow/
├── daemon.py           # 主程式
├── watchdog.py         # 自動重啟
├── src/
│   ├── core/           # 核心引擎
│   │   ├── signal_engine.py      # 信號引擎
│   │   ├── risk_manager.py       # 風險管理
│   │   └── llm_interface.py      # AI 接口
│   ├── data/           # 數據
│   └── services/       # 服務
├── scripts/
│   ├── deploy.sh       # 部署腳本
│   └── backup.sh       # 備份腳本
├── tests/              # 測試
└── docs/               # 文檔
```

---

## 📊 功能

| 功能 | 描述 |
|------|------|
| **智能信號** | RSI, MACD, Bollinger Bands 三層 Filter |
| **AI 分析** | 自動分析股票走勢 |
| **風控系統** | ATR 止損, 動態倉位 |
| **熔斷機制** | 防止極端行情 |
| **Paper Trade** | 模擬交易測試 |

---

## 🔒 安全

- API Keys 存儲在 `.env` (不在 Git)
- 權限 600
- 支援 Vault 和環境變量

---

## 📝 文檔

- [安裝指南](docs/INSTALL.md)
- [使用手冊](docs/USER_GUIDE.md)
- [開發者文檔](docs/DEVELOPER.md)
- [發展藍圖](ROADMAP.md)

---

## 🤝 貢獻

1. Fork 項目
2. 創建功能分支 (`git checkout -b feature/amazing`)
3. 提交改動 (`git commit -m 'Add amazing feature'`)
4. Push 分支 (`git push origin feature/amazing`)
5. 創建 Pull Request

---

## ⚠️ 警告

**這是業餘項目，不構成投資建議！**

- 請在 Paper Trade 模式充分測試
- 使用真實資金前請自行評估風險
- 作者不對任何損失負責

---

## 📜 許可證

MIT License - 詳見 [LICENSE](LICENSE) 文件

---

## 👤 作者

**GTTD Team**

---

⭐ 如果有用，請給個 Star！
