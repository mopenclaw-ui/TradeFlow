#!/usr/bin/env python3
"""
TradeFlow Sell Put 回測系統
==========================

回測驗證 Sell Put 策略效果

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
    symbol: str
    entry_date: str
    entry_price: float
    strike: float
    premium: float
    exit_date: str
    exit_price: float
    pnl: float
    return_pct: float
    result: str  # 'win', 'loss', 'breakeven'


class SellPutBacktest:
    """
    Sell Put 回測系統
    =================
    
    策略規則：
    - 當 RSI < 30 且 IV Rank > 50% 時，賣出 Put
    - Strike 選擇 ATM 或 5% OTM
    - 到期日：30 天後
    - 止損：股價跌破 Strike 的 90%
    """
    
    def __init__(self, initial_capital: float = 100000):
        self.initial_capital = initial_capital
        self.trades: List[Trade] = []
        self.capital = initial_capital
    
    def calculate_rsi(self, prices: List[float], period: int = 14) -> float:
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
    
    def calculate_iv(self, prices: List[float]) -> float:
        """計算歷史波動率 (近似 IV)"""
        if len(prices) < 20:
            return 30
        
        returns = np.diff(np.log(prices))
        hv = np.std(returns) * np.sqrt(252) * 100
        
        # IV 通常比 HV 高 20-30%
        return hv * 1.25
    
    def estimate_premium(self, stock_price: float, strike: float, 
                        days_to_expiry: int, iv: float) -> float:
        """估算 Put Premium (簡化 Black-Scholes)"""
        import math
        
        T = days_to_expiry / 365
        K = strike
        S = stock_price
        r = 0.05
        sigma = iv / 100
        
        if S <= 0 or K <= 0 or T <= 0:
            return 0
        
        d1 = (math.log(S/K) + (r + 0.5*sigma**2)*T) / (sigma*math.sqrt(T))
        d2 = d1 - sigma*math.sqrt(T)
        
        # Put price
        premium = K * math.exp(-r*T) * max(0, -d2/S)
        return min(premium, K * 0.1)  # 上限為 Strike 的 10%
    
    def backtest_symbol(self, symbol: str, start_date: str, 
                        end_date: str) -> List[Trade]:
        """回測單個股票"""
        trades = []
        
        try:
            ticker = yf.Ticker(symbol)
            
            # 獲取歷史數據
            hist = ticker.history(start=start_date, end=end_date, period='1mo')
            
            if hist.empty or len(hist) < 60:
                return trades
            
            closes = hist['Close'].tolist()
            dates = hist.index.tolist()
            
            # 滑動窗口回測
            for i in range(30, len(closes) - 30):
                prices = closes[:i]
                
                if len(prices) < 30:
                    continue
                
                # 計算 RSI 和 IV
                rsi = self.calculate_rsi(prices)
                iv = self.calculate_iv(prices)
                iv_rank = min(100, max(0, (iv - 20) / 40 * 100))  # 估算 IV Rank
                
                current_price = closes[i]
                current_date = dates[i]
                
                # 進場條件
                if rsi < 30 and iv_rank > 50:
                    # 計算 Strike (5% OTM)
                    strike = round(current_price * 0.95 / 5) * 5
                    
                    # 估算 Premium
                    premium = self.estimate_premium(current_price, strike, 30, iv)
                    
                    if premium <= 0:
                        continue
                    
                    # 記錄進場
                    entry_price = current_price
                    entry_date = current_date
                    
                    # 模擬 30 天後的情況
                    exit_idx = min(i + 30, len(closes) - 1)
                    exit_price = closes[exit_idx]
                    exit_date = dates[exit_idx]
                    
                    # 計算 P&L
                    margin_required = strike * 100
                    
                    # 如果股價跌破 Strike，被 assignment
                    if exit_price < strike:
                        # 被行權，虧損
                        pnl = premium * 100 - (strike - exit_price) * 100
                        result = 'loss'
                    else:
                        # 成功收取權利金
                        pnl = premium * 100
                        result = 'win'
                    
                    return_pct = (pnl / margin_required) * 100
                    
                    trade = Trade(
                        symbol=symbol,
                        entry_date=str(entry_date.date()),
                        entry_price=entry_price,
                        strike=strike,
                        premium=premium,
                        exit_date=str(exit_date.date()),
                        exit_price=exit_price,
                        pnl=pnl,
                        return_pct=return_pct,
                        result=result
                    )
                    
                    trades.append(trade)
            
        except Exception as e:
            pass
        
        return trades
    
    def run_backtest(self, symbols: List[str], 
                     start_date: str = '2020-01-01',
                     end_date: str = '2025-12-31') -> Dict:
        """運行完整回測"""
        
        print("\n" + "=" * 70)
        print("📊 TradeFlow Sell Put 回測")
        print("=" * 70)
        print(f"\n策略：RSI < 30 + IV Rank > 50%")
        print(f"股票：{len(symbols)} 隻")
        print(f"時間：{start_date} 至 {end_date}")
        print(f"初始資金：${self.initial_capital:,.0f}")
        print("=" * 70)
        
        all_trades = []
        
        for symbol in symbols:
            print(f"\n📈 回測 {symbol}...")
            trades = self.backtest_symbol(symbol, start_date, end_date)
            all_trades.extend(trades)
            if trades:
                print(f"   完成 {len(trades)} 筆交易")
        
        self.trades = all_trades
        
        # 計算統計
        if not all_trades:
            print("\n⚠️ 沒有交易記錄")
            return {}
        
        wins = [t for t in all_trades if t.result == 'win']
        losses = [t for t in all_trades if t.result == 'loss']
        
        total_pnl = sum(t.pnl for t in all_trades)
        win_rate = len(wins) / len(all_trades) * 100
        
        avg_win = np.mean([t.pnl for t in wins]) if wins else 0
        avg_loss = np.mean([t.pnl for t in losses]) if losses else 0
        
        profit_factor = abs(avg_win / avg_loss) if avg_loss != 0 else 0
        
        # 年化
        years = (datetime.strptime(end_date, '%Y-%m-%d') - 
                 datetime.strptime(start_date, '%Y-%m-%d')).days / 365
        annual_return = (total_pnl / self.initial_capital / years * 100) if years > 0 else 0
        
        print("\n" + "=" * 70)
        print("📊 回測結果")
        print("=" * 70)
        
        print(f"\n📈 交易統計:")
        print(f"   總交易次數：{len(all_trades)}")
        print(f"   盈利交易：{len(wins)} ({win_rate:.1f}%)")
        print(f"   虧損交易：{len(losses)} ({100-win_rate:.1f}%)")
        
        print(f"\n💰 收益統計:")
        print(f"   總損益：${total_pnl:,.2f}")
        print(f"   平均盈利：${avg_win:,.2f}")
        print(f"   平均虧損：${avg_loss:,.2f}")
        print(f"   盈虧比：{profit_factor:.2f}")
        print(f"   年化回報：{annual_return:.1f}%")
        
        print(f"\n📊 信心評估:")
        
        # 評估策略好壞
        if win_rate >= 70 and annual_return >= 20:
            assessment = "🟢 優秀"
        elif win_rate >= 60 and annual_return >= 10:
            assessment = "🟡 良好"
        elif win_rate >= 50:
            assessment = "🟠 一般"
        else:
            assessment = "🔴 需改進"
        
        print(f"   評估：{assessment}")
        print(f"   Win Rate 需要：60%+ ({win_rate:.1f}%)")
        print(f"   年化回報需要：10%+ ({annual_return:.1f}%)")
        
        print("\n" + "=" * 70)
        
        return {
            'total_trades': len(all_trades),
            'wins': len(wins),
            'losses': len(losses),
            'win_rate': win_rate,
            'total_pnl': total_pnl,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_factor': profit_factor,
            'annual_return': annual_return,
            'trades': all_trades
        }


def main():
    """主程序"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Sell Put 回測')
    parser.add_argument('--symbols', '-s', nargs='+', 
                       default=['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA'],
                       help='股票列表')
    parser.add_argument('--start', default='2020-01-01', help='開始日期')
    parser.add_argument('--end', default='2025-12-31', help='結束日期')
    parser.add_argument('--capital', type=float, default=100000, help='初始資金')
    args = parser.parse_args()
    
    backtest = SellPutBacktest(initial_capital=args.capital)
    results = backtest.run_backtest(args.symbols, args.start, args.end)
    
    return results


if __name__ == '__main__':
    main()
