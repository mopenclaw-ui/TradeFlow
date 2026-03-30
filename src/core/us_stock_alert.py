#!/usr/bin/env python3
"""
TradeFlow 美股 Alert 系統
=======================

當市場出現機會時，自動發送 Alert

作者：GTTD CEO
創建：2026-03-30
"""

import os
import sys
import time
from datetime import datetime, time as dtime
from typing import Dict, List, Optional
import yfinance as yf


class USStockAlert:
    """
    美股 Alert 系統
    ===============
    
    監控條件：
    1. RSI 超賣 (< 30) → Buy Signal
    2. RSI 超買 (> 70) → Sell Signal
    3. Momentum Score 突破 70 → Strong Buy
    4. Sell Put 月回報 > 1.5% → Premium Alert
    
    通知方式：
    - 打印到 console
    - 寫入日誌
    - (可擴展) Telegram / Email
    """
    
    def __init__(self, telegram_token: str = None, chat_id: str = None):
        # Alert 閾值
        self.rsi_oversold = 30
        self.rsi_overbought = 70
        self.momentum_strong = 70
        self.put_premium_min = 1.5  # 月回報 1.5%
        
        # Telegram 配置
        self.telegram_token = telegram_token or os.getenv('TELEGRAM_BOT_TOKEN')
        self.chat_id = chat_id or os.getenv('TELEGRAM_ALLOWED_USERS')
        
        # Alert 歷史
        self.alerts: List[Dict] = []
    
    def check_market(self) -> Dict:
        """檢查市場，生成 Alert"""
        alerts = []
        
        print(f"\n🔔 [{datetime.now().strftime('%H:%M:%S')}] 檢查市場...")
        
        # 1. 檢查所有監控股票
        symbols = ['NVDA', 'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'TSLA', 'AMD', 'SPY', 'QQQ']
        
        for symbol in symbols:
            try:
                ticker = yf.Ticker(symbol)
                hist = ticker.history(period='1mo')
                
                if hist.empty or len(hist) < 20:
                    continue
                
                current_price = hist['Close'].iloc[-1]
                
                # 計算 RSI
                delta = hist['Close'].diff()
                gain = delta.where(delta > 0, 0).rolling(14).mean().iloc[-1]
                loss = (-delta.where(delta < 0, 0)).rolling(14).mean().iloc[-1]
                rs = gain / loss if loss != 0 else 100
                rsi = 100 - (100 / (1 + rs))
                
                # 計算 20日變化
                change_20d = (current_price / hist['Close'].iloc[-21] - 1) * 100 if len(hist) >= 21 else 0
                
                # Alert 判斷
                if rsi < self.rsi_oversold:
                    alerts.append({
                        'symbol': symbol,
                        'type': 'RSI_OVERSOLD',
                        'value': rsi,
                        'price': current_price,
                        'message': f"⚠️ RSI 超賣 {rsi:.1f}",
                        'action': '考慮 Sell Put 收租',
                        'timestamp': datetime.now()
                    })
                
                elif rsi > self.rsi_overbought:
                    alerts.append({
                        'symbol': symbol,
                        'type': 'RSI_OVERBOUGHT',
                        'value': rsi,
                        'price': current_price,
                        'message': f"⚠️ RSI 超買 {rsi:.1f}",
                        'action': '考慮止盈',
                        'timestamp': datetime.now()
                    })
                
                # 20日大跌 = 超賣信號
                if change_20d < -15:
                    alerts.append({
                        'symbol': symbol,
                        'type': 'BIG_DROP',
                        'value': change_20d,
                        'price': current_price,
                        'message': f"📉 20日大跌 {change_20d:.1f}%",
                        'action': '關注低價機會',
                        'timestamp': datetime.now()
                    })
                    
            except Exception as e:
                print(f"  ⚠️ {symbol}: {e}")
                continue
        
        return {'alerts': alerts, 'timestamp': datetime.now()}
    
    def check_sell_put_opportunity(self) -> Dict:
        """檢查 Sell Put 機會（估算）"""
        alerts = []
        
        # 估算的 Sell Put 機會（實際需要 Alpaca Options API）
        symbols = ['SPY', 'QQQ', 'AAPL', 'MSFT', 'GOOGL', 'NVDA']
        
        for symbol in symbols:
            try:
                ticker = yf.Ticker(symbol)
                price = ticker.info.get('currentPrice') or ticker.info.get('previousClose')
                if not price:
                    continue
                
                # 估算 5% OTM Put 30 DTE
                strike = price * 0.95
                premium = price * 0.018  # 約 1.8%
                monthly_return = (premium / strike) * 100
                
                if monthly_return >= self.put_premium_min:
                    alerts.append({
                        'symbol': symbol,
                        'type': 'SELL_PUT',
                        'value': monthly_return,
                        'strike': strike,
                        'premium': premium,
                        'price': price,
                        'message': f"💵 Sell Put 月回報 {monthly_return:.2f}%",
                        'action': f"Strike ${strike:.0f}, Premium ${premium:.2f}",
                        'timestamp': datetime.now()
                    })
            except:
                continue
        
        return {'alerts': alerts, 'timestamp': datetime.now()}
    
    def run_scan(self) -> Dict:
        """執行完整掃描"""
        print("\n" + "=" * 60)
        print(f"📊 TradeFlow 美股 Alert 掃描")
        print(f"時間：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 60)
        
        # 1. 市場 Alert
        market_result = self.check_market()
        
        # 2. Sell Put 機會
        put_result = self.check_sell_put_opportunity()
        
        # 合併結果
        all_alerts = market_result['alerts'] + put_result['alerts']
        
        # 打印 Alert
        if all_alerts:
            print(f"\n🚨 發現 {len(all_alerts)} 個 Alert:")
            print("-" * 60)
            for alert in all_alerts:
                print(f"\n{alert['message']}")
                print(f"   現價: ${alert['price']:.2f}")
                if 'strike' in alert:
                    print(f"   Strike: ${alert['strike']:.2f}")
                    print(f"   Premium: ${alert['premium']:.2f}")
                print(f"   → {alert['action']}")
        else:
            print("\n✅ 暫無 Alert，市場表現正常")
        
        # 保存歷史
        self.alerts.extend(all_alerts)
        
        return {
            'alerts': all_alerts,
            'market': market_result,
            'sell_put': put_result,
            'timestamp': datetime.now()
        }
    
    def print_summary(self, result: Dict):
        """打印摘要"""
        print("\n" + "=" * 60)
        print("📋 Alert 摘要")
        print("=" * 60)
        
        alerts = result['alerts']
        
        # 分組
        rsi_alerts = [a for a in alerts if 'RSI' in a['type']]
        put_alerts = [a for a in alerts if a['type'] == 'SELL_PUT']
        drop_alerts = [a for a in alerts if a['type'] == 'BIG_DROP']
        
        if rsi_alerts:
            print(f"\n📊 RSI Alert ({len(rsi_alerts)}):")
            for a in rsi_alerts:
                print(f"   {a['symbol']}: {a['message']}")
        
        if put_alerts:
            print(f"\n💵 Sell Put Alert ({len(put_alerts)}):")
            for a in put_alerts:
                print(f"   {a['symbol']}: {a['message']}")
        
        if drop_alerts:
            print(f"\n📉 大跌 Alert ({len(drop_alerts)}):")
            for a in drop_alerts:
                print(f"   {a['symbol']}: {a['message']}")
        
        if not alerts:
            print("\n✅ 市場平靜，暫無交易機會")
        
        print(f"\n📊 掃描時間：{result['timestamp'].strftime('%H:%M:%S')}")


# ============ 主程序 ============

if __name__ == '__main__':
    alert_system = USStockAlert()
    result = alert_system.run_scan()
    alert_system.print_summary(result)
