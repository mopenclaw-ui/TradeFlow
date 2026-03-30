#!/usr/bin/env python3
"""
TradeFlow RSI 掃描器
==================

作者：GTTD CEO
創建：2026-03-31
"""

import os
import sys
from datetime import datetime
import yfinance as yf

# 添加專案路徑
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class RSIScanner:
    """RSI 掃描器 (使用 yfinance)"""
    
    def __init__(self):
        self.watchlist = {
            'US': ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'TSLA', 'AMD', 'INTC', 'NFLX', 'SPY', 'QQQ'],
            'HK': ['0700.HK', '9988.HK', '3690.HK', '1810.HK', '9618.HK']
        }
    
    def calculate_rsi(self, symbol: str) -> tuple:
        """計算 RSI"""
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period='1mo')
            
            if len(hist) < 15:
                return None, None
            
            closes = hist['Close'].tolist()
            
            # RSI 計算
            deltas = [closes[i] - closes[i-1] for i in range(1, len(closes))]
            gains = [d if d > 0 else 0 for d in deltas]
            losses = [-d if d < 0 else 0 for d in deltas]
            
            avg_gain = sum(gains[-14:]) / 14
            avg_loss = sum(losses[-14:]) / 14
            
            if avg_loss == 0:
                rsi = 100
            else:
                rs = avg_gain / avg_loss
                rsi = 100 - (100 / (1 + rs))
            
            return rsi, closes[-1]
            
        except Exception as e:
            return None, None
    
    def scan_us(self) -> list:
        """掃描美股"""
        results = []
        print('\n📈 US Stocks RSI Scan')
        print('=' * 60)
        
        for symbol in self.watchlist['US']:
            rsi, price = self.calculate_rsi(symbol)
            if rsi and price:
                results.append({'symbol': symbol, 'rsi': rsi, 'price': price, 'market': 'US'})
                
                # 狀態
                if rsi < 30:
                    status = '🔴 超賣'
                    signal = '💵 Sell Put'
                elif rsi > 70:
                    status = '🔴 超買'
                    signal = '⚠️ 止盈'
                else:
                    status = '🟢 中性'
                    signal = '➡️ 觀望'
                
                print(f'  {symbol:<8} ${price:<10.2f} RSI: {rsi:>5.1f} {status}')
        
        print('=' * 60)
        return results
    
    def scan_all(self) -> list:
        """掃描全部股票"""
        results = []
        results.extend(self.scan_us())
        return results
    
    def get_sell_put_opportunities(self, results: list = None) -> list:
        """獲取 Sell Put 機會"""
        if results is None:
            results = self.scan_all()
        
        opportunities = []
        
        for r in results:
            if r['rsi'] < 35:  # 低 RSI = 潛在超賣
                strike = r['price'] * 0.95  # 5% OTM
                premium = r['price'] * 0.018  # ~1.8% premium
                monthly_return = (premium / strike) * 100
                
                opportunities.append({
                    'symbol': r['symbol'],
                    'price': r['price'],
                    'strike': strike,
                    'premium': premium,
                    'monthly_return': monthly_return,
                    'rsi': r['rsi']
                })
        
        # 按月回報排序
        opportunities.sort(key=lambda x: x['monthly_return'], reverse=True)
        return opportunities


def main():
    """主程序"""
    scanner = RSIScanner()
    results = scanner.scan_all()
    
    # 顯示 Sell Put 機會
    opportunities = scanner.get_sell_put_opportunities(results)
    
    if opportunities:
        print('\n💵 Sell Put 機會 (RSI < 35):')
        print('-' * 60)
        for opp in opportunities[:5]:
            print(f"  {opp['symbol']:<8} 月回報: {opp['monthly_return']:.2f}%  RSI: {opp['rsi']:.1f}")
        print('-' * 60)


if __name__ == '__main__':
    main()
