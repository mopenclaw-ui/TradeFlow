#!/usr/bin/env python3
"""
TradeFlow 股票清單管理器 v3
==========================

擴大股票覆蓋範圍到 500+ 隻

作者：GTTD CEO
創建：2026-03-31
"""

from typing import List, Dict

# ============ 核心池 (50 隻) ============
# 每日實時監控：RSI + IV Rank + Sell Put

CORE_WATCHLIST = [
    # US Tech Giants (10)
    'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'TSLA', 'AMD', 'INTC', 'NFLX',
    # US Mega Cap (10)
    'V', 'MA', 'JPM', 'JNJ', 'WMT', 'PG', 'UNH', 'HD', 'DIS', 'PYPL',
    # US Growth/Cloud (10)
    'CRM', 'ADBE', 'ORCL', 'SQ', 'COIN', 'SNOW', 'DDOG', 'NET', 'UBER', 'ABNB',
    # US ETFs (10)
    'SPY', 'QQQ', 'DIA', 'IWM', 'VOO', 'VTI', 'VGT', 'VHT', 'VNQ', 'BND',
    # China/Taiwan ADR (5)
    'BABA', 'JD', 'PDD', 'BIDU', 'TSM',
    # HK Tech Giants (5)
    '0700.HK', '9988.HK', '3690.HK', '9618.HK', '1024.HK',
]

# ============ 擴展池 (200 隻) ============
# 每小時掃描：RSI + 信號

EXTENDED_WATCHLIST = [
    # US Semiconductors (20)
    'ASML', 'LRCX', 'AMAT', 'MU', 'NXPI', 'QCOM', 'TXN', 'ADI', 'MCHP', 'KLAC',
    'MPWR', 'ON', 'LIT', 'ENPH', 'SEDG', 'SMH', 'SOXX', 'FPGA', 'CDNS', 'ARM',
    
    # US Cloud/Software (30)
    'NOW', 'TEAM', 'WDAY', 'ZM', 'DOCU', 'TWLO', 'SPLK', 'OKTA', 'CRWD', 'ZS',
    'PANW', 'FTNT', 'MDB', 'APP', 'DASH', 'LYFT', 'SE', 'SNAP', 'PINS', 'SQSP',
    'ASAN', 'MRTN', 'FVRR', 'UPWK', 'GLOB', 'MDB', 'SPLK', 'HUBS', 'TWLO', 'VEEV',
    
    # US Financials (25)
    'BAC', 'GS', 'MS', 'C', 'WFC', 'AXP', 'COF', 'DFS', 'USB', 'TFC',
    'SCHW', 'BLK', 'STT', 'SPGI', 'MCO', 'AXS', 'WRB', 'AFG', 'AJG', 'MMC',
    'FIS', 'GPN', 'PYPL', 'SQ', 'COIN', 'AFRM', 'SOFI', 'UPST', 'MQ', 'ZI',
    
    # US Consumer (25)
    'COST', 'LOW', 'SBUX', 'MCD', 'NKE', 'TGT', 'ROST', 'DLTR', 'DG', 'BBY',
    'ETSY', 'EBAY', 'MAR', 'HLT', 'RCL', 'CCL', 'NCLH', 'MGM', 'WYNN', 'LVS',
    'YUM', 'CMG', 'DPZ', 'QSR', 'WEN', 'JACK', 'TAST', 'WING', 'PNRA', 'LOCO',
    
    # US Industrial/Defense (20)
    'CAT', 'BA', 'LMT', 'RTX', 'NOC', 'GD', 'HON', 'UPS', 'FDX', 'DE',
    'GE', 'MMM', 'EMR', 'ETN', 'PH', 'ROK', 'ITW', 'IR', 'XYL', 'CARR',
    
    # US Energy (15)
    'XOM', 'CVX', 'COP', 'SLB', 'EOG', 'PXD', 'MPC', 'VLO', 'PSX', 'HES',
    'HAL', 'BHGE', 'SLCA', 'FANG', 'MTDR',
    
    # US Healthcare/Biotech (25)
    'LLY', 'PFE', 'UNH', 'ABBV', 'BMY', 'MRK', 'AMGN', 'GILD', 'BIIB', 'REGN',
    'VRTX', 'MRNA', 'DXCM', 'IQV', 'IDXX', 'ISRG', 'SYK', 'MDT', 'ABT', 'ZBS',
    'HUM', 'CNC', 'CI', 'HCA', 'MOH',
    
    # US REITs/Dividend (15)
    'O', 'PLD', 'AMT', 'EQIX', 'PSA', 'SPG', 'AVB', 'EQR', 'VTR', 'WPC',
    'WY', 'DLR', 'SBAC', 'CCI', 'ARE',
    
    # China/Taiwan ADR (25)
    'NTES', 'TME', 'VIPS', 'PDD', 'BEKE', 'TAL', 'EDU', 'BILI', 'YY', 'MOMO',
    'TCEHY', 'KF', 'AMX', 'VIP', 'AZSEY', 'CHT', 'CMCL', 'ORANGE', 'NVO', 'ASR',
    'LIZI', 'MTDH', 'KC', 'HOTV', 'JT', 'BILI', 'TAL', 'EDU', 'VIP', 'CET',
]

