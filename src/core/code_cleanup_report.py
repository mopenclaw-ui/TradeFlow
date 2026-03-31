#!/usr/bin/env python3
"""
TradeFlow 代碼整理報告
====================

作者：GTTD CEO
創建：2026-03-31
"""

import os
from pathlib import Path

PROJECT_ROOT = Path('/home/pveadmin/.openclaw/workspace/projects/TradeFlow')

def scan_duplicates():
    """掃描重複文件"""
    
    print("""
============================================================
📋 TradeFlow 代碼整理報告
============================================================
""")
    
    # 核心模組
    core_files = list((PROJECT_ROOT / 'src' / 'core').glob('*.py'))
    print(f"核心模組: {len(core_files)} 個")
    
    # 腳本
    script_files = list((PROJECT_ROOT / 'scripts').glob('*.py'))
    print(f"腳本: {len(script_files)} 個")
    
    # 總代碼行數
    total_lines = 0
    for f in core_files:
        with open(f) as fp:
            total_lines += len(fp.readlines())
    
    print(f"總代碼行數: {total_lines:,}")
    
    print("""
============================================================
📊 重複文件列表
============================================================
""")
    
    # 找出重複
    basenames = {}
    for f in core_files:
        name = f.name
        if name not in basenames:
            basenames[name] = []
        basenames[name].append(f)
    
    duplicates = {k: v for k, v in basenames.items() if len(v) > 1}
    
    for name, files in duplicates.items():
        print(f"\n🔄 {name}:")
        for f in files:
            size = f.stat().st_size
            print(f"   - {f.relative_to(PROJECT_ROOT)} ({size:,} bytes)")
    
    print("""
============================================================
📋 建議整理
============================================================

🔴 高優先級（影響功能）:
   - signal_engine.py (2): 合併或確認哪個是最終版本
   - risk_manager.py (2): 合併或確認哪個是最終版本

🟡 中優先級（可選）:
   - tradeflow_ai.py (2): 合併 AI 相關功能
   - market_data.py (2): 合併數據源

🟢 低優先級（不影響）:
   - __init__.py (17): 正常，每個 package 需要
   - 其他單個出現的文件: 正常
""")
    
    return duplicates


def list_core_modules():
    """列出核心模組"""
    
    print("""
============================================================
📁 核心模組結構
============================================================
""")
    
    modules = {
        'scanners': [
            'rsi_scanner.py',
            'iv_rank_scanner.py',
            'option_chain_scanner.py',
            'batch_stock_scanner.py',
            'us_stock_strategies.py',
            'us_stock_alert.py',
        ],
        'data': [
            'data_source.py',
            'futu_data.py',
            'stock_watchlist.py',
        ],
        'trading': [
            'sell_put_backtest.py',
            'covered_call_etf.py',
            'auto_trading_controller.py',
        ],
        'reporting': [
            'telegram_alert.py',
            'daily_report.py',
            'dashboard.py',
        ],
        'risk': [
            'advanced_risk_manager.py',
            'risk_alert_system.py',
            'circuit_breaker.py',
        ],
    }
    
    for category, files in modules.items():
        print(f"\n📂 {category}/")
        for f in files:
            path = PROJECT_ROOT / 'src' / 'core' / f
            if path.exists():
                size = path.stat().st_size
                print(f"   - {f} ({size:,} bytes)")
            else:
                print(f"   - {f} (❌ 不存在)")


if __name__ == '__main__':
    scan_duplicates()
    list_core_modules()
