#!/usr/bin/env python3
"""
TradeFlow Watchdog - 防止 Daemon 崩潰
自動監控 daemon.py 進程，崩潰後自動重啟
"""

import os
import sys
import time
import signal
import subprocess
from pathlib import Path
from datetime import datetime

PID_FILE = '/home/pveadmin/.openclaw/workspace/projects/TradeFlow/logs/pid/tradeflow.pid'
DAEMON_LOG = '/tmp/tradeflow_daemon.log'
RESTART_LOG = '/home/pveadmin/.openclaw/workspace/projects/TradeFlow/logs/watchdog.log'

def log(msg):
    """寫日誌"""
    ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    line = f"[{ts}] {msg}\n"
    with open(RESTART_LOG, 'a') as f:
        f.write(line)
    print(line.strip())

def get_pid():
    """獲取 PID"""
    try:
        with open(PID_FILE) as f:
            return int(f.read().strip())
    except:
        return None

def is_running(pid):
    """檢查進程是否運行"""
    try:
        os.kill(pid, 0)
        return True
    except:
        return False

def start_daemon():
    """啟動 daemon"""
    log("🚀 啟動 TradeFlow Daemon...")
    os.chdir('/home/pveadmin/.openclaw/workspace/projects/TradeFlow')
    
    # 使用 venv
    cmd = ['bash', '-c', 'source .env && source venv/bin/activate && python3 daemon.py --start']
    
    with open(DAEMON_LOG, 'w') as f:
        subprocess.Popen(cmd, stdout=f, stderr=f)
    
    time.sleep(5)
    
    new_pid = get_pid()
    if new_pid and is_running(new_pid):
        log(f"✅ Daemon 已啟動 (PID: {new_pid})")
        return True
    else:
        log("❌ Daemon 啟動失敗")
        return False

def stop_daemon(pid):
    """停止 daemon"""
    try:
        os.kill(pid, signal.SIGTERM)
        log(f"✅ 已停止 Daemon (PID: {pid})")
        time.sleep(2)
    except:
        pass

def main():
    """主循環"""
    log("🐕 TradeFlow Watchdog 啟動")
    
    check_count = 0
    restart_count = 0
    MAX_RESTARTS_PER_HOUR = 3
    
    while True:
        pid = get_pid()
        
        if pid is None or not is_running(pid):
            check_count += 1
            
            if restart_count >= MAX_RESTARTS_PER_HOUR:
                log("⚠️ 1小時內重啟超過3次，停止自動重啟")
                time.sleep(300)  # 等待5分鐘
                restart_count = 0
                continue
            
            log(f"⚠️ Daemon 未運行 (PID: {pid})，準備重啟...")
            
            if pid:
                stop_daemon(pid)
            
            if start_daemon():
                restart_count += 1
                log(f"✅ 第 {restart_count} 次重啟完成")
            else:
                log("❌ 重啟失敗，等待後重試...")
        
        time.sleep(30)  # 每30秒檢查一次

if __name__ == '__main__':
    main()
