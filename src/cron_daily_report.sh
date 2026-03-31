#!/bin/bash
# TradeFlow 自動化 Cron Job
# ============================
#
# 添加到 crontab:
# 0 9 * * 1-5 /home/pveadmin/.openclaw/workspace/projects/TradeFlow/scripts/cron_daily_report.sh
#
# 意思是：週一到週五早上 9:00 自動生成並發送報告
#

cd /home/pveadmin/.openclaw/workspace/projects/TradeFlow

# 激活虛擬環境
source venv/bin/activate

# 運行每日報告
python3 src/core/automated_daily_report.py

echo "=========================================="
echo "TradeFlow 每日報告 Cron Job 完成"
echo "時間：$(date)"
echo "=========================================="
