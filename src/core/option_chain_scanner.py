#!/usr/bin/env python3
"""
TradeFlow Option Chain Scanner
==============================

掃描期權鏈，尋找最佳 Sell Put 機會

作者：GTTD CEO
創建：2026-03-31
"""

import os
import sys
from datetime import datetime, timedelta
from typing import Optional, Dict, List
import yfinance as yf

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv('/home/pveadmin/.openclaw/workspace/projects/TradeFlow/.env')


class OptionChainScanner:
    """
    期權鏈掃描器
    =============
    
    功能：
    - 掃描 ATM/OTM Put
    - 計算合理 Strike Price
    - 估算 Premium
    - 評估機會
    """
    
    def __init__(self):
        self.watchlist = [
            'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 
            'TSLA', 'AMD', 'INTC', 'NFLX', 'SPY', 'QQQ'
        ]
    
    def get_option_chain(self, symbol: str, days_to_expiry: int = 30) -> Optional[Dict]:
        """
        獲取期權鏈信息
        """
        try:
            ticker = yf.Ticker(symbol)
            
            # 獲取股票現價
            hist = ticker.history(period='1d')
            if hist.empty:
                return None
            
            current_price = hist['Close'].iloc[-1]
            
            # 獲取期權鏈
            opt = ticker.option_chain()
            
            # 根據日期選擇近月合約
            # 這裡我們分析所有合约，取 ATM 附近的
            puts = opt.puts
            
            # 計算 ATM Strike
            atm_strike = round(current_price / 5) * 5  #  round to nearest 5
            
            # 找到最近的到期日
            expirations = puts['contractSymbol'].apply(
                lambda x: datetime.strptime(x.split('P')[0][-6:], '%y%m%d')
            )
            
            return {
                'symbol': symbol,
                'current_price': current_price,
                'atm_strike': atm_strike,
                'puts': puts,
                'calls': opt.calls
            }
            
        except Exception as e:
            return None
    
    def analyze_put(self, put_row, stock_price: float, days: int = 30) -> Dict:
        """分析單個 Put"""
        strike = put_row['strike']
        premium = put_row.get('lastPrice', 0) or put_row.get('bid', 0)
        
        if premium <= 0:
            # 估算 premium (使用 Black-Scholes 簡化版)
            # 假設 IV = 30%
            import math
            T = days / 365
            K = strike
            S = stock_price
            r = 0.05
            sigma = 0.30
            
            if S > 0 and K > 0 and T > 0:
                d1 = (math.log(S/K) + (r + 0.5*sigma**2)*T) / (sigma*math.sqrt(T))
                d2 = d1 - sigma*math.sqrt(T)
                
                # Put price approximation
                premium = K * math.exp(-r*T) * max(0, -d2/S)
                premium = min(premium, K * 0.1)  # 上限
        
        # 計算回報
        if strike > 0 and premium > 0:
            margin_required = strike * 100  # 1 contract = 100 shares
            potential_return = (premium / margin_required) * 100
            monthly_return = potential_return * (30 / days) if days > 0 else 0
        else:
            margin_required = 0
            potential_return = 0
            monthly_return = 0
        
        return {
            'strike': strike,
            'premium': premium,
            'margin_required': margin_required,
            'potential_return': potential_return,
            'monthly_return': monthly_return,
            'bid': put_row.get('bid', 0),
            'ask': put_row.get('ask', 0),
            'volume': put_row.get('volume', 0),
            'open_interest': put_row.get('openInterest', 0),
            'iv': put_row.get('impliedVolatility', 0) * 100 if put_row.get('impliedVolatility') else 0
        }
    
    def find_best_puts(self, symbol: str, num_strikes: int = 5) -> Optional[Dict]:
        """
        找到最佳 Put 機會
        """
        chain = self.get_option_chain(symbol)
        
        if not chain:
            return None
        
        puts = chain['puts']
        stock_price = chain['current_price']
        
        # 篩選 5-15% OTM 的 Put
        otm_range = (stock_price * 0.85, stock_price * 0.95)
        candidate_puts = puts[
            (puts['strike'] >= otm_range[0]) & 
            (puts['strike'] <= otm_range[1])
        ].copy()
        
        if candidate_puts.empty:
            return None
        
        # 分析每個候選
        analysis = []
        for _, put in candidate_puts.iterrows():
            an = self.analyze_put(put, stock_price)
            an['distance_from ATM'] = ((put['strike'] - stock_price) / stock_price) * 100
            analysis.append(an)
        
        # 按月回報排序
        analysis.sort(key=lambda x: x['monthly_return'], reverse=True)
        
        return {
            'symbol': symbol,
            'stock_price': stock_price,
            'candidates': analysis[:num_strikes]
        }
    
    def scan(self, symbols: List[str] = None) -> List[Dict]:
        """掃描所有股票"""
        if symbols is None:
            symbols = self.watchlist
        
        results = []
        
        print("\n" + "=" * 80)
        print("📊 TradeFlow Option Chain Scanner")
        print(f"時間：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
        print("=" * 80)
        
        for symbol in symbols:
            result = self.find_best_puts(symbol)
            
            if result and result['candidates']:
                best = result['candidates'][0]
                
                # 評估
                score = 0
                reasons = []
                
                # IV 評估
                if best['iv'] > 40:
                    score += 30
                    reasons.append(f"IV {best['iv']:.0f}% 高")
                elif best['iv'] > 25:
                    score += 15
                    reasons.append(f"IV {best['iv']:.0f}% 中")
                
                # 月回報評估
                if best['monthly_return'] > 3:
                    score += 40
                    reasons.append(f"月回報 {best['monthly_return']:.1f}%")
                elif best['monthly_return'] > 2:
                    score += 25
                    reasons.append(f"月回報 {best['monthly_return']:.1f}%")
                elif best['monthly_return'] > 1:
                    score += 10
                    reasons.append(f"月回報 {best['monthly_return']:.1f}%")
                
                # OTM 程度
                dist = abs(best['distance_from ATM'])
                if 3 <= dist <= 8:
                    score += 20
                    reasons.append(f"OTM {dist:.1f}% 適中")
                
                result['score'] = score
                result['best'] = best
                result['reasons'] = reasons
                
                results.append(result)
                
                # 顯示
                status = "💵" if score >= 60 else "✅" if score >= 40 else "➡️"
                print(f"\n{status} {symbol}: ${result['stock_price']:.2f}")
                print(f"   Strike: ${best['strike']:.0f} | Premium: ${best['premium']:.2f}")
                print(f"   月回報: {best['monthly_return']:.2f}% | IV: {best['iv']:.0f}%")
                print(f"   Score: {score} | {' | '.join(reasons)}")
        
        print("\n" + "=" * 80)
        
        # 按分數排序
        results.sort(key=lambda x: x.get('score', 0), reverse=True)
        
        return results
    
    def get_top_opportunities(self, results: List[Dict] = None) -> List[Dict]:
        """獲取最佳機會"""
        if results is None:
            results = self.scan()
        
        return results[:5] if results else []


def main():
    """主程序"""
    scanner = OptionChainScanner()
    results = scanner.scan()
    
    if results:
        print("\n🏆 Top Sell Put 機會:")
        print("-" * 80)
        
        for i, r in enumerate(results[:5], 1):
            best = r['best']
            print(f"{i}. {r['symbol']}: ${r['stock_price']:.2f}")
            print(f"   Strike: ${best['strike']:.0f} | 月回報: {best['monthly_return']:.2f}%")
            print(f"   IV: {best['iv']:.0f}% | Score: {r['score']}")
            print()


if __name__ == '__main__':
    main()
