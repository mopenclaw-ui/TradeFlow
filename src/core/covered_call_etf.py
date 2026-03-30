#!/usr/bin/env python3
"""
TradeFlow Covered Call ETF 系統
===========================

Covered Call ETF 自動追蹤 + 分析

目標：JEPI / JEPQ / QYLD 等Covered Call ETF
- 月派息
- 專業管理
- 穩定收入

作者：GTTD CEO
創建：2026-03-30
"""

import os
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass
import yfinance as yf


@dataclass
class ETFPosition:
    """ETF 持倉"""
    symbol: str
    name: str
    price: float
    change_1d: float
    change_1m: float
    dividend_yield: float  # 年化
    monthly_income: float   # 估算月收入
    recommendation: str   # BUY/HOLD/SELL


class CoveredCallETFTracker:
    """
    Covered Call ETF 追蹤器
    =====================
    
    監控的 ETF：
    - JEPI: JPMorgan Nasdaq Equity Premium Income ETF
    - JEPQ: JPMorgan Equity Premium Income ETF  
    - QYLD: Global X Nasdaq 100 Covered Call ETF
    - XYLD: S&P 500 Covered Call ETF
    - SPY: S&P 500 ETF ( Buy & Write)
    """
    
    def __init__(self):
        self.etfs = {
            'JEPI': {
                'name': 'JPMorgan Nasdaq Equity Premium Income',
                'target_monthly': 0.007,  # 目標月派息 0.7%
            },
            'JEPQ': {
                'name': 'JPMorgan Equity Premium Income',
                'target_monthly': 0.008,  # 目標月派息 0.8%
            },
            'QYLD': {
                'name': 'Global X Nasdaq 100 Covered Call',
                'target_monthly': 0.02,   # 目標月派息 2%
            },
            'XYLD': {
                'name': 'S&P 500 Covered Call',
                'target_monthly': 0.005,  # 目標月派息 0.5%
            },
            'SPY': {
                'name': 'S&P 500 ETF',
                'target_monthly': 0.004,   # 目標月派息 0.4%
            },
        }
    
    def get_etf_data(self, symbol: str) -> Optional[Dict]:
        """獲取 ETF 數據"""
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            
            price = info.get('currentPrice') or info.get('previousClose')
            if not price:
                return None
            
            # 計算變化
            hist = ticker.history(period='1mo')
            if len(hist) >= 2:
                change_1d = ((price / hist['Close'].iloc[-2]) - 1) * 100
            else:
                change_1d = 0
            
            if len(hist) >= 22:
                change_1m = ((price / hist['Close'].iloc[-22]) - 1) * 100
            else:
                change_1m = ((price / hist['Close'].iloc[0]) - 1) * 100 if len(hist) > 0 else 0
            
            # 股息率
            dividend_yield = info.get('dividendYield', 0) or 0
            if dividend_yield == 0:
                # 估算
                dividend_yield = self.etfs.get(symbol, {}).get('target_monthly', 0.005) * 12
            
            # 估算月收入 = 投資額 * (年化股息率 / 12)
            investment = 10000
            annual_income = investment * (dividend_yield / 100)
            monthly_income = annual_income / 12
            
            return {
                'price': price,
                'change_1d': change_1d,
                'change_1m': change_1m,
                'dividend_yield': dividend_yield * 100 if dividend_yield < 1 else dividend_yield,
                'monthly_income': monthly_income,
            }
        except Exception as e:
            print(f"Error getting {symbol}: {e}")
            return None
    
    def analyze(self) -> List[ETFPosition]:
        """分析所有 ETF"""
        positions = []
        
        print("\n" + "=" * 60)
        print("📊 Covered Call ETF 分析")
        print(f"時間：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
        print("=" * 60)
        
        for symbol, info in self.etfs.items():
            data = self.get_etf_data(symbol)
            if not data:
                continue
            
            # 判斷建議
            recommendation = "HOLD"
            if data['change_1m'] < -5:
                recommendation = "BUY"  # 調整過後，估值吸引
            elif data['change_1m'] > 5:
                recommendation = "SELL"  # 升太多，分批食糊
            
            pos = ETFPosition(
                symbol=symbol,
                name=info['name'],
                price=data['price'],
                change_1d=data['change_1d'],
                change_1m=data['change_1m'],
                dividend_yield=data['dividend_yield'],
                monthly_income=data['monthly_income'],
                recommendation=recommendation
            )
            positions.append(pos)
            
            # 打印
            emoji = "🟢" if data['change_1d'] > 0 else "🔴"
            print(f"\n{emoji} {symbol} - {info['name']}")
            print(f"   現價: ${data['price']:.2f}")
            print(f"   今日: {data['change_1d']:+.2f}%")
            print(f"   本月: {data['change_1m']:+.2f}%")
            print(f"   股息率: {data['dividend_yield']:.2f}% 年化")
            print(f"   估算月收入: ${data['monthly_income']:.2f} / $10,000")
            print(f"   建議: {recommendation}")
        
        return positions
    
    def print_summary(self, positions: List[ETFPosition]):
        """打印摘要"""
        print("\n" + "=" * 60)
        print("📋 ETF 摘要")
        print("=" * 60)
        
        # 按股息率排序
        sorted_by_yield = sorted(positions, key=lambda x: x.dividend_yield, reverse=True)
        
        print(f"\n{'Symbol':<8} {'現價':<10} {'本月':<10} {'股息率':<10} {'月收入':<10} {'建議'}")
        print("-" * 60)
        
        for pos in sorted_by_yield:
            print(f"{pos.symbol:<8} ${pos.price:<9.2f} {pos.change_1m:>+8.2f}% {pos.dividend_yield:>8.2f}% ${pos.monthly_income:<9.2f} {pos.recommendation}")
        
        # 計算組合收入
        total_income = sum(p.monthly_income for p in sorted_by_yield)
        print(f"\n💰 組合月收入: ${total_income:.2f} / $50,000 (5個ETF各$10,000)")
        print(f"📈 年化收入: ${total_income * 12:.2f} / $600,000")
        
        # Buy 建議
        buy_etfs = [p.symbol for p in sorted_by_yield if p.recommendation == 'BUY']
        if buy_etfs:
            print(f"\n✅ 買入建議: {', '.join(buy_etfs)}")


# ============ 主程序 ============

if __name__ == '__main__':
    tracker = CoveredCallETFTracker()
    positions = tracker.analyze()
    tracker.print_summary(positions)
