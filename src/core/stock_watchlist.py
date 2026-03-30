#!/usr/bin/env python3
"""
TradeFlow 股票清單管理器
======================

擴大股票覆蓋範圍

作者：GTTD CEO
創建：2026-03-31
"""

from typing import List, Dict

# ============ 三層股票池 ============

# 核心池 - 每日實時監控 (20-30 隻)
CORE_WATCHLIST = [
    # US Tech Giants
    'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'TSLA', 'AMD', 'INTC', 'NFLX',
    # US ETFs (大盤基準)
    'SPY', 'QQQ', 'SMH', 'VGT',
    # US Financials
    'JPM', 'BAC', 'GS', 'MS',
    # HK Tech Giants
    '0700.HK', '9988.HK', '3690.HK', '9618.HK', '1024.HK',
]

# 擴展池 - 每小時掃描 (50-100 隻)
EXTENDED_WATCHLIST = [
    # More US Tech
    'ORCL', 'CRM', 'ADBE', 'PYPL', 'SQ', 'COIN', 'RIVN', 'LCID',
    # US Growth
    'COST', 'HD', 'LOW', 'SBUX', 'MCD', 'NKE',
    # US Dividend/Value
    'JNJ', 'PG', 'KO', 'PEP', 'WMT', 'TGT',
    # China Tech (ADR)
    'BABA', 'JD', 'PDD', 'BIDU', 'NTES',
    # ETFs
    'VOO', 'VTI', 'IWM', 'DIA',
    # Semiconductors
    'TSM', 'ASML', 'LRCX', 'AMAT',
]

# 預備池 - 每日篩選 (擴展到 200 隻)
PREP_WATCHLIST = [
    # S&P 500 Components (精選 100 隻)
    'MMM', 'ABT', 'ABBV', 'ACN', 'AIG', 'AXP', 'BA', 'CAT',
    'CVX', 'C', 'CL', 'CVS', 'XOM', 'FDX', 'GE', 'GILD',
    'GM', 'HAL', 'HON', 'HPQ', 'IBM', 'KMB', 'LLY', 'LMT',
    'MDT', 'MET', 'MGM', 'NEE', 'NEM', 'NTAP', 'NUE', 'OXY',
    'PFE', 'PM', 'PNC', 'PRU', 'QCOM', 'RTX', 'SLB', 'SO',
    'SPG', 'T', 'TMO', 'TXN', 'UNH', 'UNP', 'USB', 'VZ',
    'WFC', 'WMT', 'SPY', 'QQQ', 'DIA', 'IWM', 'VTI', 'VEA',
    'VWO', 'BND', 'AGG', 'TLT', 'GLD', 'SLV', 'OIL', 'USO',
    # 更多科技股
    'NOW', 'SNOW', 'DDOG', 'NET', 'UBER', 'LYFT', 'ABNB', 'DASH',
    'ZM', 'DOCU', 'TWLO', 'SPLK', 'OKTA', 'CRWD', 'ZS', 'PANW',
    'NET', 'FTNT', 'MDB', 'TEAM', 'WDAY', 'SAPI', 'APP', 'AFRM',
    # 更多醫療股
    'UNH', 'CVS', 'CI', 'HUM', 'ANTM', 'CNC', 'HCA', 'MOH',
    'EW', 'DXCM', 'IDXX', 'IQV', 'REGN', 'VRTX', 'MRNA', 'BIIB',
    # 更多金融股
    'BLK', 'SCHW', 'TFC', 'COF', 'USB', 'STT', 'SPGI', 'MCO',
    'AXP', 'DFS', 'odis', 'BRO', 'FIS', 'FITB', 'KEY', 'PBCT',
]

# 港股通精選 (擴展到 80 隻)
HK_STOCKS = [
    # 科技/互聯網
    '0700.HK', '9988.HK', '3690.HK', '9618.HK', '1024.HK', '1810.HK',
    '6618.HK', '6626.HK', '6636.HK', '6690.HK', '6862.HK', '9688.HK',
    # 金融
    '0388.HK', '0386.HK', '0939.HK', '0941.HK', '1038.HK', '1398.HK',
    '2319.HK', '3988.HK', '0005.HK', '2388.HK', '2628.HK', '3328.HK',
    # 醫藥/健康
    '1044.HK', '1093.HK', '1177.HK', '1347.HK', '1515.HK', '1668.HK',
    '1801.HK', '1876.HK', '1929.HK', '2196.HK', '2338.HK', '3866.HK',
    # 消費
    '0001.HK', '0011.HK', '0012.HK', '0016.HK', '0017.HK', '0019.HK',
    '0083.HK', '0175.HK', '0669.HK', '1044.HK', '1171.HK', '1515.HK',
    # 工業/能源
    '1038.HK', '1049.HK', '1186.HK', '1250.HK', '1339.HK', '1792.HK',
    '2002.HK', '2238.HK', '2331.HK', '2382.HK', '2689.HK', '2899.HK',
    '3301.HK', '3800.HK', '3988.HK', '6038.HK', '6837.HK', '6969.HK',
    # 房地產
    '1109.HK', '1171.HK', '1201.HK', '1271.HK', '1500.HK', '1997.HK',
]


