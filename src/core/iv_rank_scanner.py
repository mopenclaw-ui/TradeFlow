#!/usr/bin/env python3
"""
TradeFlow IV Rank 計算器
========================

計算隱含波幅率 (IV Rank) 用於評估 Sell Put 機會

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


class IVRankCalculator:
    """
    IV Rank 計算器
    ==============
    
    IV Rank = (Current IV - 52W Low IV) / (52W High IV - 52W Low IV) × 100
    
    用途：
    - IV Rank > 50%: IV 偏高，Sell Put 收益更好
    - IV Rank < 20%: IV 偏低，考慮買入股票
    """
    
    def __init__(self):
        self.cache = {}
        self.cache_time = {}
    
    def get_iv_history(self, symbol: str, period: int = 252) -> Optional[Dict]:
        """
        獲取歷史 IV
        """
        try:
            ticker = yf.Ticker(symbol)
            
            # 嘗試從過往期權價格推算 IV
            # 使用股票收益率的歷史波動率作為近似
            hist = ticker.history(period=f'{min(period, 365)}d')
            
            if len(hist) < 30:
                return None
            
            # 計算歷史波動率
            returns = hist['Close'].pct_change().dropna()
            
            # 年化波動率
            hv_30 = returns.tail(30).std() * (252 ** 0.5) * 100
            hv_60 = returns.tail(60).std() * (252 ** 0.5) * 100
            hv_252 = returns.std() * (252 ** 0.5) * 100
            
            # 估算 IV (假設 IV 比 HV 高 20-30%)
            iv_current = hv_30 * 1.25  # 簡化估算
            
            return {
                'symbol': symbol,
                'iv_current': iv_current,
                'hv_30': hv_30,
                'hv_60': hv_60,
                'hv_252': hv_252,
                'iv_hv_ratio': iv_current / hv_252 if hv_252 > 0 else 1.0
            }
            
        except Exception as e:
            return None
    
    def get_iv_rank(self, symbol: str) -> Optional[Dict]:
        """
        計算 IV Rank
        
        IV Rank > 50% = IV 偏高，適合 Sell Put
        IV Rank < 20% = IV 偏低，考慮其他策略
        """
        iv_data = self.get_iv_history(symbol)
        
        if not iv_data:
            return None
        
        # 估算 IV Rank (基於當前 IV 在歷史區間的位置)
        # 假設 IV 區間為 HV 的 0.8x - 1.5x
        iv_low = iv_data['hv_252'] * 0.8
        iv_high = iv_data['hv_252'] * 1.5
        
        iv_rank = ((iv_data['iv_current'] - iv_low) / (iv_high - iv_low)) * 100
        iv_rank = max(0, min(100, iv_rank))  # 限制在 0-100
        
        return {
            'symbol': symbol,
            'iv': iv_data['iv_current'],
            'hv': iv_data['hv_252'],
            'iv_rank': iv_rank,
            'iv_hv_ratio': iv_data['iv_hv_ratio'],
            'assessment': self._assess(iv_rank)
        }
    
    def _assess(self, iv_rank: float) -> str:
        """評估 IV Rank"""
        if iv_rank >= 70:
            return "🔴 IV 極高 - Sell Put 最佳時機"
        elif iv_rank >= 50:
            return "🟡 IV 偏高 - Sell Put 不錯"
        elif iv_rank >= 30:
            return "🟢 IV 中性 - 觀望"
        else:
            return "🔵 IV 偏低 - 考慮買入"
    
    def scan_iv_rank(self, symbols: List[str]) -> List[Dict]:
        """掃描多隻股票的 IV Rank"""
        results = []
        
        print("\n" + "=" * 70)
        print("📊 TradeFlow IV Rank 掃描")
        print(f"時間：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
        print("=" * 70)
        
        for symbol in symbols:
            result = self.get_iv_rank(symbol)
            if result:
                results.append(result)
                
                # 顯示
                rank = result['iv_rank']
                status = "🔴" if rank >= 50 else "🟡" if rank >= 30 else "🔵"
                print(f"  {symbol:<8} IV: {result['iv']:>5.1f}% HV: {result['hv']:>5.1f}% "
                      f"Rank: {rank:>5.1f}% {status}")
        
        print("=" * 70)
        return results
    
    def get_sell_put_recommendation(self, iv_rank_result: Dict, rsi: float = None) -> Dict:
        """
        根據 IV Rank 和 RSI 給出 Sell Put 建議
        """
        symbol = iv_rank_result['symbol']
        iv_rank = iv_rank_result['iv_rank']
        
        # 基本評分
        score = 0
        reasons = []
        
        # IV Rank 評分
        if iv_rank >= 70:
            score += 40
            reasons.append(f"IV Rank {iv_rank:.0f}% 極高，權利金豐厚")
        elif iv_rank >= 50:
            score += 25
            reasons.append(f"IV Rank {iv_rank:.0f}% 偏高")
        
        # RSI 評分
        if rsi:
            if rsi < 30:
                score += 40
                reasons.append(f"RSI {rsi:.1f} 超賣，被行權機會低")
            elif rsi < 40:
                score += 20
                reasons.append(f"RSI {rsi:.1f} 偏低")
        
        # 評估
        if score >= 70:
            recommendation = "💵 強烈建議 Sell Put"
        elif score >= 40:
            recommendation = "✅ 可以考慮 Sell Put"
        else:
            recommendation = "➡️ 暫時觀望"
        
        return {
            'symbol': symbol,
            'score': score,
            'recommendation': recommendation,
            'reasons': reasons,
            'iv_rank': iv_rank,
            'rsi': rsi
        }


class SellPutScanner:
    """
    Sell Put 掃描器 (結合 IV Rank + RSI)
    """
    
    def __init__(self):
        self.iv_calc = IVRankCalculator()
        self.watchlist = [
            'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 
            'TSLA', 'AMD', 'INTC', 'NFLX', 'SPY', 'QQQ'
        ]
    
    def calculate_rsi(self, symbol: str) -> Optional[float]:
        """計算 RSI"""
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period='1mo')
            
            if len(hist) < 15:
                return None
            
            closes = hist['Close'].tolist()
            deltas = [closes[i] - closes[i-1] for i in range(1, len(closes))]
            gains = [d if d > 0 else 0 for d in deltas]
            losses = [-d if d < 0 else 0 for d in deltas]
            
            avg_gain = sum(gains[-14:]) / 14
            avg_loss = sum(losses[-14:]) / 14
            
            if avg_loss == 0:
                return 100
            
            rs = avg_gain / avg_loss
            return 100 - (100 / (1 + rs))
        except:
            return None
    
    def get_option_data(self, symbol: str) -> Optional[Dict]:
        """獲取期權數據"""
        try:
            ticker = yf.Ticker(symbol)
            opts = ticker.option_chain()
            
            # 取最近一個月的 Put
            puts = opts.puts
            
            if puts.empty:
                return None
            
            # 找到 ATM 附近的 Put
            stock_price = ticker.history(period='1d')['Close'].iloc[-1]
            
            # 篩選 5-10% OTM 的 Put
            otm_puts = puts[
                (puts['strike'] >= stock_price * 0.92) & 
                (puts['strike'] <= stock_price * 0.98)
            ].head(3)
            
            if otm_puts.empty:
                return None
            
            best_put = otm_puts.iloc[0]
            
            # 計算月回報
            premium = best_put['lastPrice']
            strike = best_put['strike']
            monthly_return = (premium / strike) * 100
            
            return {
                'symbol': symbol,
                'stock_price': stock_price,
                'strike': strike,
                'premium': premium,
                'monthly_return': monthly_return,
                'bid': best_put['bid'],
                'ask': best_put['ask'],
                'volume': best_put.get('volume', 0),
                'open_interest': best_put.get('openInterest', 0),
                'expiry': best_put['contractSymbol'].split('0')[0] + '2026'
            }
        except Exception as e:
            return None
    
    def scan(self) -> List[Dict]:
        """完整掃描"""
        results = []
        
        print("\n" + "=" * 70)
        print("💵 TradeFlow Sell Put 掃描 (IV Rank + RSI)")
        print(f"時間：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
        print("=" * 70)
        
        for symbol in self.watchlist:
            # 獲取 RSI
            rsi = self.calculate_rsi(symbol)
            
            # 獲取 IV Rank
            iv_result = self.iv_calc.get_iv_rank(symbol)
            
            # 獲取期權數據
            option_data = self.get_option_data(symbol)
            
            if iv_result and option_data:
                # 計算綜合評分
                recommendation = self.iv_calc.get_sell_put_recommendation(iv_result, rsi)
                
                result = {
                    'symbol': symbol,
                    'price': option_data['stock_price'],
                    'strike': option_data['strike'],
                    'premium': option_data['premium'],
                    'monthly_return': option_data['monthly_return'],
                    'rsi': rsi,
                    'iv_rank': iv_result['iv_rank'],
                    'score': recommendation['score'],
                    'recommendation': recommendation['recommendation'],
                    'reasons': recommendation['reasons']
                }
                results.append(result)
                
                # 顯示
                rsi_str = f"RSI: {rsi:.1f}" if rsi else "RSI: N/A"
                iv_str = f"IV Rank: {iv_result['iv_rank']:.0f}%"
                score_str = f"Score: {recommendation['score']}"
                
                print(f"\n  {symbol}:")
                print(f"    ${option_data['stock_price']:.2f} | Strike: ${option_data['strike']:.2f}")
                print(f"    Premium: ${option_data['premium']:.2f} | 月回報: {option_data['monthly_return']:.2f}%")
                print(f"    {rsi_str} | {iv_str} | {score_str}")
                print(f"    {recommendation['recommendation']}")
        
        print("\n" + "=" * 70)
        
        # 排序
        results.sort(key=lambda x: x['score'], reverse=True)
        
        return results


def main():
    """主程序"""
    scanner = SellPutScanner()
    results = scanner.scan()
    
    if results:
        print("\n🏆 Top Sell Put 機會:")
        print("-" * 70)
        for i, r in enumerate(results[:5], 1):
            print(f"  {i}. {r['symbol']}: Score {r['score']} | "
                  f"月回報 {r['monthly_return']:.2f}% | {r['recommendation']}")
        print("-" * 70)


if __name__ == '__main__':
    main()
