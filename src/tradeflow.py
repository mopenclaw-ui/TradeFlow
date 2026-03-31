#!/usr/bin/env python3
"""
TradeFlow 統一入口
=================

整合所有系統：
- RSI 掃描
- IV Rank 計算
- Sell Put 信號
- Option Chain 分析
- 批量股票覆蓋

作者：GTTD CEO
創建：2026-03-31
"""

import os
import sys
from datetime import datetime
from typing import List, Dict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv('/home/pveadmin/.openclaw/workspace/projects/TradeFlow/.env')

# 導入模組
from src.core.stock_watchlist import get_stocks_by_tier, get_stats, SECTOR_WATCHLIST
from src.core.data_source import DataSource
from src.core.iv_rank_scanner import IVRankCalculator
from src.core.option_chain_scanner import OptionChainScanner


class TradeFlowUnified:
    """
    TradeFlow 統一掃描器
    ====================
    
    整合所有功能：
    - RSI 掃描
    - IV Rank 計算
    - Sell Put 信號
    - Covered Call ETF
    """
    
    def __init__(self, source: str = 'yfinance'):
        self.source = source
        self.data = DataSource(source)
        self.iv_calc = IVRankCalculator()
        self.option_scanner = OptionChainScanner()
    
    def scan_rsi(self, symbols: List[str] = None) -> List[Dict]:
        """掃描 RSI"""
        if symbols is None:
            symbols = get_stocks_by_tier('core')[:20]  # 只掃核心池
        
        results = []
        
        for symbol in symbols:
            rsi = self.data.get_rsi(symbol)
            if rsi:
                results.append({
                    'symbol': symbol,
                    'rsi': rsi,
                    'status': '超賣' if rsi < 30 else '超買' if rsi > 70 else '中性'
                })
        
        return sorted(results, key=lambda x: x['rsi'])
    
    def scan_sell_put(self, symbols: List[str] = None) -> List[Dict]:
        """掃描 Sell Put 機會"""
        if symbols is None:
            symbols = get_stocks_by_tier('core')[:20]
        
        results = []
        
        for symbol in symbols:
            # RSI
            rsi = self.data.get_rsi(symbol)
            
            # IV Rank
            iv_result = self.iv_calc.get_iv_rank(symbol)
            
            # Option Chain
            option_data = self.option_scanner.find_best_puts(symbol)
            
            if iv_result and option_data:
                best = option_data.get('best', {})
                
                # 計算評分
                score = 0
                if rsi and rsi < 30:
                    score += 30
                if iv_result.get('iv_rank', 0) >= 50:
                    score += 30
                if best.get('monthly_return', 0) >= 1:
                    score += 20
                
                results.append({
                    'symbol': symbol,
                    'price': option_data.get('stock_price'),
                    'strike': best.get('strike'),
                    'premium': best.get('premium'),
                    'monthly_return': best.get('monthly_return'),
                    'rsi': rsi,
                    'iv_rank': iv_result.get('iv_rank'),
                    'score': score,
                    'recommendation': '💵 強烈建議' if score >= 70 else '✅ 可以考慮' if score >= 40 else '➡️ 觀望'
                })
        
        return sorted(results, key=lambda x: x['score'], reverse=True)
    
    def scan_all(self) -> Dict:
        """完整掃描"""
        print("\n" + "=" * 70)
        print("📊 TradeFlow 統一掃描")
        print(f"時間：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
        print(f"數據源：{self.data.name}")
        print("=" * 70)
        
        # RSI 掃描
        print("\n📈 RSI 掃描...")
        rsi_results = self.scan_rsi()
        
        oversold = [r for r in rsi_results if r['rsi'] < 30]
        overbought = [r for r in rsi_results if r['rsi'] > 70]
        
        print(f"   超賣: {len(oversold)} 隻")
        print(f"   超買: {len(overbought)} 隻")
        
        # Sell Put 掃描
        print("\n💵 Sell Put 掃描...")
        sell_put_results = self.scan_sell_put()
        
        print(f"   找到 {len(sell_put_results)} 個機會")
        
        # 顯示 Top 5
        if sell_put_results:
            print("\n🏆 Top Sell Put 機會:")
            for i, r in enumerate(sell_put_results[:5], 1):
                print(f"   {i}. {r['symbol']}: Score {r['score']} | "
                      f"月回報 {(r.get('monthly_return') or 0):.2f}% | {r['recommendation']}")
        
        print("\n" + "=" * 70)
        
        return {
            'rsi': rsi_results,
            'sell_put': sell_put_results,
            'timestamp': datetime.now()
        }
    
    def get_daily_summary(self) -> str:
        """獲取每日摘要"""
        results = self.scan_all()
        
        rsi_oversold = [r for r in results['rsi'] if r['rsi'] < 30]
        sell_put_top = results['sell_put'][:5]
        
        summary = f"""
📊 TradeFlow 每日摘要 ({datetime.now().strftime('%Y-%m-%d')})

🔴 RSI 超賣 ({len(rsi_oversold)} 隻):
"""
        
        for r in rsi_oversold[:10]:
            summary += f"• {r['symbol']}: RSI {r['rsi']:.1f}\n"
        
        summary += """
💵 Sell Put Top 5:
"""
        
        for i, r in enumerate(sell_put_top, 1):
            summary += f"{i}. {r['symbol']}: Score {r['score']} | 月回報 {(r.get('monthly_return') or 0):.2f}%\n"
        
        return summary


def main():
    """主程序"""
    import argparse
    
    parser = argparse.ArgumentParser(description='TradeFlow 統一入口')
    parser.add_argument('--source', '-s', choices=['yfinance', 'futu'], 
                       help='數據源')
    parser.add_argument('--rsi', '-r', action='store_true', help='只掃 RSI')
    parser.add_argument('--sell-put', '-p', action='store_true', help='只掃 Sell Put')
    parser.add_argument('--summary', '-m', action='store_true', help='生成每日摘要')
    args = parser.parse_args()
    
    tf = TradeFlowUnified(source=args.source)
    
    if args.rsi:
        results = tf.scan_rsi()
        print("\n📈 RSI 結果:")
        for r in results:
            print(f"  {r['symbol']}: {r['rsi']:.1f} ({r['status']})")
    
    elif args.sell_put:
        results = tf.scan_sell_put()
        print("\n💵 Sell Put 結果:")
        for r in results:
            print(f"  {r['symbol']}: Score {r['score']} | {r['recommendation']}")
    
    elif args.summary:
        print(tf.get_daily_summary())
    
    else:
        # 完整掃描
        tf.scan_all()


if __name__ == '__main__':
    main()