def get_watchlist(tier: str = 'core') -> List[str]:
    """獲取指定層級的股票清單"""
    if tier == 'core':
        return CORE_WATCHLIST.copy()
    elif tier == 'extended':
        return CORE_WATCHLIST + EXTENDED_WATCHLIST
    elif tier == 'all':
        return CORE_WATCHLIST + EXTENDED_WATCHLIST + PREP_WATCHLIST + HK_STOCKS
    else:
        return CORE_WATCHLIST.copy()


def get_hk_stocks() -> List[str]:
    """獲取港股清單"""
    return HK_STOCKS.copy()


def get_us_etfs() -> List[str]:
    """獲取美股 ETF 清單"""
    return [
        'SPY', 'QQQ', 'VOO', 'VTI', 'IWM', 'DIA',  # 大盤
        'SMH', 'VGT', 'XLK', 'XLF', 'XLE', 'XLV',  # 行業
        'JEPI', 'JEPQ', 'QYLD', 'XYLD',  # Covered Call ETF
        'VYM', 'SCHD', 'HDV',  # 股息 ETF
        'BND', 'AGG', 'TLT',  # 債券
    ]


def get_sectors() -> Dict[str, List[str]]:
    """按行業分組"""
    return {
        'US_TECH': ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'TSLA', 'AMD'],
        'US_FINANCIAL': ['JPM', 'BAC', 'GS', 'MS', 'V', 'MA'],
        'HK_TECH': ['0700.HK', '9988.HK', '3690.HK', '9618.HK', '1024.HK'],
        'ETFS': ['SPY', 'QQQ', 'SMH', 'JEPI', 'JEPQ'],
        'DIVIDEND': ['JNJ', 'PG', 'KO', 'PEP', 'WMT'],
    }


class StockScanner:
    """股票掃描器 - 擴展版"""
    
    def __init__(self, tier: str = 'core'):
        self.tier = tier
        self.watchlist = get_watchlist(tier)
    
    def scan_all(self) -> Dict:
        """掃描所有股票"""
        return {
            'core_count': len(CORE_WATCHLIST),
            'extended_count': len(EXTENDED_WATCHLIST),
            'prep_count': len(PREP_WATCHLIST),
            'hk_count': len(HK_STOCKS),
            'total': len(self.watchlist),
            'watchlist': self.watchlist,
        }
    
    def print_summary(self):
        """打印摘要"""
        print("\n" + "=" * 60)
        print("📊 TradeFlow 股票覆蓋摘要")
        print("=" * 60)
        
        s = self.scan_all()
        
        print(f"\n📈 US Stocks:")
        print(f"   核心池: {len(CORE_WATCHLIST)} 隻")
        print(f"   擴展池: {len(EXTENDED_WATCHLIST)} 隻")
        print(f"   預備池: {len(PREP_WATCHLIST)} 隻")
        
        print(f"\n📈 HK Stocks:")
        print(f"   港股通: {len(HK_STOCKS)} 隻")
        
        print(f"\n📊 ETF:")
        print(f"   美股ETF: {len(get_us_etfs())} 隻")
        
        print(f"\n💰 總覆蓋:")
        print(f"   核心池: {s['core_count']} 隻 (實時監控)")
        print(f"   擴展池: {s['core_count'] + len(EXTENDED_WATCHLIST)} 隻 (每小時)")
        print(f"   全部: {len(get_watchlist('all')) + len(HK_STOCKS)} 隻 (每日)")
        
        print("\n" + "=" * 60)


# ============ 主程序 ============

if __name__ == '__main__':
    scanner = StockScanner()
    scanner.print_summary()
    
    print("\n📋 核心池股票:")
    for i, stock in enumerate(CORE_WATCHLIST[:10], 1):
        print(f"   {i}. {stock}")
    if len(CORE_WATCHLIST) > 10:
        print(f"   ... 仲有 {len(CORE_WATCHLIST) - 10} 隻")
