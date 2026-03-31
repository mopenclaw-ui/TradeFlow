#!/usr/bin/env python3
"""
TradeFlow Options 回測引擎 v3 (真實數據)
==========================================

使用 yfinance 獲取真實期權 Premium

作者：GTTD CEO
創建：2026-03-31
"""

import os
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv('/home/pveadmin/.openclaw/workspace/projects/TradeFlow/.env')

import yfinance as yf
import numpy as np


@dataclass
class Trade:
    """交易記錄"""
    date: str
    symbol: str
    action: str
    strike: float
    premium: float  # 真實 Premium
    expiry_days: int
    entry_price: float
    exit_price: float
    pnl: float
    result: str


class RealOptionsBacktest:
    """
    使用真實期權數據的回測引擎
    """
    
    def __init__(self, initial_capital: float = 100000):
        self.initial_capital = initial_capital
        self.trades: List[Trade] = []
    
    def calculate_rsi(self, prices: list, period: int = 14) -> float:
        """計算 RSI"""
        if len(prices) < period + 1:
            return 50
        
        deltas = [prices[i] - prices[i-1] for i in range(1, len(prices))]
        gains = [d if d > 0 else 0 for d in deltas]
        losses = [-d if d < 0 else 0 for d in deltas]
        
        avg_gain = sum(gains[-period:]) / period
        avg_loss = sum(losses[-period:]) / period
        
        if avg_loss == 0:
            return 100
        
        rs = avg_gain / avg_loss
        return 100 - (100 / (1 + rs))
    
    def get_real_option_premium(self, symbol: str, strike: float, 
                                is_put: bool = True) -> Optional[float]:
        """
        獲取真實期權 Premium
        
        使用 yfinance 獲取實際市場數據
        """
        try:
            ticker = yf.Ticker(symbol)
            opt = ticker.option_chain()
            
            options = opt.puts if is_put else opt.calls
            
            # 找到最接近 Strike 的期權
            target = options[abs(options['strike'] - strike) == 
                           options['strike'].apply(lambda x: abs(x - strike)).min()]
            
            if target.empty:
                return None
            
            row = target.iloc[0]
            
            # 使用 Bid-Ask 中間價
            bid = row.get('bid', 0)
            ask = row.get('ask', 0)
            last = row.get('lastPrice', 0)
            
            # 優先使用 last，其次是 (bid+ask)/2
            if last > 0:
                return last
            elif bid > 0 and ask > 0:
                return (bid + ask) / 2
            
            return None
            
        except Exception as e:
            return None
    
    def backtest_sell_put_real(self, symbol: str, start: str, end: str) -> List[Trade]:
        """使用真實數據回測 Sell Put"""
        trades = []
        
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(start=start, end=end, period='1mo')
            
            if hist.empty or len(hist) < 60:
                return trades
            
            closes = hist['Close'].tolist()
            dates = hist.index.tolist()
            
            # 滑動窗口（每20天一筆交易）
            for i in range(30, len(closes) - 30, 15):
                prices = closes[:i]
                
                if len(prices) < 30:
                    continue
                
                # 計算 RSI
                rsi = self.calculate_rsi(prices)
                current_price = closes[i]
                
                # 進場條件
                if rsi < 50:
                    # Strike: 5% OTM
                    strike = round(current_price * 0.95 / 5) * 5
                    
                    # 獲取真實 Premium
                    premium = self.get_real_option_premium(symbol, strike, is_put=True)
                    
                    if premium is None or premium < 0.10:
                        continue
                    
                    # 30 天後結算
                    exit_idx = min(i + 20, len(closes) - 1)
                    exit_price = closes[exit_idx]
                    
                    # 計算 P&L
                    if exit_price < strike:
                        # 被行權
                        pnl = premium * 100 - (strike - exit_price) * 100
                        result = 'loss'
                    else:
                        # 收取權利金
                        pnl = premium * 100
                        result = 'win'
                    
                    trade = Trade(
                        date=str(dates[i].date()),
                        symbol=symbol,
                        action='sell_put',
                        strike=strike,
                        premium=premium,
                        expiry_days=30,
                        entry_price=current_price,
                        exit_price=exit_price,
                        pnl=pnl,
                        result=result
                    )
                    
                    trades.append(trade)
        
        except Exception as e:
            pass
        
        return trades
    
    def run(self, symbols: List[str], start: str, end: str) -> Dict:
        """運行回測"""
        
        print("\n" + "=" * 70)
        print("📊 TradeFlow Options 回測引擎 v3 (真實數據)")
        print("=" * 70)
        print(f"\n策略：Sell Put (RSI < 50)")
        print(f"股票：{len(symbols)} 隻")
        print(f"時間：{start} 至 {end}")
        print(f"Premium：真實市場數據 (yfinance)")
        print(f"初始資金：${self.initial_capital:,.0f}")
        print("=" * 70)
        
        all_trades = []
        
        for symbol in symbols:
            print(f"\n📈 回測 {symbol}...", end=" ", flush=True)
            
            trades = self.backtest_sell_put_real(symbol, start, end)
            all_trades.extend(trades)
            
            print(f"{len(trades)} 筆交易")
        
        self.trades = all_trades
        
        if not all_trades:
            print("\n⚠️ 沒有交易記錄")
            return {}
        
        # 統計
        wins = [t for t in all_trades if t.result == 'win']
        losses = [t for t in all_trades if t.result == 'loss']
        
        total_pnl = sum(t.pnl for t in all_trades)
        win_rate = len(wins) / len(all_trades) * 100
        
        avg_win = np.mean([t.pnl for t in wins]) if wins else 0
        avg_loss = abs(np.mean([t.pnl for t in losses])) if losses else 0
        
        # 年化
        years = (datetime.strptime(end, '%Y-%m-%d') - 
                 datetime.strptime(start, '%Y-%m-%d')).days / 365
        annual_return = (total_pnl / self.initial_capital / years * 100) if years > 0 else 0
        
        print("\n" + "=" * 70)
        print("📊 回測結果 (真實 Premium)")
        print("=" * 70)
        
        print(f"\n📈 交易統計:")
        print(f"   總交易次數：{len(all_trades)}")
        print(f"   盈利交易：{len(wins)} ({win_rate:.1f}%)")
        print(f"   虧損交易：{len(losses)} ({100-win_rate:.1f}%)")
        
        print(f"\n💰 收益統計:")
        print(f"   總損益：${total_pnl:,.2f}")
        print(f"   平均盈利：${avg_win:,.2f}")
        print(f"   平均虧損：${avg_loss:,.2f}")
        
        if avg_loss > 0:
            profit_factor = avg_win / avg_loss
            print(f"   盈虧比：{profit_factor:.2f}")
        
        print(f"   年化回報：{annual_return:.1f}%")
        
        # 評估
        print(f"\n📊 評估:")
        if win_rate >= 65 and annual_return >= 15:
            print("   🎯 評估：✅ 策略有效")
        elif win_rate >= 55 and annual_return >= 8:
            print("   🎯 評估：🟡 策略可用")
        elif win_rate >= 50:
            print("   🎯 評估：🟠 需優化")
        else:
            print("   🎯 評估：🔴 需重新設計")
        
        # 顯示交易記錄
        print(f"\n📋 交易記錄 (前10筆):")
        print("-" * 70)
        for i, t in enumerate(all_trades[:10], 1):
            emoji = "✅" if t.result == 'win' else "❌"
            print(f"{i}. {t.date} | {t.symbol} | Strike ${t.strike:.0f} | "
                  f"Premium ${t.premium:.2f} | P&L ${t.pnl:.2f} {emoji}")
        
        print("=" * 70)
        
        return {
            'total_trades': len(all_trades),
            'wins': len(wins),
            'losses': len(losses),
            'win_rate': win_rate,
            'total_pnl': total_pnl,
            'annual_return': annual_return,
            'trades': all_trades
        }


def main():
    """主程序"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Options 回測 (真實數據)')
    parser.add_argument('--symbols', '-s', nargs='+', 
                       default=['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA'],
                       help='股票列表')
    parser.add_argument('--start', default='2024-01-01', help='開始日期')
    parser.add_argument('--end', default='2025-03-31', help='結束日期')
    parser.add_argument('--capital', type=float, default=100000, help='初始資金')
    args = parser.parse_args()
    
    backtest = RealOptionsBacktest(initial_capital=args.capital)
    results = backtest.run(args.symbols, args.start, args.end)
    
    return results


if __name__ == '__main__':
    main()
