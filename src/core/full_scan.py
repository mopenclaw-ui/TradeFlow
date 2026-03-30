#!/usr/bin/env python3
"""
TradeFlow 一鍵全掃描
====================

運行所有掃描器一次

作者：GTTD CEO
創建：2026-03-31
"""

import os
import sys
from datetime import datetime

# 導入所有系統
tradeflow_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, tradeflow_dir)


def print_header():
    print("\n" + "=" * 80)
    print("🚀 TradeFlow 全掃描")
    print(f"時間：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)


def run_strategy_scan():
    """運行策略掃描"""
    print("\n📈 [1/5] 運行策略掃描...")
    try:
        from src.core.us_stock_strategies import USStockStrategies
        strategies = USStockStrategies()
        results = strategies.scan_all()
        strategies.print_report(results)
    except Exception as e:
        print(f"   ❌ 錯誤: {e}")


def run_alert_scan():
    """運行 Alert 掃描"""
    print("\n🚨 [2/5] 運行 Alert 掃描...")
    try:
        from src.core.us_stock_alert import USStockAlert
        alert = USStockAlert()
        result = alert.run_scan()
        alert.print_summary(result)
    except Exception as e:
        print(f"   ❌ 錯誤: {e}")


def run_etf_analysis():
    """運行 ETF 分析"""
    print("\n💎 [3/5] 運行 Covered Call ETF 分析...")
    try:
        from src.core.covered_call_etf import CoveredCallETFTracker
        tracker = CoveredCallETFTracker()
        positions = tracker.analyze()
        tracker.print_summary(positions)
    except Exception as e:
        print(f"   ❌ 錯誤: {e}")


def run_batch_scan():
    """運行批量股票掃描"""
    print("\n📊 [4/5] 運行批量股票掃描 (Top 20)...")
    try:
        from src.core.batch_stock_scanner import BatchStockScanner
        from src.core.stock_watchlist import CORE_WATCHLIST
        
        scanner = BatchStockScanner(max_workers=10)
        results = scanner.scan(CORE_WATCHLIST[:20])
        scanner.print_results(results, top_n=10)
    except Exception as e:
        print(f"   ❌ 錯誤: {e}")


def show_summary():
    """顯示摘要"""
    print("\n" + "=" * 80)
    print("✅ 全掃描完成")
    print("=" * 80)
    print(f"\n📊 下次建議掃描時間:")
    print(f"   - Alert: 30 分鐘後")
    print(f"   - 策略: 每小時")
    print(f"   - ETF: 每日")
    print(f"\n📁 報告已保存到: logs/")
    print("=" * 80 + "\n")


def main():
    """主程序"""
    print_header()
    
    # 運行所有掃描
    run_strategy_scan()
    run_alert_scan()
    run_etf_analysis()
    run_batch_scan()
    
    # 顯示摘要
    show_summary()


if __name__ == '__main__':
    main()
