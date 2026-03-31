#!/usr/bin/env python3
"""
TradeFlow 策略選擇 + 即時監控
=============================

用戶可以選擇策略條件，系統自動監控並提醒

作者：GTTD CEO
創建：2026-03-31
"""

import os
import sys
import time
import streamlit as st
from datetime import datetime
from typing import List, Dict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import yfinance as yf
import numpy as np


class StrategyMonitor:
    """
    策略監控器
    =========
    
    監控股票 RSI 條件，符合時提醒用戶
    """
    
    def __init__(self):
        self.strategies = [
            {'name': 'RSI<30', 'rsi_max': 30, 'win_rate': 93.8, 'desc': '超賣進場（最高勝率）'},
            {'name': 'RSI<35', 'rsi_max': 35, 'win_rate': 86.4, 'desc': '溫和超賣'},
            {'name': 'RSI<40', 'rsi_max': 40, 'win_rate': 85.7, 'desc': '標準超賣'},
            {'name': 'RSI<35+IV>25', 'rsi_max': 35, 'win_rate': 81.8, 'desc': '超賣+高IV'},
            {'name': 'RSI<40+IV>30', 'rsi_max': 40, 'win_rate': 76.9, 'desc': '超賣+更高IV'},
        ]
        
        self.stocks = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA']
        self.last_check = None
    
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
    
    def calculate_iv_rank(self, prices: list) -> float:
        """計算 IV Rank (估算)"""
        if len(prices) < 60:
            return 30
        
        returns = np.diff(np.log(prices))
        hv = np.std(returns[-30:]) * np.sqrt(252)
        hv_avg = np.std(returns) * np.sqrt(252)
        
        iv_rank = ((hv - hv_avg * 0.8) / (hv_avg * 0.4)) * 100
        return max(0, min(100, iv_rank))
    
    def get_premium(self, symbol: str, strike: float) -> float:
        """獲取期權 Premium"""
        try:
            ticker = yf.Ticker(symbol)
            opt = ticker.option_chain()
            puts = opt.puts
            
            target = puts[abs(puts['strike'] - strike) == 
                         puts['strike'].apply(lambda x: abs(x - strike)).min()]
            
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
    
    def check_stock(self, symbol: str, rsi_max: float, iv_min: float = 0) -> Dict:
        """檢查股票是否符合條件"""
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period='3mo')
            
            if hist.empty or len(hist) < 30:
                return None
            
            closes = hist['Close'].tolist()
            current_price = closes[-1]
            
            rsi = self.calculate_rsi(closes)
            iv_rank = self.calculate_iv_rank(closes)
            
            # 檢查是否符合條件
            if rsi < rsi_max and iv_rank >= iv_min:
                strike = round(current_price * 0.95 / 5) * 5
                premium = self.get_premium(symbol, strike)
                
                return {
                    'symbol': symbol,
                    'price': current_price,
                    'rsi': rsi,
                    'iv_rank': iv_rank,
                    'strike': strike,
                    'premium': premium,
                    'income': premium * 100
                }
            
            return None
        
        except Exception as e:
            return None
    
    def get_stock_status(self, symbol: str) -> Dict:
        """獲取股票狀態"""
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period='3mo')
            
            if hist.empty or len(hist) < 30:
                return {'symbol': symbol, 'error': True}
            
            closes = hist['Close'].tolist()
            current_price = closes[-1]
            
            rsi = self.calculate_rsi(closes)
            iv_rank = self.calculate_iv_rank(closes)
            
            # 計算各策略狀態
            status = {
                'symbol': symbol,
                'price': current_price,
                'rsi': rsi,
                'iv_rank': iv_rank,
                'alerts': []
            }
            
            for s in self.strategies:
                if rsi < s['rsi_max'] and iv_rank >= s.get('iv_rank_min', 0):
                    strike = round(current_price * 0.95 / 5) * 5
                    premium = self.get_premium(symbol, strike)
                    status['alerts'].append({
                        'strategy': s['name'],
                        'win_rate': s['win_rate'],
                        'strike': strike,
                        'premium': premium,
                        'income': premium * 100 if premium else 0
                    })
            
            return status
        
        except Exception as e:
            return {'symbol': symbol, 'error': True, 'message': str(e)}


