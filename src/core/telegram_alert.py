#!/usr/bin/env python3
"""
TradeFlow Telegram Alert
=======================

發送 Alert 到 Telegram

作者：GTTD CEO
創建：2026-03-31
"""

import os
import sys
import requests
from datetime import datetime
from typing import List, Dict, Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TelegramAlert:
    """
    Telegram Alert 發送器
    ====================
    
    使用方式：
    
    alert = TelegramAlert()
    alert.send("Hello!")
    alert.send_signal("NVDA", "BUY", 0.85)
    alert.send_daily_summary(signals)
    """
    
    def __init__(self, token: str = None, chat_id: str = None):
        self.token = token or os.getenv('TELEGRAM_BOT_TOKEN')
        self.chat_id = chat_id or os.getenv('TELEGRAM_ALLOWED_USERS')
        self.api_url = f"https://api.telegram.org/bot{self.token}"
    
    def send(self, message: str, parse_mode: str = "Markdown") -> bool:
        """
        發送訊息
        
        Args:
            message: 訊息內容
            parse_mode: Markdown 或 HTML
        
        Returns:
            True 如果成功
        """
        if not self.token or not self.chat_id:
            print("⚠️ 沒有配置 Telegram Token")
            return False
        
        try:
            url = f"{self.api_url}/sendMessage"
            data = {
                'chat_id': self.chat_id,
                'text': message,
                'parse_mode': parse_mode
            }
            
            r = requests.post(url, data=data, timeout=10)
            return r.status_code == 200
            
        except Exception as e:
            print(f"❌ Telegram 發送失敗: {e}")
            return False
    
    def send_signal(self, symbol: str, action: str, confidence: float, 
                   price: float = None, reason: str = None) -> bool:
        """發送交易信號"""
        
        emoji = "🟢" if action == "BUY" else "🔴" if action == "SELL" else "⚪"
        
        msg = f"""
{emoji} *TradeFlow 信號*

📌 *{symbol}*
📊 動作: {action}
🎯 信心: {confidence:.0%}
"""
        if price:
            msg += f"💰 現價: ${price:.2f}"
        if reason:
            msg += f"\n📝 原因: {reason}"
        
        return self.send(msg)
    
    def send_alert(self, title: str, message: str, level: str = "INFO") -> bool:
        """
        發送 Alert
        
        Args:
            title: Alert 標題
            message: Alert 內容
            level: INFO / WARNING / CRITICAL
        """
        emoji = {
            "INFO": "ℹ️",
            "WARNING": "⚠️",
            "CRITICAL": "🚨"
        }.get(level, "ℹ️")
        
        msg = f"""
{emoji} *TradeFlow Alert*

📌 *{title}*

{message}

⏰ {datetime.now().strftime('%H:%M')}
"""
        return self.send(msg)
    
    def send_daily_summary(self, signals: List[Dict]) -> bool:
        """發送每日摘要"""
        
        if not signals:
            msg = f"""
📊 *TradeFlow 每日摘要*

✅ 今日暫無新信號

⏰ {datetime.now().strftime('%Y-%m-%d %H:%M')}
"""
        else:
            # 統計
            buy_signals = [s for s in signals if s.get('action') == 'BUY']
            sell_signals = [s for s in signals if s.get('action') == 'SELL']
            
            msg = f"""
📊 *TradeFlow 每日摘要*

📈 信號統計:
• 買入: {len(buy_signals)} 個
• 賣出: {len(sell_signals)} 個

"""
            
            if buy_signals:
                msg += "🟢 *買入信號:*\n"
                for s in buy_signals[:5]:
                    msg += f"• {s.get('symbol')}: {s.get('confidence', 0):.0%}\n"
                msg += "\n"
            
            if sell_signals:
                msg += "🔴 *賣出信號:*\n"
                for s in sell_signals[:5]:
                    msg += f"• {s.get('symbol')}: {s.get('confidence', 0):.0%}\n"
            
            msg += f"""
⏰ {datetime.now().strftime('%Y-%m-%d %H:%M')}
"""
        
        return self.send(msg)
    
    def send_sell_put_opportunity(self, symbol: str, strike: float, 
                                 premium: float, monthly_return: float) -> bool:
        """發送 Sell Put 機會"""
        
        msg = f"""
💵 *Sell Put 機會*

📌 *{symbol}*
🎯 Strike: ${strike:.2f}
💰 Premium: ${premium:.2f}
📈 月回報: {monthly_return:.2f}%

⏰ {datetime.now().strftime('%H:%M')}
"""
        return self.send(msg)
    
    def test(self) -> bool:
        """測試連接"""
        return self.send("✅ *TradeFlow Alert 測試成功！*\n\nBot 正常運作中。")


def main():
    """主程序 - 測試"""
    alert = TelegramAlert()
    
    print("🧪 測試 Telegram Alert...")
    
    if alert.test():
        print("✅ 測試成功！")
    else:
        print("❌ 測試失敗")


if __name__ == '__main__':
    main()
