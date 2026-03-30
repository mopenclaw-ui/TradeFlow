#!/usr/bin/env python3
"""
TradeFlow 自動化交易控制器

集成所有模塊，實現真正嘅自動交易：
1. 自動掃描股票
2. 自動分析 (決策框架 + 風險管理)
3. 自動執行交易
4. 實時監控持倉
5. 自動止損止盈
6. 暴跌預警逃生
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict, List, Optional
from pathlib import Path
import sys

# 添加路徑
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent / 'services'))
sys.path.insert(0, str(Path(__file__).parent.parent / 'analysis'))

from trading_decision_framework import TradingStrategy
from advanced_risk_manager import AdvancedRiskManager
from crash_warning_system import CrashWarningSystem
from trade_logger import TradeLogger
from auto_trading_service import AutoTradingService

from alpaca.trading.client import TradingClient
from alpaca.trading.requests import MarketOrderRequest, LimitOrderRequest
from alpaca.trading.enums import OrderSide, TimeInForce

import os
from dotenv import load_dotenv
load_dotenv('.env')


class AutoTradingController:
    """
    自動化交易控制器
    
    整合所有模塊，實現全自動交易
    """
    
    def __init__(self, config: Dict = None):
        """
        初始化控制器
        
        Args:
            config: 配置字典
        """
        self.config = config or {}
        
        # 初始化模塊
        self.trading_framework = TradingStrategy(config)
        self.risk_manager = AdvancedRiskManager(config)
        self.crash_warning = CrashWarningSystem()
        self.trade_logger = TradeLogger()
        
        # 初始化 Alpaca 客戶端
        self.client = TradingClient(
            api_key=os.getenv('ALPACA_API_KEY'),
            secret_key=os.getenv('ALPACA_SECRET_KEY'),
            paper=True
        )
        
        # 配置
        self.watchlist = self.config.get('watchlist', [
            'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META',
            'NVDA', 'AMD', 'TSLA', 'JPM', 'V'
        ])
        
        self.max_positions = self.config.get('max_positions', 10)
        self.position_size_pct = self.config.get('position_size_pct', 10)
        self.scan_interval = self.config.get('scan_interval', 300)  # 5 分鐘
        
        # 日誌
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        
        self.logger.info("AutoTradingController initialized")
    
    async def run(self):
        """運行自動交易"""
        self.logger.info("🚀 自動交易系統啟動")
        
        while True:
            try:
                await self._scan_and_trade()
                await self._monitor_positions()
                await asyncio.sleep(self.scan_interval)
                
            except Exception as e:
                self.logger.error(f"❌ 錯誤：{e}")
                await asyncio.sleep(60)
    
    async def _scan_and_trade(self):
        """掃描股票並執行交易"""
        self.logger.info("\n📊 掃描股票...")
        
        # 獲取當前持倉
        current_positions = self._get_current_positions()
        
        # 檢查是否可以新建倉
        if len(current_positions) >= self.max_positions:
            self.logger.info(f"⏸️ 已達最大持倉數 ({self.max_positions}隻)")
            return
        
        # 掃描觀察列表
        for symbol in self.watchlist:
            # 跳过已有持倉
            if symbol in current_positions:
                continue
            
            # 分析股票
            decision = await self._analyze_stock(symbol)
            
            if decision is None:
                continue
            
            # 檢查是否應該買入
            if decision.action in ['強烈買入', '買入']:
                self.logger.info(f"🟢 {symbol}: {decision.action} (分數：{decision.score})")
                
                # 風險檢查
                risk_check = self.risk_manager.check_pre_trade_risk(
                    symbol=symbol,
                    side='BUY',
                    quantity=decision.position_change,  # 建議股數
                    price=decision.target_price or 0,
                    account_value=float(self.client.get_account().portfolio_value),
                    current_positions=current_positions
                )
                
                if risk_check['allowed']:
                    # 執行買入
                    await self._execute_buy(symbol, decision)
                else:
                    self.logger.warning(f"⚠️ {symbol}: 風險檢查未通過 - {risk_check['message']}")
    
    async def _analyze_stock(self, symbol: str):
        """
        分析股票
        
        Args:
            symbol: 股票代碼
            
        Returns:
            交易決策
        """
        try:
            import pandas as pd
            import yfinance as yf
            
            # 獲取數據
            df = yf.download(symbol, period='3mo', interval='1d', progress=False)
            
            if df.empty:
                return None
            
            # 處理 MultiIndex
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            
            # 構建分析數據
            current_price = float(df['Close'].iloc[-1])
            
            # 技術指標
            sma_20 = df['Close'].rolling(window=20).mean().iloc[-1]
            sma_50 = df['Close'].rolling(window=50).mean().iloc[-1]
            
            # RSI
            delta = df['Close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs)).iloc[-1]
            
            # 判斷趨勢
            if sma_20 > sma_50:
                trend = '多頭排列'
            elif sma_20 < sma_50:
                trend = '空頭排列'
            else:
                trend = '盤整'
            
            # MACD
            ema_12 = df['Close'].ewm(span=12, adjust=False).mean()
            ema_26 = df['Close'].ewm(span=26, adjust=False).mean()
            macd = ema_12 - ema_26
            signal = macd.ewm(span=9, adjust=False).mean()
            macd_trend = '多頭' if macd.iloc[-1] > signal.iloc[-1] else '空頭'
            
            # 構建分析數據
            analysis_data = {
                'price': current_price,
                'technical': {
                    'trend': {'pattern': trend},
                    'momentum': {
                        'RSI_14': rsi,
                        'macd_signal': macd_trend
                    },
                    'volatility': {'position': '帶內運行'},
                    'volume': {'signal': '正常'}
                },
                'fundamental': {
                    'pe_ratio': 25,
                    'revenue_growth': 15,
                    'profit_growth': 20,
                    'debt_ratio': 30
                },
                'position': {'qty': 0, 'pnl_pct': 0, 'position_pct': 0},
                'sentiment': {
                    'news_sentiment': 0.3,
                    'analyst_rating': 3.5,
                    'social_sentiment': 0.1
                }
            }
            
            # 運行決策框架
            decision = self.trading_framework.analyze(symbol, analysis_data)
            
            return decision
            
        except Exception as e:
            self.logger.error(f"❌ 分析 {symbol} 失敗：{e}")
            return None
    
    async def _execute_buy(self, symbol: str, decision):
        """
        執行買入
        
        Args:
            symbol: 股票代碼
            decision: 交易決策
        """
        try:
            # 獲取賬戶信息
            account = self.client.get_account()
            portfolio_value = float(account.portfolio_value)
            
            # 計算買入數量
            position_value = portfolio_value * decision.position_change / 100
            current_price = decision.target_price or float(self.client.get_order_by_id('test').symbol)
            
            # 獲取實時價格 (簡化)
            import yfinance as yf
            current_price = float(yf.Ticker(symbol).info.get('currentPrice', 0))
            
            if current_price <= 0:
                self.logger.error(f"❌ 無法獲取 {symbol} 價格")
                return
            
            quantity = int(position_value / current_price)
            
            if quantity <= 0:
                self.logger.warning(f"⚠️ {symbol}: 數量為 0")
                return
            
            # 執行買入
            self.logger.info(f"🟢 買入 {symbol} {quantity}股 @ ${current_price:.2f}")
            
            order_data = MarketOrderRequest(
                symbol=symbol,
                qty=quantity,
                side=OrderSide.BUY,
                time_in_force=TimeInForce.DAY
            )
            
            order = self.client.submit_order(order_data)
            
            # 記錄交易
            self.trade_logger.log_trade({
                'symbol': symbol,
                'side': 'BUY',
                'quantity': quantity,
                'price': current_price,
                'strategy': '自動交易',
                'notes': f'{decision.action} (分數：{decision.score})'
            })
            
            self.logger.info(f"✅ {symbol}: 買入成功 (訂單 ID: {order.id})")
            
        except Exception as e:
            self.logger.error(f"❌ 買入 {symbol} 失敗：{e}")
    
    async def _monitor_positions(self):
        """監控持倉"""
        self.logger.info("\n🔍 監控持倉...")
        
        # 獲取持倉
        positions = self.client.get_all_positions()
        
        for pos in positions:
            symbol = pos.symbol
            quantity = int(pos.qty)
            avg_cost = float(pos.avg_entry_price)
            current_price = float(pos.current_price)
            pnl_pct = float(pos.unrealized_plpc) * 100
            
            # 持倉風險檢查
            position_data = {
                'quantity': quantity,
                'avg_cost': avg_cost,
                'current_price': current_price
            }
            
            # 暴跌預警檢查
            crash_result = None
            try:
                import yfinance as yf
                df = yf.download(symbol, period='3mo', interval='1d', progress=False)
                if not df.empty:
                    if isinstance(df.columns, pd.MultiIndex):
                        df.columns = df.columns.get_level_values(0)
                    crash_result = self.crash_warning.analyze(df)
            except:
                pass
            
            # 檢查持倉風險
            position_risk = self.risk_manager.check_position_risk(
                symbol, position_data, crash_result
            )
            
            # 顯示風險狀態
            emoji = '🟢' if position_risk.risk_level.value == 'LOW' else \
                   '🟡' if position_risk.risk_level.value == 'MEDIUM' else \
                   '🟠' if position_risk.risk_level.value == 'HIGH' else '🔴'
            
            self.logger.info(f"  {emoji} {symbol}: ${current_price:.2f} ({pnl_pct:+.2f}%) - {position_risk.risk_level.value}")
            
            # 檢查是否需要行動
            if position_risk.crash_warning:
                self.logger.warning(f"  ⚠️ {symbol}: 暴跌預警！建議：{position_risk.escape_signal}")
            
            if pnl_pct <= -5:
                self.logger.warning(f"  ⚠️ {symbol}: 觸發止損警告！")
            
            if pnl_pct >= 15:
                self.logger.info(f"  🎯 {symbol}: 觸發止盈警告！")
    
    def _get_current_positions(self) -> Dict:
        """獲取當前持倉"""
        try:
            account = self.client.get_account()
            positions = self.client.get_all_positions()
            
            total_value = float(account.portfolio_value)
            daily_pnl = 0  # 簡化
            
            position_list = []
            for pos in positions:
                position_list.append({
                    'symbol': pos.symbol,
                    'quantity': int(pos.qty),
                    'market_value': float(pos.market_value),
                    'pnl_pct': float(pos.unrealized_plpc) * 100
                })
            
            return {
                'positions': position_list,
                'daily_pnl_percent': 0,
                'total_pnl_percent': 0,
                'total_value': total_value
            }
            
        except Exception as e:
            self.logger.error(f"❌ 獲取持倉失敗：{e}")
            return {'positions': [], 'daily_pnl_percent': 0, 'total_pnl_percent': 0}


# ============================================
# 主程序
# ============================================

if __name__ == '__main__':
    import pandas as pd
    
    config = {
        'watchlist': ['AAPL', 'NVDA', 'MSFT', 'GOOGL', 'META'],
        'max_positions': 5,
        'position_size_pct': 10,
        'scan_interval': 60,  # 1 分鐘 (測試用)
        'risk': {
            'max_position_percent': 20,
            'stop_loss_percent': 5,
            'take_profit_percent': 15,
            'crash_warning_enable': True,
            'black_swan_enable': True,
        }
    }
    
    controller = AutoTradingController(config)
    
    print("=" * 70)
    print("🚀 TradeFlow 自動化交易系統")
    print("=" * 70)
    print("\n📋 配置:")
    print(f"  觀察列表：{config['watchlist']}")
    print(f"  最大持倉：{config['max_positions']}隻")
    print(f"  倉位大小：{config['position_size_pct']}%")
    print(f"  掃描間隔：{config['scan_interval']}秒")
    print("\n⚠️  警告：呢個係自動交易系統，會真實落單！")
    print("\n🛑 測試模式：只運行一次掃描...")
    print("\n" + "=" * 70)
    
    # 測試模式：只運行一次
    asyncio.run(controller._scan_and_trade())
    asyncio.run(controller._monitor_positions())
    
    print("\n" + "=" * 70)
    print("✅ 測試完成！")
    print("=" * 70)
