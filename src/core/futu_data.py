#!/usr/bin/env python3
"""
TradeFlow 富途數據源
==================

使用富途 OpenAPI 獲取實時數據

作者：GTTD CEO
創建：2026-03-31

需要：
1. 富途證券戶口
2. Futu OpenD 客戶端
3. API Key from https://openapi.futunn.com
"""

import os
import sys
from typing import Optional, Dict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class FutuData:
    """
    富途數據源
    ==========
    
    使用富途 OpenAPI 獲取實時行情
    
    安裝：
    pip install futu-api
    
    啟動 Futu OpenD 後調用
    """
    
    def __init__(self, host: str = '127.0.0.1', port: int = 3333):
        """
        初始化富途連接
        
        Args:
            host: Futu OpenD 地址 (預設 localhost)
            port: Futu OpenD 端口 (預設 3333)
        """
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
        """
        獲取實時報價
        
        Args:
            symbol: 股票代碼 (e.g., 'US.AAPL', 'HK.00700')
        
        Returns:
            dict: {'symbol', 'last', 'open', 'high', 'low', 'volume'}
        """
        if not self.connected:
            if not self.connect():
                return None
        
        try:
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
                    'timestamp': row.get('update_time')
                }
            return None
        except Exception as e:
            print(f"Error getting quote for {symbol}: {e}")
            return None
    
    def get_rsi(self, symbol: str, period: int = 14) -> Optional[float]:
        """
        計算 RSI (使用歷史數據)
        
        注意：富途 OpenD 需要付費行情才能獲取歷史數據
        """
        # 暫時使用 yfinance 計算 RSI
        import yfinance as yf
        
        # 轉換 symbol 格式
        if symbol.startswith('US.'):
            yf_symbol = symbol.replace('US.', '')
        elif symbol.startswith('HK.'):
            yf_symbol = symbol.replace('HK.', '') + '.HK'
        else:
            yf_symbol = symbol
        
        try:
            ticker = yf.Ticker(yf_symbol)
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
    
    def disconnect(self):
        """斷開連接"""
        if self._quote_ctx:
            self._quote_ctx.close()
            self.connected = False


class FutuScanner:
    """富途股票掃描器"""
    
    def __init__(self):
        self.futu = FutuData()
        self.watchlist = {
            'US': ['US.AAPL', 'US.MSFT', 'US.GOOGL', 'US.AMZN', 'US.META', 'US.NVDA', 'US.TSLA'],
            'HK': ['HK.00700', 'HK.09988', 'HK.03690']
        }
    
    def scan(self, market: str = 'US') -> list:
        """掃描市場"""
        results = []
        symbols = self.watchlist.get(market, [])
        
        for symbol in symbols:
            quote = self.futu.get_quote(symbol)
            rsi = self.futu.get_rsi(symbol)
            
            if quote and rsi:
                results.append({
                    'symbol': symbol,
                    'price': quote.get('last'),
                    'rsi': rsi
                })
        
        return results


def main():
    """主程序"""
    print("""
============================================================
📊 TradeFlow 富途數據源
============================================================

狀態：需要富途證券戶口 + Futu OpenD

安裝：pip install futu-api
下載：https://www.futunn.com/en/download/openAPI

連接步驟：
1. 安裝 Futu OpenD
2. 登入富途帳戶
3. 啟動 OpenD (端口 3333)
4. 運行此腳本
============================================================
""")
    
    # 嘗試連接
    futu = FutuData()
    
    if futu.connect():
        print("✅ 已連接到富途 OpenD")
        
        # 獲取報價
        quote = futu.get_quote('US.AAPL')
        if quote:
            print(f"AAPL: ${quote.get('last'):.2f}")
        
        futu.disconnect()
    else:
        print("⚠️ 無法連接到富途 OpenD")
        print("使用 yfinance 備份...")


if __name__ == '__main__':
    main()