# ============ 行業專項池 (150 隻) ============

SECTOR_WATCHLIST = {
    'semiconductors': [
        'SMH', 'SOXX', 'AMD', 'NVDA', 'INTC', 'QCOM', 'TXN', 'ASML', 'AMAT', 'LRCX',
        'MU', 'NXPI', 'ADI', 'MCHP', 'KLAC', 'MPWR', 'ON', 'LIT', 'ENPH', 'SEDG',
        'AMAT', 'TER', 'MPWR', 'LRCX', 'ASML', 'KLAC', 'SNPS', 'CDNS', 'ARM', 'MRVL',
    ],
    'cloud_ai': [
        'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'CRM', 'ADBE', 'ORCL', 'NOW', 'TEAM',
        'WDAY', 'ZM', 'DOCU', 'TWLO', 'OKTA', 'CRWD', 'ZS', 'PANW', 'FTNT', 'MDB',
        'SNOW', 'DDOG', 'NET', 'APP', 'DASH', 'UBER', 'ABNB', 'SE', 'SNAP', 'PINS',
    ],
    'fintech': [
        'V', 'MA', 'JPM', 'BAC', 'GS', 'MS', 'C', 'WFC', 'AXP', 'COF',
        'SQ', 'PYPL', 'COIN', 'FIS', 'GPN', 'AFRM', 'SOFI', 'UPST', 'MQ', 'ZI',
        'AFRM', 'NAAS', 'OCFT', 'VNET', 'BILI', 'JD', 'BIDU', 'TCEHY', 'ALP', 'CURR',
    ],
    'ev_cleanenergy': [
        'TSLA', 'RIVN', 'LCID', 'F', 'GM', 'TM', 'HMC', 'RACE', 'NIO', 'XPEV',
        'ENPH', 'SEDG', 'FSLR', 'RUN', 'SPWR', 'MAXN', 'CLNE', 'GEVO', 'BE', 'ENLC',
        'AMLP', 'SM', 'CTRA', 'OVV', 'MTDR', 'SM', 'PNR', 'NFE', 'LNG', 'WMB',
    ],
    'dividend_aristocrats': [
        'KO', 'PEP', 'PG', 'JPM', 'WMT', 'MCD', 'HD', 'CAT', 'MMM', 'IBM',
        'ABT', 'JNJ', 'KMB', 'CL', 'TGT', 'LOW', 'EMR', 'ITW', 'ED', 'MCD',
        'NEE', 'DUK', 'SO', 'D', 'AEP', 'EXC', 'XEL', 'PEG', 'ES', 'EIX',
    ],
    'reits': [
        'O', 'PLD', 'AMT', 'EQIX', 'PSA', 'SPG', 'AVB', 'EQR', 'VTR', 'WPC',
        'WY', 'DLR', 'SBAC', 'CCI', 'ARE', 'IRM', 'MAA', 'UDR', 'EXR', 'SBRA',
        'WELL', 'HCN', 'VTR', 'ELS', 'OHI', 'SABR', 'INVH', 'AMH', 'EQH', 'ALLY',
    ],
    'precious_metals': [
        'GOLD', 'NEM', 'AEM', 'KGC', 'AU', 'FNV', 'WPM', 'SSRM', 'GOLD', 'MUX',
        'KLDX', 'HL', 'IAG', 'EGO', 'BTG', 'SA', 'NG', 'PLG', 'SBSW', 'ASEKY',
    ],
    'oil_gas': [
        'XOM', 'CVX', 'COP', 'SLB', 'EOG', 'PXD', 'MPC', 'VLO', 'PSX', 'HES',
        'HAL', 'BHGE', 'SLCA', 'FANG', 'MTDR', 'OVV', 'SM', 'CRC', 'CHRD', 'CTRA',
        'MRO', 'APA', 'HFC', 'PSX', 'VLO', 'AND', 'REX', 'PNR', 'NGS', 'CHX',
    ],
    'small_cap_growth': [
        'RIVN', 'LCID', 'PLTR', 'RCKT', 'BILL', 'DUOL', 'GFS', 'HIMS', 'OLE', 'PAGS',
        'RBLX', 'SAB', 'SFIX', 'SMAR', 'PATH', 'PCTY', 'RUM', 'SST', 'TTCF', 'UK',
    ],
}

