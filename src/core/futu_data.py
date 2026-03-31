#!/usr/bin/env python3
"""
TradeFlow 富途數據源 v2
====================

使用富途 OpenAPI 獲取實時數據

作者：GTTD CEO
創建：2026-03-31

需要：
1. 富途證券戶口
2. Futu OpenD 客戶端 (https://www.futunn.com/en/download/openAPI)
3. pip install futu-api

使用方法：
1. 安裝 Futu OpenD 並登入
2. 運行此腳本
"""

import os
import sys
from datetime import datetime
from typing import Optional, Dict, List

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv('/home/pveadmin/.openclaw/workspace/projects/TradeFlow/.env')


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
        self.host = host
        self.port = port
        self.connected = False
        self._quote_ctx = None
    
    def connect(self) -> bool:
        """連接到 Futu OpenD"""
        try:
            from futu import OpenQuoteContext
            
            self._quote_ctx = OpenQuoteContext(host=self.host, port=self.port)
            self.connected = True
            print(f"✅ 已連接到富途 OpenD ({self.host}:{self.port})")
            return True
        except ImportError:
            print("❌ 需要安裝 futu-api: pip install futu-api")
            return False
        except Exception as e:
            print(f"❌ 連接富途失敗: {e}")
            return False
    
    def disconnect(self):
        """斷開連接"""
        if self._quote_ctx:
            self._quote_ctx.close()
            self.connected = False
            print("✅ 已斷開富途連接")
    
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
            # 轉換格式
            if '.' not in symbol:
                symbol = f'US.{symbol}'  # 默認為美股
            
            ret, data = self._quote_ctx.get_stock_quote([symbol])
            
            if ret == 0 and not data.empty:
                row = data.iloc[0]
                return {
                    'symbol': symbol,
                    'last': row.get('last_price'),
                    'open': row.get('open_price'),
                    'high': row.get('high_price'),
                    'low': row.get('low_price'),
                    'volume': row.get('volume'),
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'source': 'Futu (Real-time)'
                }
            return None
        except Exception as e:
            print(f"Error getting quote for {symbol}: {e}")
            return None
    
    def get_option_chain(self, symbol: str) -> Optional[Dict]:
        """
        獲取期權鏈
        
        Args:
            symbol: 股票代碼 (e.g., 'US.AAPL')
        
        Returns:
            dict: {'calls': [...], 'puts': [...]}
        """
        if not self.connected:
            if not self.connect():
                return None
        
        try:
            if '.' not in symbol:
                symbol = f'US.{symbol}'
            
            # 獲取到期日
            from futu import OptionExpirationDateQuery, OptionSettlementMode
            
            # 獲取期權鏈
            ret, data = self._quote_ctx.get_option_chain(
                stock_code=symbol,
                option_type=0,  # ALL
                expire_date=''   # 所有到期日
            )
            
            if ret == 0 and data is not None:
                return {
                    'symbol': symbol,
                    'chain': data,
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                }
            return None
        except Exception as e:
            print(f"Error getting option chain for {symbol}: {e}")
            return None
    
    def get_rsi(self, symbol: str, period: int = 14) -> Optional[float]:
        """
        計算 RSI (使用歷史數據)
        
        注意：富途 OpenD 需要付費行情才能獲取歷史數據
        這裡 fallback 到 yfinance
        """
        from src.core.rsi_scanner import RSIScanner
        
        # 轉換 symbol 格式
        if symbol.startswith('US.'):
            yf_symbol = symbol.replace('US.', '')
        elif symbol.startswith('HK.'):
            yf_symbol = symbol.replace('HK.', '') + '.HK'
        else:
            yf_symbol = symbol
        
        scanner = RSIScanner()
        return scanner.calculate_rsi(yf_symbol)


class FutuScanner:
    """富途股票掃描器"""
    
    def __init__(self):
        self.futu = FutuData()
        self.watchlist = {
            'US': ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'TSLA'],
            'HK': ['00700', '09988', '03690']
        }
    
    def scan_quotes(self, market: str = 'US') -> list:
        """掃描實時報價"""
        symbols = self.watchlist.get(market, [])
        results = []
        
        for symbol in symbols:
            quote = self.futu.get_quote(symbol)
            if quote:
                results.append(quote)
        
        return results
    
    def scan_with_rsi(self, market: str = 'US') -> list:
        """掃描並計算 RSI"""
        symbols = self.watchlist.get(market, [])
        results = []
        
        for symbol in symbols:
            rsi = self.futu.get_rsi(symbol)
            quote = self.futu.get_quote(symbol)
            
            if rsi and quote:
                results.append({
                    'symbol': symbol,
                    'price': quote.get('last'),
                    'rsi': rsi,
                    'source': 'Futu'
                })
        
        return results


def main():
    """主程序"""
    print("""
============================================================
📊 TradeFlow 富途數據源
============================================================

狀態：需要 Futu OpenD

安裝步驟：
1. 下載 Futu OpenD: https://www.futunn.com/en/download/openAPI
2. 安裝並登入富途帳戶
3. 啟動 OpenD (端口 3333)
4. 運行此腳本

============================================================
""")
    
    # 嘗試連接
    futu = FutuData()
    
    if futu.connect():
        print("\n✅ 已連接到富途！")
        
        # 獲取報價
        print("\n📈 獲取實時報價...")
        quote = futu.get_quote('US.AAPL')
        if quote:
            print(f"AAPL: ${quote.get('last'):.2f}")
        
        # 獲取 RSI
        print("\n📊 計算 RSI...")
        rsi = futu.get_rsi('AAPL')
        if rsi:
            print(f"AAPL RSI: {rsi:.1f}")
        
        futu.disconnect()
    else:
        print("""
⚠️ 無法連接到富途 OpenD

請確認：
1. Futu OpenD 已安裝
2. 已登入富途帳戶
3. OpenD 正在運行 (端口 3333)
        """)


if __name__ == '__main__':
    main()
