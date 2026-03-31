#!/usr/bin/env python3
"""
TradeFlow Covered Call 系統
==========================

 Covered Call 策略：
 1. 持有正股
 2. 賣出 Call Option 收取權利金
 3. 目標：增加持股收入

 Covered Call vs Sell Put：
 - Covered Call：持有正股，睇好後市
 - Sell Put：無正股，收保費，睇淡或中性

作者：GTTD CEO
創建：2026-03-31
"""

import os
import sys
from dataclasses import dataclass
from typing import Optional, Dict, List
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv('/home/pveadmin/.openclaw/workspace/projects/TradeFlow/.env')


@dataclass
class CoveredCall:
    """Covered Call 倉位"""
    symbol: str
    shares: int
    avg_cost: float
    strike: float
    premium: float
    expiry_days: int  # 到期日
    current_price: float = 0
    
    @property
    def cost_basis(self) -> float:
        return self.shares * self.avg_cost
    
    @property
    def premium_income(self) -> float:
        return self.shares * self.premium
    
    @property
    def break_even(self) -> float:
        return self.avg_cost - self.premium
    
    @property
    def max_profit(self) -> float:
        """最大利潤（如果股價 >= Strike）"""
        if self.current_price == 0:
            return (self.strike - self.avg_cost) * self.shares + self.premium_income
        return (self.strike - self.avg_cost) * self.shares + self.premium_income
    
    @property
    def max_profit_pct(self) -> float:
        """最大利潤百分比"""
        if self.cost_basis == 0:
            return 0
        return (self.max_profit / self.cost_basis) * 100
    
    @property
    def assignment_probability(self) -> float:
        """被行權概率"""
        if self.current_price == 0:
            return 50
        
        # 股價高於 Strike，越高被行權概率越高
        if self.current_price >= self.strike:
            distance = (self.current_price - self.strike) / self.strike
            return min(95, 80 + distance * 15)
        else:
            # 股價低於 Strike，有機會回到 Strike
            distance = (self.strike - self.current_price) / self.strike
            return max(20, 50 - distance * 30)