# ============ 港股通完整池 (150 隻) ============

HK_STOCKS = {
    'tech_internet': [
        '0700.HK', '9988.HK', '3690.HK', '9618.HK', '1024.HK', '6618.HK', '6626.HK',
        '6636.HK', '6690.HK', '1810.HK', '2010.HK', '0241.HK', '6669.HK', '2611.HK',
        '0631.HK', '6042.HK', '9678.HK', '8083.HK', '8030.HK', '8112.HK', '8095.HK',
        '8132.HK', '8088.HK', '8040.HK', '8060.HK', '8028.HK', '8017.HK', '8072.HK',
        '8022.HK', '8067.HK', '8000.HK', '8001.HK', '8002.HK', '8003.HK', '8005.HK',
    ],
    'financials': [
        '0388.HK', '0939.HK', '0941.HK', '1398.HK', '3988.HK', '0005.HK', '2388.HK',
        '2628.HK', '3328.HK', '2319.HK', '1929.HK', '1159.HK', '1288.HK', '3969.HK',
        '6989.HK', '1659.HK', '6886.HK', '2600.HK', '2329.HK', '6033.HK', '6060.HK',
        '6837.HK', '3698.HK', '0688.HK', '6036.HK', '6066.HK', '6169.HK', '6099.HK',
        '6108.HK', '6117.HK', '6127.HK', '6133.HK', '6155.HK', '6182.HK', '6185.HK',
    ],
    'healthcare': [
        '1177.HK', '1093.HK', '1515.HK', '1876.HK', '2196.HK', '3866.HK', '2338.HK',
        '1801.HK', '1548.HK', '3759.HK', '2648.HK', '3692.HK', '9958.HK', '6088.HK',
        '1672.HK', '6660.HK', '2359.HK', '1855.HK', '6098.HK', '3660.HK', '6618.HK',
        '6060.HK', '6186.HK', '6670.HK', '6638.HK', '6692.HK', '6683.HK', '6679.HK',
        '6652.HK', '6677.HK', '6686.HK', '6698.HK', '6611.HK', '6680.HK', '6626.HK',
    ],
    'consumer': [
        '1044.HK', '0669.HK', '0012.HK', '0016.HK', '0017.HK', '0019.HK', '0001.HK',
        '0011.HK', '0083.HK', '0175.HK', '0820.HK', '0688.HK', '1109.HK', '1031.HK',
        '1193.HK', '1224.HK', '1234.HK', '1988.HK', '2282.HK', '6117.HK', '9988.HK',
        '0700.HK', '3690.HK', '0626.HK', '0659.HK', '0694.HK', '0656.HK', '0619.HK',
        '0682.HK', '0672.HK', '0698.HK', '0696.HK', '0693.HK', '0691.HK', '0689.HK',
    ],
    'real_estate': [
        '1109.HK', '1638.HK', '0688.HK', '1997.HK', '0823.HK', '0016.HK', '0004.HK',
        '2378.HK', '0960.HK', '1918.HK', '3322.HK', '6830.HK', '0788.HK', '1038.HK',
        '3127.HK', '3836.HK', '5632.HK', '6600.HK', '6818.HK', '7510.HK', '0881.HK',
        '1109.HK', '2319.HK', '2378.HK', '3308.HK', '3900.HK', '3919.HK', '2628.HK',
        '3322.HK', '6820.HK', '8802.HK', '9602.HK', '9618.HK', '9688.HK', '9698.HK',
    ],
    'industrials': [
        '0006.HK', '0019.HK', '0051.HK', '0267.HK', '0318.HK', '0369.HK', '0636.HK',
        '0659.HK', '1040.HK', '1141.HK', '1249.HK', '1308.HK', '1448.HK', '1508.HK',
        '1686.HK', '1766.HK', '1788.HK', '1908.HK', '2020.HK', '2177.HK', '2638.HK',
        '0798.HK', '0803.HK', '0806.HK', '0810.HK', '0823.HK', '0831.HK', '0853.HK',
        '0861.HK', '0871.HK', '0892.HK', '0912.HK', '0928.HK', '0959.HK', '0978.HK',
    ],
}