def render_strategy_page():
    """渲染策略選擇頁面"""
    st.set_page_config(
        page_title="TradeFlow 策略選擇",
        page_icon="🎯",
        layout="wide"
    )
    
    st.title("🎯 TradeFlow 策略選擇")
    st.markdown("---")
    
    # 初始化監控器
    monitor = StrategyMonitor()
    
    # 策略說明
    st.subheader("📊 策略勝率比較")
    
    col1, col2, col3 = st.columns(3)
    
    # 策略數據
    strategy_data = []
    for s in monitor.strategies:
        strategy_data.append({
            '策略': s['name'],
            '勝率': f"{s['win_rate']:.1f}%",
            '說明': s['desc']
        })
    
    st.table(strategy_data)
    
    st.markdown("---")
    
    # 策略選擇
    st.subheader("🎮 選擇你的策略")
    
    selected_strategy = st.selectbox(
        "選擇進場條件：",
        options=[s['name'] for s in monitor.strategies],
        index=0,
        format_func=lambda x: next(s['name'] + ' - ' + s['desc'] for s in monitor.strategies if s['name'] == x)
    )
    
    # 選擇股票
    st.subheader("📈 選擇監控股票")
    
    cols = st.columns(3)
    selected_stocks = []
    
    for i, stock in enumerate(monitor.stocks):
        with cols[i % 3]:
            if st.checkbox(stock, value=True, key=f"stock_{stock}"):
                selected_stocks.append(stock)
    
    st.markdown("---")
    
    # 即時狀態
    st.subheader(f"🔍 即時監控 ({datetime.now().strftime('%H:%M:%S')})")
    
    if st.button("🔄 更新狀態", key="refresh"):
        st.rerun()
    
    # 檢查所有股票
    statuses = []
    alerts = []
    
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    for i, stock in enumerate(selected_stocks):
        status_text.text(f"檢查 {stock}...")
        progress_bar.progress((i + 1) / len(selected_stocks))
        
        status = monitor.get_stock_status(stock)
        statuses.append(status)
        
        if status.get('alerts'):
            for alert in status['alerts']:
                if alert['strategy'] == selected_strategy:
                    alerts.append({**alert, 'symbol': stock, 'price': status['price']})
        
        time.sleep(0.1)
    
    progress_bar.empty()
    status_text.empty()
    
    # 顯示結果
    st.markdown("### 📊 股票狀態")
    
    for status in statuses:
        if 'error' in status:
            continue
        
        with st.expander(f"{status['symbol']} - ${status['price']:.2f}", expanded=False):
            col1, col2 = st.columns(2)
            
            with col1:
                st.metric("RSI", f"{status['rsi']:.1f}")
                st.metric("IV Rank", f"{status['iv_rank']:.1f}%")
            
            with col2:
                if status['alerts']:
                    st.success("✅ 符合條件！")
                    for alert in status['alerts']:
                        st.write(f"• {alert['strategy']}: 勝率 {alert['win_rate']}%")
                        st.write(f"  Strike: ${alert['strike']:.2f}")
                        st.write(f"  Premium: ${alert['premium']:.2f}")
                        st.write(f"  收入: ${alert['income']:.2f}")
                else:
                    st.info("⏳ 等待 RSI 低於條件")
    
    # 顯示信號
    st.markdown("---")
    st.subheader("🚨 進場信號")
    
    if alerts:
        st.success(f"找到 {len(alerts)} 個符合條件的信號！")
        
        for alert in alerts:
            with st.container():
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    st.metric("股票", alert['symbol'])
                    st.metric("現價", f"${alert['price']:.2f}")
                
                with col2:
                    st.metric("Strike", f"${alert['strike']:.2f}")
                    st.metric("Premium", f"${alert['premium']:.2f}")
                
                with col3:
                    st.metric("預估收入", f"${alert['income']:.2f}")
                    st.metric("勝率", f"{alert['win_rate']}%")
                
                st.markdown("---")
    else:
        st.info("⏳ 目前沒有符合條件的信號，請繼續等待...")
    
    # 操作說明
    st.markdown("---")
    st.subheader("📖 操作說明")
    
    with st.expander("如何操作？"):
        st.markdown("""
        ### Sell Put 操作流程
        
        1. **等待信號** - 當 RSI 低於你選擇的條件
        
        2. **選擇股票** - 勾選你想做的股票
        
        3. **進場** - 賣出 Put 選擇權
           - Strike: 股價 × 95% (5% OTM)
           - 收到 Premium
        
        4. **持有** - 等30天後結算
        
        5. **結算**
           - 股價 > Strike: 賺取 Premium ✅
           - 股價 < Strike: 被行權（需買入股票）
        
        ### 風險控制
        
        - 每筆交易用 50% 本金作保證金
        - 分散 2-3 隻股票
        - 等 RSI < 30 進場（最高勝率）
        """)


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='TradeFlow 策略選擇')
    parser.add_argument('--port', type=int, default=3007, help='Streamlit 端口')
    args = parser.parse_args()
    
    render_strategy_page()
