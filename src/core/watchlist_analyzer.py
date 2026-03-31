#!/usr/bin/env python3
"""
TradeFlow 觀察列表分析系統
=========================

功能：
- 用戶添加心水股票
- 技術分析（趨勢、RSI、MACD）
- 止賺止蝕價計算
- Covered Call / Sell Put 建議

作者：GTTD CEO
創建：2026-03-31
"""

import os
import sys
import json
import streamlit as st
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from dataclasses import dataclass

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import yfinance as yf
import numpy as np


@dataclass
class StockAnalysis:
    """股票分析結果"""
    symbol: str
    current_price: float
    change_pct: float
    
    # 趨勢分析
    trend: str  # 'UP', 'DOWN', 'SIDEWAYS'
    trend_strength: float  # 0-100%
    
    # 技術指標
    rsi: float
    macd: float
    macd_signal: float
    support: float
    resistance: float
    
    # 止賺止蝕
    target_price: float
    stop_loss: float
    risk_ratio: float  # R:R ratio
    
    # 期權建議
    covered_call_strike: float
    covered_call_premium: float
    sell_put_strike: float
    sell_put_premium: float
    
    # 進場建議
    recommendation: str
    confidence: float  # 0-100%


class WatchListAnalyzer:
    """
    觀察列表分析器
    =============
    """
    
    def __init__(self, watchlist_file: str = None):
        self.watchlist_file = watchlist_file or '/home/pveadmin/.openclaw/workspace/projects/TradeFlow/config/watchlist.json'
        self.watchlist = self.load_watchlist()
    
    def load_watchlist(self) -> List[str]:
        """載入觀察列表"""
        if os.path.exists(self.watchlist_file):
            with open(self.watchlist_file) as f:
                data = json.load(f)
                return data.get('symbols', [])
        return []
    
    def save_watchlist(self):
        """保存觀察列表"""
        os.makedirs(os.path.dirname(self.watchlist_file), exist_ok=True)
        with open(self.watchlist_file, 'w') as f:
            json.dump({'symbols': self.watchlist}, f)
    
    def add_stock(self, symbol: str):
        """添加股票"""
        symbol = symbol.upper().strip()
        if symbol not in self.watchlist:
            self.watchlist.append(symbol)
            self.save_watchlist()
            return True
        return False
    
    def remove_stock(self, symbol: str):
        """移除股票"""
        if symbol in self.watchlist:
            self.watchlist.remove(symbol)
            self.save_watchlist()
            return True
        return False
    
    def calculate_rsi(self, prices: list, period: int = 14) -> float:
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
    
    def calculate_macd(self, prices: list) -> tuple:
        """計算 MACD"""
        if len(prices) < 26:
            return 0, 0
        
        ema12 = self.ema(prices, 12)
        ema26 = self.ema(prices, 26)
        macd = ema12 - ema26
        
        # Signal line = 9-day EMA of MACD
        macd_values = [macd]  # 簡化
        signal = self.ema(macd_values, 9) if len(macd_values) >= 9 else macd
        
        return macd, signal
    
    def ema(self, prices: list, period: int) -> float:
        """計算 EMA"""
        if len(prices) < period:
            return prices[-1] if prices else 0
        
        multiplier = 2 / (period + 1)
        ema = sum(prices[:period]) / period
        
        for price in prices[period:]:
            ema = (price - ema) * multiplier + ema
        
        return ema
    
    def calculate_support_resistance(self, prices: list) -> tuple:
        """計算支撐和阻力"""
        if len(prices) < 20:
            return prices[-1] * 0.95, prices[-1] * 1.05
        
        # 最近20天的高低點
        recent = prices[-20:]
        high = max(recent)
        low = min(recent)
        
        # 支撐 = 低點 + (高-低) * 0.236
        # 阻力 = 高點 - (高-低) * 0.236
        pivot = (high + low + prices[-1]) / 3
        support = low + (high - low) * 0.236
        resistance = high - (high - low) * 0.236
        
        return support, resistance
    
    def calculate_trend(self, prices: list) -> tuple:
        """計算趨勢"""
        if len(prices) < 50:
            return 'SIDEWAYS', 50
        
        # 比較50天均線和200天均線
        ma50 = sum(prices[-50:]) / 50
        ma200 = sum(prices[-200:]) / 200 if len(prices) >= 200 else sum(prices) / len(prices)
        
        current = prices[-1]
        
        if ma50 > ma200 * 1.05:
            trend = 'UP'
            strength = min(100, (ma50 / ma200 - 1) * 100 + 50)
        elif ma50 < ma200 * 0.95:
            trend = 'DOWN'
            strength = min(100, (1 - ma50 / ma200) * 100 + 50)
        else:
            trend = 'SIDEWAYS'
            strength = 50
        
        return trend, strength
    
    def get_option_premium(self, symbol: str, strike: float, is_put: bool = True) -> float:
        """獲取期權 Premium"""
        try:
            ticker = yf.Ticker(symbol)
            opt = ticker.option_chain()
            options = opt.puts if is_put else opt.calls
            
            target = options[abs(options['strike'] - strike) == 
                           options['strike'].apply(lambda x: abs(x - strike)).min()]
            
            if target.empty:
                return 0
            
            row = target.iloc[0]
            last = row.get('lastPrice', 0)
            bid, ask = row.get('bid', 0), row.get('ask', 0)
            
            if last > 0:
                return last
            elif bid > 0 and ask > 0:
                return (bid + ask) / 2
            
            return 0
        except:
            return 0
    
    def get_current_price(self, symbol: str) -> Optional[float]:
        """獲取當前價格"""
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period='1d')
            return hist['Close'].iloc[-1]
        except:
            return None
    
    def analyze_stock(self, symbol: str) -> Optional[StockAnalysis]:
        """分析單一股票"""
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period='1y')
            
            if hist.empty:
                return None
            
            closes = hist['Close'].tolist()
            current_price = closes[-1]
            
            # 價格變化
            if len(closes) >= 252:
                year_change = (closes[-1] / closes[-252] - 1) * 100
            else:
                year_change = (closes[-1] / closes[0] - 1) * 100 if len(closes) > 30 else 0
            
            # 技術指標
            rsi = self.calculate_rsi(closes)
            macd, macd_signal = self.calculate_macd(closes)
            support, resistance = self.calculate_support_resistance(closes)
            trend, trend_strength = self.calculate_trend(closes)
            
            # 止賺止蝕（根據趨勢和 RSI）
            if trend == 'UP':
                # 上升趨勢：目標阻力，止蝕支撐
                target_price = resistance
                stop_loss = support
            elif trend == 'DOWN':
                # 下降趨勢：目標反彈，止蝕更低
                target_price = resistance * 0.95
                stop_loss = support * 0.95
            else:
                # 橫行：目標區間頂/底
                target_price = resistance
                stop_loss = support * 0.98
            
            # RSI 調整
            if rsi > 70:
                # 超買，降低目標
                target_price *= 0.95
            elif rsi < 30:
                # 超賣，提高目標
                target_price *= 1.05
                stop_loss *= 0.98
            
            # 風險回報比
            risk = abs(target_price - stop_loss)
            reward = abs(target_price - current_price)
            risk_ratio = reward / risk if risk > 0 else 1
            
            # 期權建議
            # Covered Call：目標阻力位或稍高
            cc_strike = round(resistance / 5) * 5  # 阻力位附近的整數
            cc_premium = self.get_option_premium(symbol, cc_strike, is_put=False)
            
            # Sell Put：在支撐位或稍低
            sp_strike = round(support / 5) * 5  # 支撐位
            sp_premium = self.get_option_premium(symbol, sp_strike, is_put=True)
            
            # 進場建議
            if rsi < 35 and trend == 'UP':
                recommendation = "✅ 考慮 Sell Put（超賣回升）"
                confidence = 80
            elif rsi < 30:
                recommendation = "✅ Sell Put 機會（超賣）"
                confidence = 85
            elif rsi > 70:
                recommendation = "⚠️ 考慮 Covered Call（超買）"
                confidence = 70
            elif trend == 'UP':
                recommendation = "📈 上升趨勢，等待回調"
                confidence = 60
            else:
                recommendation = "⏸️ 觀望"
                confidence = 50
            
            return StockAnalysis(
                symbol=symbol,
                current_price=current_price,
                change_pct=year_change,
                trend=trend,
                trend_strength=trend_strength,
                rsi=rsi,
                macd=macd,
                macd_signal=macd_signal,
                support=support,
                resistance=resistance,
                target_price=target_price,
                stop_loss=stop_loss,
                risk_ratio=risk_ratio,
                covered_call_strike=cc_strike,
                covered_call_premium=cc_premium,
                sell_put_strike=sp_strike,
                sell_put_premium=sp_premium,
                recommendation=recommendation,
                confidence=confidence
            )
        
        except Exception as e:
            return None
    
    def analyze_all(self) -> List[StockAnalysis]:
        """分析所有觀察列表股票"""
        results = []
        
        for symbol in self.watchlist:
            analysis = self.analyze_stock(symbol)
            if analysis:
                results.append(analysis)
        
        return results