# ============ 統一接口 ============

def get_all_stocks() -> List[str]:
    """獲取所有股票"""
    all_stocks = []
    all_stocks.extend(CORE_WATCHLIST)
    all_stocks.extend(EXTENDED_WATCHLIST)
    for sector_stocks in SECTOR_WATCHLIST.values():
        all_stocks.extend(sector_stocks)
    for hk_stocks in HK_STOCKS.values():
        all_stocks.extend(hk_stocks)
    return list(set(all_stocks))

def get_stocks_by_tier(tier: str) -> List[str]:
    """按層級獲取股票"""
    if tier == 'core':
        return CORE_WATCHLIST
    elif tier == 'extended':
        return EXTENDED_WATCHLIST
    elif tier == 'sector':
        all_sector = []
        for sector_stocks in SECTOR_WATCHLIST.values():
            all_sector.extend(sector_stocks)
        return list(set(all_sector))
    elif tier == 'hk':
        all_hk = []
        for hk_stocks in HK_STOCKS.values():
            all_hk.extend(hk_stocks)
        return list(set(all_hk))
    else:
        return get_all_stocks()

def get_stocks_by_sector(sector: str) -> List[str]:
    """獲取指定行業的股票"""
    return SECTOR_WATCHLIST.get(sector, [])

def get_hk_stocks(category: str = None) -> List[str]:
    """獲取港股"""
    if category:
        return HK_STOCKS.get(category, [])
    else:
        all_hk = []
        for hk_stocks in HK_STOCKS.values():
            all_hk.extend(hk_stocks)
        return list(set(all_hk))

def get_stats() -> Dict:
    """獲取覆蓋統計"""
    all_us = get_stocks_by_tier('core') + get_stocks_by_tier('extended')
    all_sector = get_stocks_by_tier('sector')
    all_hk = get_stocks_by_tier('hk')
    all_stocks = get_all_stocks()
    
    return {
        'core': len(CORE_WATCHLIST),
        'extended': len(EXTENDED_WATCHLIST),
        'sectors': len(all_sector),
        'hk_total': len(all_hk),
        'us_total': len(set(all_us)),
        'grand_total': len(all_stocks),
    }


if __name__ == '__main__':
    stats = get_stats()
    
    print("""
============================================================
📊 TradeFlow 股票覆蓋統計 v3
============================================================
""")
    print(f"核心池 (實時監控):  {stats['core']} 隻")
    print(f"擴展池 (每小時):    {stats['extended']} 隻")
    print(f"行業專項池:         {stats['sectors']} 隻")
    print(f"港股:               {stats['hk_total']} 隻")
    print(f"-------------------")
    print(f"美股合計:           {stats['us_total']} 隻")
    print(f"總覆蓋:             {stats['grand_total']} 隻")
    print("============================================================")
    
    print("\n📋 行業專項池:")
    for sector, stocks in SECTOR_WATCHLIST.items():
        print(f"  {sector}: {len(stocks)} 隻")
    
    print("\n📋 港股分類:")
    for cat, stocks in HK_STOCKS.items():
        print(f"  {cat}: {len(stocks)} 隻")
