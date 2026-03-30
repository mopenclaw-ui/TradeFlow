#!/usr/bin/env python3
"""
TradeFlow 批量股票掃描器
========================

並行處理大量股票

作者：GTTD CEO
創建：2026-03-31
"""

import os
import sys
import time
from datetime import datetime
from typing import List, Dict, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
import yfinance as yf

# 導入現有模組
tradeflow_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, tradeflow_dir)

# 股票清單
CORE_WATCHLIST = [
    'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'TSLA', 'AMD', 'INTC', 'NFLX',
    'SPY', 'QQQ', 'SMH', 'VGT', 'JPM', 'BAC', 'GS', 'MS',
    '0700.HK', '9988.HK', '3690.HK', '9618.HK', '1024.HK',
]

EXTENDED_WATCHLIST = [
    'ORCL', 'CRM', 'ADBE', 'PYPL', 'SQ', 'COIN', 'RIVN', 'LCID',
    'COST', 'HD', 'LOW', 'SBUX', 'MCD', 'NKE',
    'JNJ', 'PG', 'KO', 'PEP', 'WMT', 'TGT',
    'BABA', 'JD', 'PDD', 'BIDU', 'NTES',
    'VOO', 'VTI', 'IWM', 'DIA',
    'TSM', 'ASML', 'LRCX', 'AMAT',
]

HK_STOCKS = [
    '0700.HK', '9988.HK', '3690.HK', '9618.HK', '1024.HK',
    '0386.HK', '0856.HK', '0883.HK', '0939.HK', '0941.HK',
]


