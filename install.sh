#!/bin/bash
# TradeFlow 安裝腳本
# 適用於: Ubuntu, Debian, CentOS, macOS

set -e

echo "🚀 TradeFlow 安裝腳本"
echo "======================"

# 檢查 Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 未安裝"
    echo "   Ubuntu/Debian: sudo apt install python3 python3-venv"
    echo "   macOS: brew install python3"
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d' ' -f2 | cut -d'.' -f1,2)
echo "✅ Python 版本: $PYTHON_VERSION"

# 檢查目錄
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "📁 工作目錄: $SCRIPT_DIR"

# 創建虛擬環境
if [ ! -d "venv" ]; then
    echo "📦 創建虛擬環境..."
    python3 -m venv venv
    echo "✅ 虛擬環境創建完成"
else
    echo "✅ 虛擬環境已存在"
fi

# 激活虛擬環境
echo "🔧 激活虛擬環境..."
source venv/bin/activate

# 升級 pip
echo "📦 升級 pip..."
pip install --upgrade pip -q

# 安裝依賴
echo "📦 安裝依賴..."
pip install alpaca-py pandas numpy requests python-dotenv sklearn -q

echo "✅ 依賴安裝完成"

# 創建目錄結構
echo "📁 創建目錄..."
mkdir -p logs/pid logs/daemon data backup

# 設置權限
echo "🔒 設置權限..."
chmod 600 .env.example 2>/dev/null || true
chmod +x daemon.py watchdog.py scripts/*.sh 2>/dev/null || true

# 檢查 .env
if [ ! -f ".env" ]; then
    echo "⚠️  警告: .env 文件不存在"
    echo "   複製 .env.example 為 .env 並填入你的 API Keys"
    
    if [ -f ".env.example" ]; then
        echo "📋 已創建 .env.example 模板"
    fi
else
    echo "✅ .env 文件已存在"
fi

# 完成
echo ""
echo "======================"
echo "✅ 安裝完成！"
echo "======================"
echo ""
echo "下一步："
echo "1. 編輯 .env 文件，填入 API Keys"
echo "2. 運行 ./scripts/deploy.sh --start 啟動"
echo ""
echo "📖 詳細文檔: README.md"