class CoveredCallScanner:
    """
    Covered Call 掃描器
    ====================
    
    找出適合 Covered Call 的股票
    """
    
    def __init__(self):
        self.watchlist = [
            'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA',
            'TSLA', 'AMD', 'INTC', 'JPM', 'BAC', 'WMT', 'HD'
        ]
    
    def calculate_iv_rank(self, symbol: str) -> Optional[float]:
        """估算 IV Rank"""
        try:
            import yfinance as yf
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period='1mo')
            
            if len(hist) < 20:
                return None
            
            returns = hist['Close'].pct_change().dropna()
            hv_30 = returns.tail(30).std() * (252 ** 0.5) * 100
            hv_252 = returns.std() * (252 ** 0.5) * 100
            
            # IV Rank 估算
            iv_rank = ((hv_30 * 1.25 - hv_252 * 0.8) / (hv_252 * 0.7)) * 100
            return max(0, min(100, iv_rank))
        except:
            return None
    
    def get_call_options(self, symbol: str) -> Optional[List[Dict]]:
        """獲取 Call Options"""
        try:
            import yfinance as yf
            ticker = yf.Ticker(symbol)
            opt = ticker.option_chain()
            calls = opt.calls
            
            if calls.empty:
                return None
            
            # 找到 ATM 附近的 Call
            stock_price = ticker.history(period='1d')['Close'].iloc[-1]
            
            # 選擇 5-15% ITM 的 Call
            otm_calls = calls[
                (calls['strike'] >= stock_price * 1.00) & 
                (calls['strike'] <= stock_price * 1.15)
            ].head(5)
            
            results = []
            for _, call in otm_calls.iterrows():
                results.append({
                    'strike': call['strike'],
                    'premium': call.get('lastPrice', 0) or call.get('bid', 0),
                    'bid': call.get('bid', 0),
                    'ask': call.get('ask', 0),
                    'iv': call.get('impliedVolatility', 0) * 100,
                    'volume': call.get('volume', 0)
                })
            
            return results
        except:
            return None
    
    def evaluate_covered_call(self, symbol: str, shares: int = 100) -> Optional[Dict]:
        """
        評估 Covered Call 機會
        """
        try:
            import yfinance as yf
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period='1d')
            
            if hist.empty:
                return None
            
            current_price = hist['Close'].iloc[-1]
            
            # 估算持倉成本
            hist_1m = ticker.history(period='1mo')
            if len(hist_1m) < 5:
                return None
            
            avg_cost = hist_1m['Close'].mean()
            
            # 獲取 Call Options
            calls = self.get_call_options(symbol)
            
            if not calls:
                return None
            
            # 選擇最佳 Call
            best_call = max(calls, key=lambda x: x['premium'] if x['premium'] > 0 else 0)
            
            if best_call['premium'] <= 0:
                return None
            
            # 創建 Covered Call 對象
            cc = CoveredCall(
                symbol=symbol,
                shares=shares,
                avg_cost=avg_cost,
                strike=best_call['strike'],
                premium=best_call['premium'],
                expiry_days=30,
                current_price=current_price
            )
            
            # IV Rank
            iv_rank = self.calculate_iv_rank(symbol)
            
            # 評估
            score = 0
            factors = []
            
            # Premium 評估
            monthly_return = (cc.premium_income / cc.cost_basis) * 100
            if monthly_return >= 2:
                score += 30
                factors.append(f"月回報 {monthly_return:.1f}% 高")
            elif monthly_return >= 1:
                score += 20
                factors.append(f"月回報 {monthly_return:.1f}% 中")
            else:
                score += 10
                factors.append(f"月回報 {monthly_return:.1f}% 低")
            
            # IV Rank 評估
            if iv_rank and iv_rank >= 50:
                score += 25
                factors.append(f"IV Rank {iv_rank:.0f}% 高")
            
            # 被行權概率
            if cc.assignment_probability >= 70:
                score += 15
                factors.append("被行權概率高")
            elif cc.assignment_probability <= 50:
                score += 20
                factors.append("被行權概率低")
            
            # 建議
            if score >= 70:
                recommendation = "💵 強烈建議"
            elif score >= 50:
                recommendation = "✅ 可以考慮"
            else:
                recommendation = "⚠️ 謹慎"
            
            return {
                'symbol': symbol,
                'current_price': current_price,
                'avg_cost': avg_cost,
                'strike': cc.strike,
                'premium': cc.premium,
                'premium_income': cc.premium_income,
                'break_even': cc.break_even,
                'max_profit': cc.max_profit,
                'max_profit_pct': cc.max_profit_pct,
                'monthly_return': monthly_return,
                'assignment_prob': cc.assignment_probability,
                'iv_rank': iv_rank,
                'score': score,
                'factors': factors,
                'recommendation': recommendation
            }
            
        except Exception as e:
            return None
    
    def scan(self) -> List[Dict]:
        """掃描所有股票"""
        results = []
        
        print("\n" + "=" * 70)
        print("📊 TradeFlow Covered Call 掃描")
        print(f"時間：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
        print("=" * 70)
        
        for symbol in self.watchlist:
            result = self.evaluate_covered_call(symbol)
            
            if result and result['score'] > 0:
                results.append(result)
                
                status = "💵" if result['score'] >= 70 else "✅" if result['score'] >= 50 else "⚠️"
                
                print(f"\n{status} {symbol}: ${result['current_price']:.2f}")
                print(f"   Strike: ${result['strike']:.2f} | Premium: ${result['premium']:.2f}")
                print(f"   月回報: {result['monthly_return']:.2f}% | Score: {result['score']}")
                print(f"   {result['recommendation']}")
        
        print("\n" + "=" * 70)
        
        # 排序
        results.sort(key=lambda x: x['score'], reverse=True)
        
        return results


def main():
    """主程序"""
    scanner = CoveredCallScanner()
    results = scanner.scan()
    
    if results:
        print("\n🏆 Top Covered Call 機會:")
        print("-" * 70)
        for i, r in enumerate(results[:5], 1):
            print(f"{i}. {r['symbol']}: Score {r['score']} | 月回報 {r['monthly_return']:.2f}% | {r['recommendation']}")
        print("-" * 70)


if __name__ == '__main__':
    main()