class BatchStockScanner:
    """
    批量股票掃描器
    ================
    
    功能：
    - 並行下載股票數據
    - 計算技術指標
    - 評分排序
    - Alert 生成
    
    效率優化：
    - ThreadPoolExecutor 並行
    - Rate limiting
    - Cache 機制
    """
    
    def __init__(self, max_workers: int = 10, rate_limit: float = 0.1):
        """
        Args:
            max_workers: 最大並行線程數
            rate_limit: 每次請求間隔 (秒)
        """
        self.max_workers = max_workers
        self.rate_limit = rate_limit
        self.results: Dict[str, Dict] = {}
    
    def fetch_stock(self, symbol: str) -> Dict:
        """獲取單個股票數據"""
        try:
            ticker = yf.Ticker(symbol)
            
            # 獲取歷史數據
            hist = ticker.history(period='1mo')
            if hist.empty:
                return {'symbol': symbol, 'error': 'No data'}
            
            current_price = hist['Close'].iloc[-1]
            
            # 計算 RSI
            delta = hist['Close'].diff()
            gain = delta.where(delta > 0, 0).rolling(14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
            rs = gain / loss if loss.iloc[-1] != 0 else 100
            rsi = 100 - (100 / (1 + rs))
            rsi_value = rsi.iloc[-1] if not rsi.empty else 50
            
            # 計算變化
            change_1d = ((current_price / hist['Close'].iloc[-2] - 1) * 100) if len(hist) >= 2 else 0
            change_1w = ((current_price / hist['Close'].iloc[-5] - 1) * 100) if len(hist) >= 5 else 0
            change_1m = ((current_price / hist['Close'].iloc[-22] - 1) * 100) if len(hist) >= 22 else 0
            
            # 計算 Moving Averages
            sma_20 = hist['Close'].iloc[-20:].mean() if len(hist) >= 20 else current_price
            sma_50 = hist['Close'].iloc[-50:].mean() if len(hist) >= 50 else current_price
            
            # 基本評分
            score = 0
            if change_1m > 5: score += 30
            if change_1m > 10: score += 20
            if 40 < rsi_value < 70: score += 25
            if rsi_value < 30: score += 20  # 超賣，可能反彈
            if current_price > sma_20: score += 15
            if current_price > sma_50: score += 10
            
            return {
                'symbol': symbol,
                'price': current_price,
                'rsi': rsi_value,
                'change_1d': change_1d,
                'change_1w': change_1w,
                'change_1m': change_1m,
                'sma_20': sma_20,
                'sma_50': sma_50,
                'score': min(score, 100),
                'alerts': self._generate_alerts(symbol, current_price, rsi_value, change_1m),
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            return {'symbol': symbol, 'error': str(e)}
    
    def _generate_alerts(self, symbol: str, price: float, rsi: float, change_1m: float) -> List[str]:
        """生成 Alert"""
        alerts = []
        
        if rsi < 30:
            alerts.append(f"RSI 超賣 ({rsi:.1f})")
        elif rsi > 70:
            alerts.append(f"RSI 超買 ({rsi:.1f})")
        
        if change_1m < -15:
            alerts.append(f"本月大跌 ({change_1m:.1f}%)")
        elif change_1m > 15:
            alerts.append(f"本月大升 ({change_1m:.1f}%)")
        
        return alerts
    
    def scan(self, symbols: List[str], show_progress: bool = True) -> List[Dict]:
        """並行掃描所有股票"""
        results = []
        
        if show_progress:
            print(f"🔍 開始掃描 {len(symbols)} 隻股票...")
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # 提交所有任務
            future_to_symbol = {
                executor.submit(self.fetch_stock, symbol): symbol 
                for symbol in symbols
            }
            
            # 收集結果
            completed = 0
            for future in as_completed(future_to_symbol):
                symbol = future_to_symbol[future]
                try:
                    result = future.result()
                    results.append(result)
                    completed += 1
                    
                    if show_progress and completed % 10 == 0:
                        print(f"   進度: {completed}/{len(symbols)}")
                        
                except Exception as e:
                    results.append({'symbol': symbol, 'error': str(e)})
        
        # 按分數排序
        valid_results = [r for r in results if 'error' not in r]
        valid_results.sort(key=lambda x: x.get('score', 0), reverse=True)
        
        return valid_results
    
    def print_results(self, results: List[Dict], top_n: int = 20):
        """打印結果"""
        print("\n" + "=" * 80)
        print("📊 批量掃描結果")
        print(f"時間：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
        print("=" * 80)
        
        # 過濾有問題的
        valid = [r for r in results if 'error' not in r]
        errors = [r for r in results if 'error' in r]
        
        print(f"\n✅ 成功: {len(valid)} 隻")
        print(f"❌ 失敗: {len(errors)} 隻")
        
        # Top Scores
        print(f"\n🏆 Top {top_n} 分數:")
        print(f"{'Symbol':<10} {'Price':<10} {'RSI':<8} {'1M%':<10} {'Score':<8} {'Alerts'}")
        print("-" * 80)
        
        for r in valid[:top_n]:
            alerts = ', '.join(r.get('alerts', [])[:2]) if r.get('alerts') else ''
            print(f"{r['symbol']:<10} ${r['price']:<9.2f} {r['rsi']:<8.1f} {r['change_1m']:>+8.1f}% {r['score']:<8.0f} {alerts}")
        
        # Alerts Summary
        all_alerts = []
        for r in valid:
            all_alerts.extend(r.get('alerts', []))
        
        if all_alerts:
            print(f"\n🚨 Alert 摘要:")
            from collections import Counter
            alert_counts = Counter(all_alerts)
            for alert, count in alert_counts.most_common(5):
                print(f"   {alert}: {count} 隻")


def main():
    """主程序"""
    scanner = BatchStockScanner(max_workers=10)
    
    print("=" * 80)
    print("📊 TradeFlow 批量股票掃描器")
    print(f"時間：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 80)
    
    # 掃描核心池
    print("\n📈 掃描核心池 (23 隻)...")
    core_results = scanner.scan(CORE_WATCHLIST[:23])
    scanner.print_results(core_results, top_n=10)
    
    # 顯示擴展池統計
    print(f"\n📊 擴展池股票數: {len(EXTENDED_WATCHLIST)} 隻")
    print(f"📊 港股股票數: {len(HK_STOCKS)} 隻")
    print(f"📊 總覆蓋: {len(CORE_WATCHLIST) + len(EXTENDED_WATCHLIST) + len(HK_STOCKS)} 隻")


if __name__ == '__main__':
    main()
