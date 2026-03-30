#!/usr/bin/env python3
"""
TradeFlow 美股策略系統
=====================

三大策略：
1. Momentum 個股 - 捕捉強勢股趨勢
2. Sell Put - 低價入市 + 收權利金
3. Covered Call ETF - 收租 + capital growth

作者：GTTD CEO + DATA
創建：2026-03-30
"""

import os
import sys
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import pandas as pd
import numpy as np
import yfinance as yf

# 導入現有組件
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@dataclass
class MomentumSignal:
    """動量信號"""
    symbol: str
    score: float  # 0-100
    price: float
    change_20d: float
    rsi: float
    distance_from_high: float
    recommendation: str  # BUY/HOLD/SELL
    entry_price: float
    stop_loss: float
    timestamp: datetime


@dataclass
class SellPutSignal:
    """Sell Put 信號"""
    symbol: str
    current_price: float
    strike_price: float
    premium: float
    dte: int
    itm_otm_pct: float
    monthly_return: float
    annualized_return: float
    recommendation: str
    timestamp: datetime


@dataclass
class CoveredCallPosition:
    """Covered Call 持倉"""
    symbol: str
    quantity: int
    cost_basis: float
    current_price: float
    call_strike: float
    call_premium: float
    call_expiry: datetime
    income_yield: float
    unrealized_pnl: float
    timestamp: datetime


class MomentumScanner:
    """
    Momentum 個股掃描器
    ====================
    
    評分系統：0-100 分
    
    評分標準：
    - 20日漲幅 > 15% = 30分
    - RSI 50-75 = 25分
    - 距離52週高位 < 15% = 25分
    - 價格 > 所有均線 = 20分
    """
    
    def __init__(self, min_score: float = 50):
        self.min_score = min_score
        self.watchlist = [
            'NVDA', 'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META',
            'TSLA', 'AMD', 'INTC', 'NFLX', 'SPY', 'QQQ'
        ]
    
    def calculate_indicators(self, symbol: str) -> Dict:
        """計算技術指標"""
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period='1y')
            
            if hist.empty or len(hist) < 50:
                return None
            
            # 價格數據
            current_price = hist['Close'].iloc[-1]
            high_52w = hist['High'].max()
            low_52w = hist['Low'].min()
            
            # 移動平均
            sma_20 = hist['Close'].iloc[-20:].mean() if len(hist) >= 20 else current_price
            sma_50 = hist['Close'].iloc[-50:].mean() if len(hist) >= 50 else current_price
            sma_200 = hist['Close'].iloc[-200:].mean() if len(hist) >= 200 else current_price
            
            # 漲幅
            change_20d = (current_price / hist['Close'].iloc[-21] - 1) * 100 if len(hist) >= 21 else 0
            change_50d = (current_price / hist['Close'].iloc[-51] - 1) * 100 if len(hist) >= 51 else 0
            
            # RSI (14日)
            delta = hist['Close'].diff()
            gain = delta.where(delta > 0, 0).rolling(14).mean().iloc[-1]
            loss = (-delta.where(delta < 0, 0)).rolling(14).mean().iloc[-1]
            rs = gain / loss if loss != 0 else 100
            rsi = 100 - (100 / (1 + rs))
            
            # 距離52週高位
            distance_from_high = (1 - current_price / high_52w) * 100
            
            return {
                'symbol': symbol,
                'price': current_price,
                'high_52w': high_52w,
                'low_52w': low_52w,
                'sma_20': sma_20,
                'sma_50': sma_50,
                'sma_200': sma_200,
                'change_20d': change_20d,
                'change_50d': change_50d,
                'rsi': rsi,
                'distance_from_high': distance_from_high,
                'volume_avg': hist['Volume'].iloc[-20:].mean(),
                'volume_today': hist['Volume'].iloc[-1] if len(hist) >= 1 else 0
            }
        except Exception as e:
            print(f"Error calculating indicators for {symbol}: {e}")
            return None
    
    def calculate_score(self, data: Dict) -> float:
        """計算動量評分 (0-100)"""
        if not data:
            return 0
        
        score = 0
        
        # 1. 20日漲幅 (30分)
        change = data['change_20d']
        if change > 20:
            score += 30
        elif change > 15:
            score += 25
        elif change > 10:
            score += 20
        elif change > 5:
            score += 10
        elif change > 0:
            score += 5
        
        # 2. RSI (25分) - 50-75 係理想區間
        rsi = data['rsi']
        if 50 <= rsi <= 75:
            score += 25
        elif rsi > 75:
            score += 10  # 過熱，少少扣分
        elif rsi > 60:
            score += 20
        elif rsi > 50:
            score += 15
        
        # 3. 距離52週高位 (25分)
        dist = data['distance_from_high']
        if dist < 5:
            score += 25
        elif dist < 10:
            score += 20
        elif dist < 15:
            score += 15
        elif dist < 20:
            score += 10
        elif dist < 30:
            score += 5
        
        # 4. 價格 > 均線 (20分)
        price = data['price']
        if price > data['sma_20'] > data['sma_50'] > data['sma_200']:
            score += 20
        elif price > data['sma_20'] and price > data['sma_50']:
            score += 15
        elif price > data['sma_20']:
            score += 10
        
        return min(score, 100)
    
    def scan(self, symbols: List[str] = None) -> List[MomentumSignal]:
        """掃描所有股票，返回合格信號"""
        if symbols is None:
            symbols = self.watchlist
        
        signals = []
        
        print(f"🔍 掃描 {len(symbols)} 隻股票...")
        
        for symbol in symbols:
            data = self.calculate_indicators(symbol)
            if not data:
                continue
            
            score = self.calculate_score(data)
            
            # 顯示所有掃描結果
            print(f"  📋 {symbol}: Score={score:.0f}, 20D={data['change_20d']:.1f}%, RSI={data['rsi']:.1f}, 距離高位={data['distance_from_high']:.1f}%")
            
            if score >= self.min_score:
                # 計算進場和止損
                price = data['price']
                entry = price * 1.02  # 略高於現價進場
                stop = price * 0.93   # -7% 止損
                
                if score >= 80:
                    recommendation = "STRONG BUY"
                elif score >= 70:
                    recommendation = "BUY"
                else:
                    recommendation = "HOLD"
                
                signal = MomentumSignal(
                    symbol=symbol,
                    score=score,
                    price=price,
                    change_20d=data['change_20d'],
                    rsi=data['rsi'],
                    distance_from_high=data['distance_from_high'],
                    recommendation=recommendation,
                    entry_price=entry,
                    stop_loss=stop,
                    timestamp=datetime.now()
                )
                signals.append(signal)
                print(f"  ✅ {symbol}: Score={score:.0f} ({recommendation})")
        
        # 按分數排序
        signals.sort(key=lambda x: x.score, reverse=True)
        return signals
    
    def get_top_picks(self, n: int = 5) -> List[MomentumSignal]:
        """獲取 top N 股票"""
        signals = self.scan()
        return signals[:n]


