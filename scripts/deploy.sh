#!/bin/bash
# deploy-tradeflow.sh
# TradeFlow 部署腳本 - 適用於所有 Linux

set -e

TRADEFLOW_DIR="/home/pveadmin/.openclaw/workspace/projects/TradeFlow"
VENV_PATH="$TRADEFLOW_DIR/venv/bin/python3"
DAEMON_SCRIPT="$TRADEFLOW_DIR/daemon.py"
LOG_FILE="/tmp/tradeflow_cron.log"

echo "🚀 部署 TradeFlow..."

# 1. 檢查目錄
if [ ! -d "$TRADEFLOW_DIR" ]; then
    echo "❌ 目錄不存在: $TRADEFLOW_DIR"
    exit 1
fi

# 2. 檢查 venv
if [ ! -f "$VENV_PATH" ]; then
    echo "❌ venv 不存在，正在創建..."
    cd "$TRADEFLOW_DIR"
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt -q
fi

# 3. 設置 crontab
CRON_JOB="@reboot cd $TRADEFLOW_DIR && source .env && source venv/bin/activate && $VENV_PATH $DAEMON_SCRIPT --start >> $LOG_FILE 2>&1"

# 移除舊的 TradeFlow crontab
(crontab -l 2>/dev/null | grep -v "daemon.py"; echo "$CRON_JOB") | crontab -

echo "✅ Crontab 已設置"
echo "📋 任務: $CRON_JOB"

# 4. 立即啟動（可選）
if [ "$1" == "--start" ]; then
    echo "🚀 立即啟動 daemon..."
    cd "$TRADEFLOW_DIR"
    source .env
    source venv/bin/activate
    nohup python3 daemon.py --start > /tmp/tradeflow.log 2>&1 &
    echo "✅ Daemon 已啟動 (PID: $!)"
fi

echo ""
echo "📊 狀態:"
echo "--------"
crontab -l | grep daemon.py || echo "(無 crontab 任務)"
ps aux | grep daemon | grep python | grep -v grep | awk '{print "✅ 運行中 (PID: " $2 ")"}' || echo "❌ 未運行"

echo ""
echo "完成！"
