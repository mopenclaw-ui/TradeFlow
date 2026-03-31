#!/usr/bin/env python3
"""
TradeFlow 自動化每日報告
========================

自動生成並發送每日投資報告

作者：GTTD CEO
創建：2026-03-31
"""

import os
import sys
from datetime import datetime
from typing import Dict, List

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv('/home/pveadmin/.openclaw/workspace/projects/TradeFlow/.env')

from core.rsi_scanner import RSIScanner
from core.iv_rank_scanner import IVRankCalculator
from core.option_chain_scanner import OptionChainScanner
from core.telegram_alert import TelegramAlert
from core.stock_watchlist import CORE_WATCHLIST


class DailyReportGenerator:
    """
    每日報告生成器
    ==============
    
    自動生成：
    - RSI 掃描摘要
    - Sell Put 機會
    - Covered Call ETF 建議
    - 風險提示
    """
    
    def __init__(self):
        self.rsi_scanner = RSIScanner()
        self.iv_calc = IVRankCalculator()
        self.option_scanner = OptionChainScanner()
        self.alert = TelegramAlert()
        
        # 核心股票池
        self.stocks = CORE_WATCHLIST[:20]  # 只掃前20隻
    
    def generate(self) -> str:
        """生成完整報告"""
        
        print("\n" + "=" * 70)
        print("📊 TradeFlow 自動化每日報告")
        print(f"時間：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
        print("=" * 70)
        
        # 1. RSI 掃描
        print("\n📈 掃描 RSI...")
        rsi_results = self.rsi_scanner.scan_us()
        
        oversold = [r for r in rsi_results if r['rsi'] < 30]
        overbought = [r for r in rsi_results if r['rsi'] > 70]
        
        print(f"   超賣: {len(oversold)} 隻")
        print(f"   超買: {len(overbought)} 隻")
        
        # 2. IV Rank 掃描
        print("\n📊 掃描 IV Rank...")
        iv_results = self.iv_calc.scan_iv_rank(self.stocks)
        
        high_iv = [r for r in iv_results if r['iv_rank'] >= 50]
        print(f"   高 IV (>50%): {len(high_iv)} 隻")
        
        # 3. Sell Put 機會
        print("\n💵 尋找 Sell Put 機會...")
        opportunities = self.rsi_scanner.get_sell_put_opportunities(rsi_results)
        print(f"   找到 {len(opportunities)} 個機會")
        
        # 生成消息
        msg = self._format_telegram_message(rsi_results, oversold, overbought, opportunities, high_iv)
        
        return msg
    
    def _format_telegram_message(self, rsi_results: List, oversold: List, 
                                overbought: List, opportunities: List,
                                high_iv: List) -> str:
        """格式化為 Telegram 消息"""
        
        now = datetime.now().strftime('%Y-%m-%d %H:%M')
        
        msg = f"""
📊 *TradeFlow 每日報告*

⏰ {now}

━━━━━━━━━━━━━━━━━━━━━━

🔴 *RSI 超賣 (< 30):* {len(oversold)} 隻
"""
        
        if oversold:
            for r in oversold[:5]:
                msg += f"• {r['symbol']}: RSI {r['rsi']:.1f}\n"
        else:
            msg += "• 無\n"
        
        msg += f"""
🟢 *市場狀態:*
• 中性股票: {len([r for r in rsi_results if 30 <= r['rsi'] <= 70])}
• 超買: {len(overbought)}

━━━━━━━━━━━━━━━━━━━━━━

💵 *Sell Put 機會 (RSI < 35):*
"""
        
        if opportunities:
            for opp in opportunities[:5]:
                msg += f"• {opp['symbol']}: 月回報 {opp['monthly_return']:.2f}%\n"
        else:
            msg += "• 暫無高信心機會\n"
        
        msg += f"""
━━━━━━━━━━━━━━━━━━━━━━

📈 *高 IV 股票 (>50%):* {len(high_iv)}
"""
        
        if high_iv:
            for r in high_iv[:3]:
                msg += f"• {r['symbol']}: IV {r['iv']:.0f}%\n"
        
        msg += f"""
━━━━━━━━━━━━━━━━━━━━━━

💡 *建議:*
"""
        
        if len(oversold) >= 3:
            msg += "• 市場調整中，關注超賣股票\n"
        
        if opportunities:
            msg += f"• 關注 {opportunities[0]['symbol']} Sell Put 機會\n"
        
        if high_iv:
            msg += "• IV 偏高，Sell Put 收益可觀\n"
        
        msg += f"""
━━━━━━━━━━━━━━━━━━━━━━

📌 *報告由 TradeFlow 自動生成*
"""
        
        return msg
    
    def send(self) -> bool:
        """生成並發送報告"""
        try:
            # 生成報告
            msg = self.generate()
            
            # 打印報告
            print("\n" + "=" * 70)
            print("📱 發送到 Telegram...")
            
            # 發送
            success = self.alert.send(msg)
            
            if success:
                print("✅ 報告已發送！")
            else:
                print("❌ 發送失敗")
            
            return success
            
        except Exception as e:
            print(f"❌ 錯誤: {e}")
            return False
    
    def save(self, filename: str = None) -> str:
        """保存報告"""
        if filename is None:
            filename = f"logs/daily_report_{datetime.now().strftime('%Y-%m-%d')}.txt"
        
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        
        msg = self.generate()
        
        with open(filename, 'w') as f:
            f.write(msg)
        
        print(f"\n📄 報告已保存: {filename}")
        return filename


def main():
    """主程序"""
    generator = DailyReportGenerator()
    
    # 生成並發送
    generator.send()
    
    # 保存
    generator.save()


if __name__ == '__main__':
    main()