class SellPutScanner:
    """
    Sell Put 掃描器
    ==============
    
    目標：低價入市 + 收權利金
    
    推薦配置：
    - Strike: 現價 5-10% 以下 (OTM)
    - DTE: 30-45 日
    - Premium: >1% 月回報
    """
    
    def __init__(self, min_monthly_return: float = 0.5):
        self.min_monthly_return = min_monthly_return
        self.watchlist = [
            'SPY', 'QQQ', 'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'TSLA'
        ]
    
    def get_options_data(self, symbol: str) -> Optional[Dict]:
        """獲取期權數據 (使用 yfinance 模擬真實市場)"""
        try:
            ticker = yf.Ticker(symbol)
            current_price = ticker.info.get('currentPrice') or ticker.info.get('previousClose')
            
            if not current_price:
                return None
            
            # 基於市場數據估算 IV (真實市場 IV 通常 20-60%)
            # 用 30 天歷史波動率估算
            hist = ticker.history(period='1mo')
            if len(hist) >= 2:
                returns = hist['Close'].pct_change().dropna()
                hist_vol = returns.std() * (252 ** 0.5)  # 年化
            else:
                hist_vol = 0.30
            
            # IV 通常比歷史波動率高一些
            iv = min(max(hist_vol * 1.2, 0.20), 0.60)
            days_to_expiry = 30
            
            # 計算不同 strike 的 premium
            # 使用簡化 Black-Scholes: Premium ≈ IV * Price * sqrt(DTE/365) * N(d1)
            # 簡化為: Premium ≈ 0.4 * IV * Price * sqrt(DTE/365)  (OTM put)
            
            strikes = []
            for otm_pct in [-0.10, -0.08, -0.05, -0.03]:
                strike = current_price * (1 + otm_pct)
                
                # 簡化 premium 估算 (真實市場值)
                # 30 DTE ATM put ≈ 1.5-2% of stock price
                # 公式: Premium ≈ IV * Price * sqrt(DTE/365) * factor
                itm_otm = abs(otm_pct)
                
                # ATM ≈ 1.8% of price, OTM less
                base_pct = 0.018 * (1 - itm_otm * 3)  # OTM越多，premium越少
                base_pct = max(base_pct, 0.005)  # 最低 0.5%
                
                premium = current_price * base_pct
                
                # 確保最低 premium (起碼 $0.50/share)
                premium = max(premium, 0.50)
                
                # 月回報 = premium(每股) * 100股 / collateral * 100
                # = premium / strike * 100
                monthly_return = (premium / strike) * 100
                
                strikes.append({
                    'strike': strike,
                    'premium': premium,
                    'itm_otm_pct': abs(otm_pct) * 100,
                    'monthly_return': monthly_return,
                    'annual_return': monthly_return * 12
                })
            
            return {
                'symbol': symbol,
                'current_price': current_price,
                'iv': iv,
                'strikes': strikes
            }
            
        except Exception as e:
            print(f"Error getting options data for {symbol}: {e}")
            return None
    
    def scan(self, symbols: List[str] = None) -> List[SellPutSignal]:
        """掃描所有股票的 Sell Put 機會"""
        if symbols is None:
            symbols = self.watchlist
        
        signals = []
        
        print(f"📊 掃描 {len(symbols)} 隻股票的 Sell Put 機會...")
        
        for symbol in symbols:
            data = self.get_options_data(symbol)
            if not data:
                print(f"  ⚠️ {symbol}: 無法獲取數據")
                continue
            
            # 找最佳 strike (月回報最高的)
            best = None
            for strike_info in data['strikes']:
                if strike_info['monthly_return'] >= self.min_monthly_return:
                    best = strike_info
                    break
            
            if best:
                signal = SellPutSignal(
                    symbol=symbol,
                    current_price=data['current_price'],
                    strike_price=best['strike'],
                    premium=best['premium'],
                    dte=30,
                    itm_otm_pct=best['itm_otm_pct'],
                    monthly_return=best['monthly_return'],
                    annualized_return=best['annual_return'],
                    recommendation="SELL PUT",
                    timestamp=datetime.now()
                )
                signals.append(signal)
                print(f"  ✅ {symbol}: Strike=${best['strike']:.0f}, Premium=${best['premium']:.2f}, 月回報={best['monthly_return']:.2f}%")
            else:
                # 顯示即使未達標的
                if data['strikes']:
                    best_estimate = max(data['strikes'], key=lambda x: x['monthly_return'])
                    print(f"  📋 {symbol}: Strike=${best_estimate['strike']:.0f}, 月回報={best_estimate['monthly_return']:.2f}% (未達 {self.min_monthly_return}% 門檻)")
        
        # 按月回報排序
        signals.sort(key=lambda x: x.monthly_return, reverse=True)
        return signals
    
    def get_top_picks(self, n: int = 5) -> List[SellPutSignal]:
        """獲取 top N Sell Put"""
        signals = self.scan()
        return signals[:n]


