#!/usr/bin/env python3
"""
TradeFlow 數據源管理器
====================

支持多個數據源，用戶可選擇：
- yfinance: 免費，延遲 15-20 分鐘
- 富途: 實時，需要 Futu OpenD

作者：GTTD CEO
創建：2026-03-31
"""

import os
import sys
from datetime import datetime
from typing import Optional, Dict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 讀取 .env
from dotenv import load_dotenv
load_dotenv('/home/pveadmin/.openclaw/workspace/projects/TradeFlow/.env')


class DataSource:
    """數據源介面"""
    
    def __init__(self, source: str = None):
        """
        初始化數據源
        
        Args:
            source: 'yfinance' 或 'futu'
                   如果為 None，從環境變量讀取
        """
        self.source = source or os.getenv('DATA_SOURCE', 'yfinance')
        self._yfinance = None
        self._futu = None
    
    @property
    def name(self) -> str:
        """當前數據源名稱"""
        names = {
            'yfinance': 'Yahoo Finance (yfinance)',
            'futu': '富途 OpenAPI'
        }
        return names.get(self.source, 'Unknown')
    
    @property
    def is_realtime(self) -> bool:
        """是否實時數據"""
        return self.source == 'futu'
    
    def _get_yfinance(self):
        """獲取 yfinance 實例"""
        if self._yfinance is None:
            self._yfinance = YFinanceData()
        return self._yfinance
    
    def _get_futu(self):
        """獲取富途實例"""
        if self._futu is None:
            self._futu = FutuData()
        return self._futu
    
    def get_quote(self, symbol: str) -> Optional[Dict]:
        """獲取報價"""
        if self.source == 'futu':
            return self._get_futu().get_quote(symbol)
        else:
            return self._get_yfinance().get_quote(symbol)
    
    def get_rsi(self, symbol: str, period: int = 14) -> Optional[float]:
        """計算 RSI"""
        if self.source == 'futu':
            return self._get_futu().get_rsi(symbol, period)
        else:
            return self._get_yfinance().get_rsi(symbol, period)
    
    def get_historical(self, symbol: str, period: str = '1mo') -> Optional[Dict]:
        """獲取歷史數據"""
        if self.source == 'futu':
            return self._get_futu().get_historical(symbol, period)
        else:
            return self._get_yfinance().get_historical(symbol, period)


class YFinanceData:
    """Yahoo Finance 數據源"""
    
    def get_quote(self, symbol: str) -> Optional[Dict]:
        """獲取報價"""
        try:
            import yfinance as yf
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period='1d')
            
            if hist.empty:
                return None
            
            return {
                'symbol': symbol,
                'last': hist['Close'].iloc[-1],
                'open': hist['Open'].iloc[-1],
                'high': hist['High'].iloc[-1],
                'low': hist['Low'].iloc[-1],
                'volume': hist['Volume'].iloc[-1],
                'source': 'yfinance'
            }
        except:
            return None
    
    def get_rsi(self, symbol: str, period: int = 14) -> Optional[float]:
        """計算 RSI"""
        try:
            import yfinance as yf
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period='1mo')
            
            if len(hist) < period + 1:
                return None
            
            closes = hist['Close'].tolist()
            deltas = [closes[i] - closes[i-1] for i in range(1, len(closes))]
            gains = [d if d > 0 else 0 for d in deltas]
            losses = [-d if d < 0 else 0 for d in deltas]
            
            avg_gain = sum(gains[-period:]) / period
            avg_loss = sum(losses[-period:]) / period
            
            if avg_loss == 0:
                return 100
            
            rs = avg_gain / avg_loss
            return 100 - (100 / (1 + rs))
        except:
            return None
    
    def get_historical(self, symbol: str, period: str = '1mo') -> Optional[Dict]:
        """獲取歷史數據"""
        try:
            import yfinance as yf
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period=period)
            
            if hist.empty:
                return None
            
            return {
                'symbol': symbol,
                'closes': hist['Close'].tolist(),
                'volumes': hist['Volume'].tolist(),
                'source': 'yfinance'
            }
        except:
            return None