def render_watchlist_page():
    """渲染觀察列表頁面"""
    st.set_page_config(
        page_title="TradeFlow 觀察列表",
        page_icon="👁️",
        layout="wide"
    )
    
    st.title("👁️ TradeFlow 觀察列表")
    st.markdown("---")
    
    analyzer = WatchListAnalyzer()
    
    # 添加股票
    st.subheader("➕ 添加股票")
    col1, col2 = st.columns([3, 1])
    
    with col1:
        new_stock = st.text_input("股票代碼", placeholder="例如：AAPL, MSFT, NVDA").upper()
    
    with col2:
        if st.button("添加") and new_stock:
            if analyzer.add_stock(new_stock):
                st.success(f"✅ 已添加 {new_stock}")
                st.rerun()
            else:
                st.info(f"ℹ️ {new_stock} 已在列表中")
    
    # 顯示觀察列表
    st.subheader(f"📋 觀察列表 ({len(analyzer.watchlist)} 隻股票)")
    
    if analyzer.watchlist:
        # 分析按鈕
        if st.button("🔄 更新分析"):
            st.rerun()
        
        # 分析結果
        results = analyzer.analyze_all()
        
        for analysis in results:
            with st.container():
                # 股票頭
                col1, col2, col3, col4 = st.columns([1, 1, 1, 2])
                
                with col1:
                    st.metric(analysis.symbol, f"${analysis.current_price:.2f}")
                
                with col2:
                    change_emoji = "🔼" if analysis.change_pct > 0 else "🔽"
                    st.metric("年變化", f"{change_emoji} {analysis.change_pct:.1f}%")
                
                with col3:
                    trend_emoji = "📈" if analysis.trend == 'UP' else "📉" if analysis.trend == 'DOWN' else "➡️"
                    st.metric("趨勢", f"{trend_emoji} {analysis.trend}")
                
                with col4:
                    st.write(f"**{analysis.recommendation}**")
                    st.caption(f"信心度：{analysis.confidence}%")
                
                # 詳細分析
                with st.expander(f"📊 {analysis.symbol} 詳細分析", expanded=True):
                    col1, col2, col3, col4 = st.columns(4)
                    
                    with col1:
                        st.write("**技術指標**")
                        st.write(f"RSI: {analysis.rsi:.1f}")
                        st.write(f"MACD: {analysis.macd:.2f}")
                        st.write(f"Signal: {analysis.macd_signal:.2f}")
                    
                    with col2:
                        st.write("**價格區間**")
                        st.write(f"支撐: ${analysis.support:.2f}")
                        st.write(f"阻力: ${analysis.resistance:.2f}")
                        st.write(f"現價: ${analysis.current_price:.2f}")
                    
                    with col3:
                        st.write("**止賺止蝕**")
                        st.write(f"目標: ${analysis.target_price:.2f}")
                        st.write(f"止蝕: ${analysis.stop_loss:.2f}")
                        st.write(f"R:R = 1:{analysis.risk_ratio:.2f}")
                    
                    with col4:
                        st.write("**期權建議**")
                        st.write(f"📊 Covered Call:")
                        st.write(f"   Strike: ${analysis.covered_call_strike:.0f}")
                        st.write(f"   Premium: ${analysis.covered_call_premium:.2f}")
                        st.write(f"📉 Sell Put:")
                        st.write(f"   Strike: ${analysis.sell_put_strike:.0f}")
                        st.write(f"   Premium: ${analysis.sell_put_premium:.2f}")
                
                # 操作建議
                with st.expander(f"💡 {analysis.symbol} 操作建議"):
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.write("**Covered Call（持有股票）**")
                        st.write(f"如果你持有 {analysis.symbol}:")
                        st.write(f"• 賣出 Call Strike ${analysis.covered_call_strike:.0f}")
                        st.write(f"• 收取 Premium ${analysis.covered_call_premium:.2f}")
                        st.write(f"• 目標：股價升到 ${analysis.resistance:.2f} 被行權")
                        st.write(f"• 止蝕：如果股價跌破 ${analysis.stop_loss:.2f}")
                    
                    with col2:
                        st.write("**Sell Put（收取權利金）**")
                        st.write(f"如果你想買入 {analysis.symbol}:")
                        st.write(f"• 賣出 Put Strike ${analysis.sell_put_strike:.0f}")
                        st.write(f"• 收取 Premium ${analysis.sell_put_premium:.2f}")
                        st.write(f"• 目標：股價在 ${analysis.support:.2f} 以上")
                        st.write(f"• 被行權：股價跌破 Strike，用 ${analysis.sell_put_strike:.0f} 買入")
                
                # 移除按鈕
                if st.button(f"🗑️ 移除 {analysis.symbol}", key=f"remove_{analysis.symbol}"):
                    analyzer.remove_stock(analysis.symbol)
                    st.rerun()
                
                st.markdown("---")
    
    else:
        st.info("👆 添加股票開始分析")
    
    # 說明
    with st.expander("📖 功能說明"):
        st.markdown("""
        ### 👁️ 觀察列表功能
        
        1. **添加股票** - 輸入股票代碼（如 AAPL, MSFT）
        
        2. **自動分析** - 系統分析：
           - 趨勢（上升/下降/橫行）
           - RSI（超買/超賣）
           - MACD（動量指標）
           - 支撐/阻力位
        
        3. **止賺止蝕** - 根據技術分析計算
        
        4. **期權建議**：
           - **Covered Call**：持有股票，賣出Call收權利金
           - **Sell Put**：收取權利金，等股價跌到目標價
        
        ### 策略建議
        
        | 情況 | 建議策略 |
        |------|----------|
        | RSI < 30 | Sell Put（超賣，低位接貨）|
        | RSI > 70 | Covered Call（超買，鎖定利潤）|
        | 上升趨勢 | 等回調做 Sell Put |
        | 下降趨勢 | 觀望 |
        """)


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='TradeFlow 觀察列表')
    parser.add_argument('--port', type=int, default=3008, help='Streamlit 端口')
    args = parser.parse_args()
    
    render_watchlist_page()