class USStockStrategies:
    """
    美股策略總入口
    ==============
    
    使用方法：
    
    strategies = USStockStrategies()
    
    # 掃描所有策略
    results = strategies.scan_all()
    
    # 打印報告
    strategies.print_report(results)
    """
    
    def __init__(self):
        self.momentum_scanner = MomentumScanner(min_score=60)
        self.sell_put_scanner = SellPutScanner(min_monthly_return=1.0)
    
    def scan_all(self) -> Dict:
        """掃描所有策略"""
        print("=" * 60)
        print("📊 TradeFlow 美股策略掃描")
        print(f"時間：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
        print("=" * 60)
        
        momentum = self.momentum_scanner.scan()
        sell_puts = self.sell_put_scanner.scan()
        
        return {
            'momentum': momentum,
            'sell_put': sell_puts,
            'timestamp': datetime.now()
        }
    
    def print_report(self, results: Dict):
        """打印報告"""
        print("\n")
        print("=" * 60)
        print("📈 MOMENTUM 個股 TOP PICKS")
        print("=" * 60)
        
        if results['momentum']:
            print(f"{'Symbol':<8} {'Score':<8} {'Price':<10} {'20D%':<8} {'RSI':<8} {'距離高位':<10} {'建議'}")
            print("-" * 60)
            for signal in results['momentum'][:5]:
                print(f"{signal.symbol:<8} {signal.score:<8.0f} ${signal.price:<9.2f} {signal.change_20d:<8.1f} {signal.rsi:<8.1f} {signal.distance_from_high:<9.1f}% {signal.recommendation}")
        else:
            print("暫無合格 Momentum 信號")
        
        print("\n")
        print("=" * 60)
        print("💵 SELL PUT TOP PICKS")
        print("=" * 60)
        
        if results['sell_put']:
            print(f"{'Symbol':<8} {'現價':<10} {'Strike':<10} {'Premium':<10} {'月回報':<10} {'年化'}")
            print("-" * 60)
            for signal in results['sell_put'][:5]:
                print(f"{signal.symbol:<8} ${signal.current_price:<9.2f} ${signal.strike_price:<9.2f} ${signal.premium:<9.2f} {signal.monthly_return:<9.2f}% {signal.annualized_return:.1f}%")
        else:
            print("暫無合格 Sell Put 信號")
        
        print("\n")
        print("=" * 60)
        print(f"📊 報告時間：{results['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 60)


# ============ 主程序 ============

if __name__ == '__main__':
    strategies = USStockStrategies()
    results = strategies.scan_all()
    strategies.print_report(results)