class FutuData:
    """富途 OpenAPI 數據源"""
    
    def __init__(self, host: str = '127.0.0.1', port: int = 3333):
        self.host = host
        self.port = port
        self.connected = False
        self._quote_ctx = None
    
    def connect(self) -> bool:
        """連接到 Futu OpenD"""
        try:
            from futu import QuoteHub
            self._quote_ctx = QuoteHub(host=self.host, port=self.port)
            self.connected = True
            return True
        except ImportError:
            print("❌ 需要安裝 futu-api: pip install futu-api")
            return False
        except Exception as e:
            print(f"❌ 連接富途失敗: {e}")
            return False
    
    def get_quote(self, symbol: str) -> Optional[Dict]:
        """獲取實時報價"""
        if not self.connected:
            if not self.connect():
                return None
        
        try:
            # 轉換 symbol 格式 (US.AAPL -> US.AAPL)
            ret, data = self._quote_ctx.get_stock_quote([symbol])
            
            if ret == 0 and not data.empty:
                row = data.iloc[0]
                return {
                    'symbol': symbol,
                    'last': row.get('last'),
                    'open': row.get('open'),
                    'high': row.get('high'),
                    'low': row.get('low'),
                    'volume': row.get('volume'),
                    'source': 'futu'
                }
            return None
        except Exception as e:
            return None
    
    def get_rsi(self, symbol: str, period: int = 14) -> Optional[float]:
        """計算 RSI (使用歷史數據)"""
        # 富途 OpenD 需要付費行情才能獲取歷史
        # 暫時 fallback 到 yfinance
        yf = YFinanceData()
        return yf.get_rsi(symbol.replace('US.', ''), period)
    
    def get_historical(self, symbol: str, period: str = '1mo') -> Optional[Dict]:
        """獲取歷史數據"""
        # 富途 OpenD 需要付費行情
        yf = YFinanceData()
        return yf.get_historical(symbol.replace('US.', ''), period)
    
    def disconnect(self):
        """斷開連接"""
        if self._quote_ctx:
            self._quote_ctx.close()
            self.connected = False


class Scanner:
    """股票掃描器（支持多數據源）"""
    
    def __init__(self, source: str = None):
        """
        初始化掃描器
        
        Args:
            source: 'yfinance' 或 'futu'
        """
        self.data = DataSource(source)
        self.watchlist = {
            'US': ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'TSLA', 'AMD', 'INTC', 'NFLX', 'SPY', 'QQQ'],
            'HK': ['0700.HK', '9988.HK', '3690.HK', '1810.HK', '9618.HK']
        }
    
    @property
    def source_name(self) -> str:
        """當前數據源名稱"""
        return self.data.name
    
    @property
    def is_realtime(self) -> bool:
        """是否實時"""
        return self.data.is_realtime
    
    def scan(self, symbols: list = None) -> list:
        """掃描股票 RSI"""
        if symbols is None:
            symbols = self.watchlist['US']
        
        results = []
        
        print(f'\n📈 US Stocks RSI Scan ({self.source_name})')
        print('=' * 60)
        
        for symbol in symbols:
            rsi = self.data.get_rsi(symbol)
            quote = self.data.get_quote(symbol)
            
            if rsi and quote:
                price = quote.get('last')
                results.append({
                    'symbol': symbol,
                    'rsi': rsi,
                    'price': price,
                    'source': self.data.source
                })
                
                # 狀態
                if rsi < 30:
                    status = '🔴 超賣'
                elif rsi > 70:
                    status = '🔴 超買'
                else:
                    status = '🟢 中性'
                
                print(f'  {symbol:<8} ${price:<10.2f} RSI: {rsi:>5.1f} {status}')
        
        print('=' * 60)
        return results
    
    def get_sell_put_opportunities(self, results: list = None) -> list:
        """獲取 Sell Put 機會"""
        if results is None:
            results = self.scan()
        
        opportunities = []
        
        for r in results:
            if r['rsi'] < 35:
                strike = r['price'] * 0.95
                premium = r['price'] * 0.018
                monthly_return = (premium / strike) * 100
                
                opportunities.append({
                    'symbol': r['symbol'],
                    'price': r['price'],
                    'strike': strike,
                    'premium': premium,
                    'monthly_return': monthly_return,
                    'rsi': r['rsi']
                })
        
        opportunities.sort(key=lambda x: x['monthly_return'], reverse=True)
        return opportunities


def main():
    """主程序"""
    import argparse
    
    parser = argparse.ArgumentParser(description='TradeFlow RSI Scanner')
    parser.add_argument('--source', '-s', choices=['yfinance', 'futu'], 
                       help='數據源: yfinance (免費/延遲) 或 futu (實時/需富途帳戶)')
    parser.add_argument('--list', '-l', action='store_true', help='列出可用數據源')
    args = parser.parse_args()
    
    if args.list:
        print("""
📊 可用數據源：

1. yfinance (預設)
   - 費用: 免費
   - 延遲: 15-20 分鐘
   - 需要: 無
   - 狀態: ✅ 可用

2. futu (富途)
   - 費用: 富途用戶免費
   - 延遲: 實時
   - 需要: 富途證券戶口 + Futu OpenD
   - 狀態: ⚠️ 需要配置
""")
        return
    
    # 創建掃描器
    scanner = Scanner(source=args.source)
    
    print(f'\n📊 數據源: {scanner.source_name}')
    print(f'📡 實時: {"是" if scanner.is_realtime else "否 (延遲 15-20 分鐘)"}')
    
    # 掃描
    results = scanner.scan()
    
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
