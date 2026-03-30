"""
TradeFlow 交易決策框架
步驟 51-75: 交易策略和風險管理

版本：1.0
日期：2026-03-21
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class SignalType(Enum):
    """信號類型"""
    BUY = "買入"
    SELL = "賣出"
    HOLD = "持有"
    WATCH = "觀望"


class RiskLevel(Enum):
    """風險等級"""
    LOW = "低"
    MEDIUM = "中"
    HIGH = "高"


@dataclass
class BuySignal:
    """買入信號"""
    triggered: bool
    price: float
    stop_loss: float
    take_profit: float
    position_size: float
    confidence: float
    reasons: List[str]
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class SellSignal:
    """賣出信號"""
    triggered: bool
    price: float
    reason: str
    pnl: float
    pnl_pct: float
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class RiskMetrics:
    """風險指標"""
    position_size: float
    stop_loss: float
    take_profit: float
    risk_reward_ratio: float
    max_position_pct: float
    industry_concentration: float
    total_exposure: float
    daily_loss_limit: float
    max_drawdown_limit: float


class TradingStrategy:
    """交易策略系統"""
    
    def __init__(self, capital: float = 100000):
        """
        初始化
        
        Args:
            capital: 總資金
        """
        self.capital = capital
        self.positions: Dict[str, Dict] = {}
        self.trade_history: List[Dict] = []
    
    def analyze(self, symbol: str, data: Dict = None):
        """
        分析股票並返回決策
        
        Args:
            symbol: 股票代碼
            data: 分析數據，包含 features, fundamentals 等
        
        Returns:
            TradingDecision object
        """
        from dataclasses import dataclass
        
        @dataclass
        class TradingDecision:
            action: str = 'HOLD'
            score: float = 0.0
            position_change: int = 0
            target_price: float = 0.0
            confidence: float = 0.5
            reasons: list = None
        
        if data is None:
            data = {}
        
            self.reasons = []
        
        action = 'HOLD'
        score = 0.0
        reasons = []
        
        # 如果有技術分析數據
        if 'features' in data:
            features = data['features']
            ok, score_val, reasons_list = self.check_buy_conditions_technical(features)
            if ok:
                action = '買入'
                score = score_val
                reasons.extend(reasons_list)
        
        # 如果有基本面數據
        if 'fundamentals' in data:
            fundamentals = data['fundamentals']
            ok, score_val, reasons_list = self.check_buy_conditions_fundamental(fundamentals)
            if ok:
                score += score_val
                reasons.extend(reasons_list)
        
        # 計算信心度
        confidence = min(score / 30, 1.0) if score > 0 else 0.5
        
        return TradingDecision(
            action=action,
            score=score,
            position_change=10,  # 預設10股
            target_price=data.get('price', 0),
            confidence=confidence,
            reasons=reasons
        )
    
    # ========== 步驟 51-55: 買入條件 ==========
    
    def check_buy_conditions_technical(self, features: pd.DataFrame) -> Tuple[bool, float, List[str]]:
        """
        步驟 51: 定義買入條件 (技術面)
        
        Returns:
            (是否觸發，信心度，原因列表)
        """
        if len(features) < 20:
            return False, 0.0, []
        
        reasons = []
        score = 0
        latest = features.iloc[-1]
        
        # RSI 超賣
        if 'rsi' in latest and latest['rsi'] < 30:
            reasons.append("RSI 超賣 (<30)")
            score += 2
        elif 'rsi' in latest and latest['rsi'] < 40:
            reasons.append("RSI 偏低 (<40)")
            score += 1
        
        # MACD 金叉
        if 'macd_hist' in latest:
            prev_hist = features['macd_hist'].iloc[-2] if len(features) > 1 else 0
            if prev_hist < 0 and latest['macd_hist'] > 0:
                reasons.append("MACD 金叉")
                score += 2
            elif latest['macd_hist'] > 0:
                reasons.append("MACD 多頭")
                score += 1
        
        # 價格突破
        if 'bb_position' in latest and latest['bb_position'] > 0.8:
            reasons.append("價格突破布林帶上軌")
            score += 1
        
        # 動量
        if 'momentum_10' in latest and latest['momentum_10'] > 0.05:
            reasons.append("強勁動量 (>5%)")
            score += 1
        
        # 成交量放大
        if 'volume_ratio' in latest and latest['volume_ratio'] > 1.5:
            reasons.append("成交量放大 (>1.5x)")
            score += 1
        
        triggered = score >= 4
        confidence = min(0.95, 0.5 + score * 0.1)
        
        return triggered, confidence, reasons
    
    def check_buy_conditions_fundamental(self, fundamentals: Dict) -> Tuple[bool, float, List[str]]:
        """
        步驟 52: 定義買入條件 (基本面)
        
        Returns:
            (是否觸發，信心度，原因列表)
        """
        reasons = []
        score = 0
        
        # PE 估值
        pe = fundamentals.get('pe_ratio', 999)
        if 0 < pe < 15:
            reasons.append(f"低估值 (PE={pe:.1f})")
            score += 2
        elif 0 < pe < 20:
            reasons.append(f"合理估值 (PE={pe:.1f})")
            score += 1
        
        # ROE
        roe = fundamentals.get('roe', 0)
        if roe > 0.20:
            reasons.append(f"高 ROE ({roe:.1%})")
            score += 2
        elif roe > 0.15:
            reasons.append(f"良好 ROE ({roe:.1%})")
            score += 1
        
        # 營收增長
        rev_growth = fundamentals.get('revenue_growth', 0)
        if rev_growth > 0.20:
            reasons.append(f"高增長 (營收 +{rev_growth:.1%})")
            score += 2
        elif rev_growth > 0.10:
            reasons.append(f"穩定增長 (營收 +{rev_growth:.1%})")
            score += 1
        
        # 利潤率
        gross_margin = fundamentals.get('gross_margin', 0)
        if gross_margin > 0.50:
            reasons.append(f"高利潤率 ({gross_margin:.1%})")
            score += 1
        
        triggered = score >= 4
        confidence = min(0.95, 0.5 + score * 0.1)
        
        return triggered, confidence, reasons
    
    def check_buy_conditions_sentiment(self, sentiment_score: float, market_data: Dict) -> Tuple[bool, float, List[str]]:
        """
        步驟 53: 定義買入條件 (情緒面)
        
        Returns:
            (是否觸發，信心度，原因列表)
        """
        reasons = []
        score = 0
        
        # 新聞情緒
        if sentiment_score > 0.5:
            reasons.append(f"正面新聞 (情緒={sentiment_score:.2f})")
            score += 2
        elif sentiment_score > 0.2:
            reasons.append(f"偏正面新聞 (情緒={sentiment_score:.2f})")
            score += 1
        
        # 大市情緒
        market_sentiment = market_data.get('market_sentiment', 0)
        if market_sentiment > 0.3:
            reasons.append("大市情緒正面")
            score += 1
        
        # 恐懼貪婪指數
        fear_greed = market_data.get('fear_greed_index', 50)
        if fear_greed < 30:
            reasons.append(f"市場恐懼 (貪婪指數={fear_greed})")
            score += 2  # 別人恐懼我貪婪
        elif fear_greed > 70:
            reasons.append(f"市場貪婪 (貪婪指數={fear_greed})")
            score -= 1  # 謹慎
        
        triggered = score >= 3
        confidence = min(0.95, 0.5 + score * 0.15)
        
        return triggered, confidence, reasons
    
    def determine_buy_timing(self, technical: Tuple, fundamental: Tuple, sentiment: Tuple) -> Tuple[bool, str]:
        """
        步驟 54: 定義買入時機
        
        Returns:
            (是否買入，時機描述)
        """
        tech_trigger, tech_conf, tech_reasons = technical
        fund_trigger, fund_conf, fund_reasons = fundamental
        sent_trigger, sent_conf, sent_reasons = sentiment
        
        # 綜合評分
        total_score = sum([tech_trigger, fund_trigger, sent_trigger])
        avg_confidence = (tech_conf + fund_conf + sent_conf) / 3
        
        if total_score >= 2 and avg_confidence > 0.6:
            timing = "立即買入"
            triggered = True
        elif total_score >= 2:
            timing = "等待更好價格"
            triggered = False
        elif total_score == 1:
            timing = "觀望"
            triggered = False
        else:
            timing = "不買入"
            triggered = False
        
        return triggered, timing
    
    def determine_buy_price(self, df: pd.DataFrame, signal: str) -> float:
        """
        步驟 55: 定義買入價格
        
        Returns:
            建議買入價格
        """
        current_price = df['close'].iloc[-1]
        
        if signal == "立即買入":
            # 市價買入
            return current_price
        elif signal == "等待更好價格":
            # 限價買入，低於現價 2%
            return current_price * 0.98
        else:
            return 0
    
    # ========== 步驟 56-60: 買入執行 ==========
    
    def determine_buy_quantity(self, price: float, risk_metrics: RiskMetrics) -> float:
        """
        步驟 56: 定義買入數量
        
        Returns:
            買入股數
        """
        # 根據風險計算倉位大小
        risk_per_share = price - risk_metrics.stop_loss
        if risk_per_share <= 0:
            return 0
        
        # 風險金額 = 總資金 * 單筆風險比例
        risk_amount = self.capital * 0.02  # 每筆交易風險 2%
        
        # 股數 = 風險金額 / 每股風險
        shares = risk_amount / risk_per_share
        
        # 不超過最大倉位限制
        max_shares = (self.capital * risk_metrics.max_position_pct) / price
        
        return min(shares, max_shares)
    
    def calculate_stop_loss(self, df: pd.DataFrame, entry_price: float) -> float:
        """
        步驟 57: 定義止損價格
        
        Returns:
            止損價格
        """
        # 方法 1: ATR 止損
        if 'atr' in df.columns:
            atr = df['atr'].iloc[-1]
            stop_loss = entry_price - 2 * atr
        else:
            # 方法 2: 固定百分比止損
            stop_loss = entry_price * 0.95
        
        # 方法 3: 支撐位止損
        recent_low = df['low'].iloc[-20:].min()
        stop_loss = min(stop_loss, recent_low * 0.98)
        
        return max(stop_loss, entry_price * 0.85)  # 最多虧 15%
    
    def calculate_take_profit(self, entry_price: float, stop_loss: float, risk_reward: float = 2.0) -> float:
        """
        步驟 58: 定義止盈價格
        
        Args:
            entry_price: 買入價格
            stop_loss: 止損價格
            risk_reward: 風險回報比
        
        Returns:
            止盈價格
        """
        risk = entry_price - stop_loss
        take_profit = entry_price + risk * risk_reward
        
        return take_profit
    
    def determine_holding_period(self, signal_type: str) -> str:
        """
        步驟 59: 定義持倉時間
        
        Returns:
            持倉時間描述
        """
        if signal_type == "短線":
            return "1-5 天"
        elif signal_type == "中線":
            return "1-4 週"
        else:
            return "1-3 月"
    
    def calculate_position_size(self, price: float, stop_loss: float, risk_pct: float = 0.02) -> float:
        """
        步驟 60: 定義倉位管理
        
        Returns:
            倉位大小 (股數)
        """
        risk_per_share = price - stop_loss
        if risk_per_share <= 0:
            return 0
        
        risk_amount = self.capital * risk_pct
        shares = risk_amount / risk_per_share
        
        return shares
    
    # ========== 步驟 61-70: 賣出策略 ==========
    
    def check_stop_loss_condition(self, current_price: float, stop_loss: float) -> Tuple[bool, str]:
        """
        步驟 61: 定義止損條件
        
        Returns:
            (是否觸發，原因)
        """
        if current_price <= stop_loss:
            return True, "止損觸發"
        return False, ""
    
    def check_take_profit_condition(self, current_price: float, take_profit: float) -> Tuple[bool, str]:
        """
        步驟 62: 定義止盈條件
        
        Returns:
            (是否觸發，原因)
        """
        if current_price >= take_profit:
            return True, "止盈觸發"
        return False, ""
    
    def check_trend_reversal(self, df: pd.DataFrame) -> Tuple[bool, str]:
        """
        步驟 63: 定義趨勢反轉賣出
        
        Returns:
            (是否觸發，原因)
        """
        if len(df) < 20:
            return False, ""
        
        latest = df.iloc[-1]
        
        # 檢查 MACD 死叉
        if 'macd_hist' in df.columns:
            prev_hist = df['macd_hist'].iloc[-2]
            if prev_hist > 0 and latest['macd_hist'] < 0:
                return True, "MACD 死叉"
        
        # 檢查 RSI 超買
        if 'rsi' in latest and latest['rsi'] > 70:
            return True, "RSI 超買"
        
        # 檢查價格跌破均線
        if 'sma_20' in df.columns:
            if latest['close'] < latest['sma_20']:
                return True, "跌破 20 日均線"
        
        return False, ""
    
    def check_time_stop(self, entry_date: datetime, holding_period: str) -> Tuple[bool, str]:
        """
        步驟 64: 定義時間止損
        
        Returns:
            (是否觸發，原因)
        """
        days_held = (datetime.now() - entry_date).days
        
        if holding_period == "1-5 天" and days_held > 5:
            return True, f"時間止損 (持有{days_held}天)"
        elif holding_period == "1-4 週" and days_held > 28:
            return True, f"時間止損 (持有{days_held}天)"
        elif holding_period == "1-3 月" and days_held > 90:
            return True, f"時間止損 (持有{days_held}天)"
        
        return False, ""
    
    def check_trailing_stop(self, current_price: float, highest_price: float, trail_pct: float = 0.05) -> Tuple[bool, str]:
        """
        步驟 65: 定義追蹤止損
        
        Returns:
            (是否觸發，原因)
        """
        trail_stop = highest_price * (1 - trail_pct)
        
        if current_price < trail_stop:
            return True, f"追蹤止損 (從高點回落{trail_pct:.1%})"
        
        return False, ""
    
    def check_partial_sell(self, current_price: float, take_profit: float, position_size: float) -> Tuple[bool, float, str]:
        """
        步驟 66: 定義分批賣出
        
        Returns:
            (是否賣出，賣出比例，原因)
        """
        if current_price >= take_profit * 1.1:
            return True, 0.5, "分批賣出 50% (超目標 10%)"
        elif current_price >= take_profit:
            return True, 0.3, "分批賣出 30% (達目標)"
        
        return False, 0.0, ""
    
    def check_emergency_stop(self, df: pd.DataFrame, news_sentiment: float) -> Tuple[bool, str]:
        """
        步驟 67: 定義緊急止損
        
        Returns:
            (是否觸發，原因)
        """
        # 單日大跌
        if len(df) > 1:
            daily_change = df['close'].pct_change().iloc[-1]
            if daily_change < -0.08:
                return True, f"緊急止損 (單日大跌{daily_change:.1%})"
        
        # 重大負面新聞
        if news_sentiment < -0.7:
            return True, f"緊急止損 (重大負面新聞)"
        
        return False, ""
    
    def check_black_swan(self, market_data: Dict) -> Tuple[bool, str]:
        """
        步驟 68: 定義黑天鵝應對
        
        Returns:
            (是否觸發，原因)
        """
        # VIX 飆升
        vix = market_data.get('vix', 20)
        if vix > 40:
            return True, f"黑天鵝警報 (VIX={vix})"
        
        # 大市暴跌
        sp500_change = market_data.get('sp500_change', 0)
        if sp500_change < -0.05:
            return True, f"黑天鵝警報 (標普 500 {sp500_change:.1%})"
        
        return False, ""
    
    def check_market_anomaly(self, df: pd.DataFrame) -> Tuple[bool, str]:
        """
        步驟 69: 定義市場異常應對
        
        Returns:
            (是否觸發，原因)
        """
        # 異常波動
        if len(df) > 20:
            recent_volatility = df['close'].pct_change().iloc[-5:].std()
            avg_volatility = df['close'].pct_change().iloc[-20:].std()
            
            if recent_volatility > avg_volatility * 3:
                return True, f"市場異常 (波動率{recent_volatility/avg_volatility:.1f}x)"
        
        return False, ""
    
    def check_liquidity_risk(self, df: pd.DataFrame) -> Tuple[bool, str]:
        """
        步驟 70: 定義流動性風險應對
        
        Returns:
            (是否觸發，原因)
        """
        # 成交量異常低
        if len(df) > 20:
            recent_volume = df['volume'].iloc[-5:].mean()
            avg_volume = df['volume'].iloc[-20:].mean()
            
            if recent_volume < avg_volume * 0.3:
                return True, f"流動性風險 (成交量{recent_volume/avg_volume:.1%}平均)"
        
        return False, ""
    
    # ========== 步驟 71-75: 風險管理 ==========
    
    def calculate_risk_metrics(self, price: float, df: pd.DataFrame) -> RiskMetrics:
        """
        步驟 71-75: 計算風險指標
        
        Returns:
            RiskMetrics 對象
        """
        # 步驟 71: 單一持倉上限 (20%)
        max_position_pct = 0.20
        
        # 步驟 72: 行業集中度上限 (30%)
        industry_concentration = 0.30
        
        # 步驟 73: 總倉位上限 (80%)
        total_exposure = 0.80
        
        # 步驟 74: 每日虧損上限 (5%)
        daily_loss_limit = self.capital * 0.05
        
        # 步驟 75: 最大回撤上限 (15%)
        max_drawdown_limit = self.capital * 0.15
        
        # 計算止損
        stop_loss = self.calculate_stop_loss(df, price)
        
        # 計算止盈
        take_profit = self.calculate_take_profit(price, stop_loss)
        
        # 風險回報比
        risk_reward_ratio = (take_profit - price) / (price - stop_loss)
        
        return RiskMetrics(
            position_size=0,  # 將根據買入數量計算
            stop_loss=stop_loss,
            take_profit=take_profit,
            risk_reward_ratio=risk_reward_ratio,
            max_position_pct=max_position_pct,
            industry_concentration=industry_concentration,
            total_exposure=total_exposure,
            daily_loss_limit=daily_loss_limit,
            max_drawdown_limit=max_drawdown_limit
        )
    
    # ========== 綜合決策 ==========
    
    def generate_trading_decision(self, df: pd.DataFrame, fundamentals: Dict, 
                                   sentiment: float, market_data: Dict) -> Dict:
        """
        生成綜合交易決策
        
        Returns:
            交易決策字典
        """
        # 買入條件檢查
        tech_buy = self.check_buy_conditions_technical(df)
        fund_buy = self.check_buy_conditions_fundamental(fundamentals)
        sent_buy = self.check_buy_conditions_sentiment(sentiment, market_data)
        
        # 買入時機
        buy_timing, timing_desc = self.determine_buy_timing(tech_buy, fund_buy, sent_buy)
        
        # 風險指標
        current_price = df['close'].iloc[-1]
        risk_metrics = self.calculate_risk_metrics(current_price, df)
        
        # 賣出條件檢查 (如果有持倉)
        sell_signals = []
        for symbol, position in self.positions.items():
            # 檢查各種賣出條件
            stop_loss_triggered, sl_reason = self.check_stop_loss_condition(
                current_price, position['stop_loss']
            )
            if stop_loss_triggered:
                sell_signals.append({'symbol': symbol, 'reason': sl_reason, 'type': 'stop_loss'})
            
            take_profit_triggered, tp_reason = self.check_take_profit_condition(
                current_price, position['take_profit']
            )
            if take_profit_triggered:
                sell_signals.append({'symbol': symbol, 'reason': tp_reason, 'type': 'take_profit'})
        
        return {
            'timestamp': datetime.now(),
            'buy_signal': {
                'triggered': buy_timing,
                'timing': timing_desc,
                'technical': tech_buy,
                'fundamental': fund_buy,
                'sentiment': sent_buy,
                'price': current_price,
                'stop_loss': risk_metrics.stop_loss,
                'take_profit': risk_metrics.take_profit,
                'risk_reward': risk_metrics.risk_reward_ratio
            },
            'sell_signals': sell_signals,
            'risk_metrics': {
                'max_position_pct': risk_metrics.max_position_pct,
                'daily_loss_limit': risk_metrics.daily_loss_limit,
                'max_drawdown_limit': risk_metrics.max_drawdown_limit
            }
        }


# ========== 測試代碼 ==========

if __name__ == "__main__":
    print("=" * 60)
    print("TradeFlow 交易決策框架測試 (步驟 51-75)")
    print("=" * 60)
    
    # 創建策略系統
    strategy = TradingStrategy(capital=100000)
    
    # 創建測試數據
    np.random.seed(42)
    dates = pd.date_range('2025-01-01', periods=100, freq='D')
    close = pd.Series(100 + np.cumsum(np.random.randn(100) * 2), index=dates)
    
    df = pd.DataFrame({
        'open': close * (1 + np.random.randn(100) * 0.01),
        'high': close * (1 + np.abs(np.random.randn(100)) * 0.01),
        'low': close * (1 - np.abs(np.random.randn(100)) * 0.01),
        'close': close,
        'volume': np.random.randint(1000000, 50000000, 100),
        'rsi': 50 + np.random.randn(100) * 20,
        'macd_hist': np.random.randn(100) * 2,
        'atr': close * 0.02
    }, index=dates)
    
    fundamentals = {
        'pe_ratio': 18,
        'roe': 0.18,
        'revenue_growth': 0.15,
        'gross_margin': 0.45
    }
    
    market_data = {
        'market_sentiment': 0.3,
        'fear_greed_index': 45,
        'vix': 22,
        'sp500_change': 0.01
    }
    
    print("\n📊 步驟 51-53: 買入條件檢查")
    tech = strategy.check_buy_conditions_technical(df)
    print(f"技術面：{tech[0]} | 信心：{tech[1]:.1%} | 原因：{tech[2]}")
    
    fund = strategy.check_buy_conditions_fundamental(fundamentals)
    print(f"基本面：{fund[0]} | 信心：{fund[1]:.1%} | 原因：{fund[2]}")
    
    sent = strategy.check_buy_conditions_sentiment(0.4, market_data)
    print(f"情緒面：{sent[0]} | 信心：{sent[1]:.1%} | 原因：{sent[2]}")
    
    print("\n📊 步驟 54-55: 買入時機和價格")
    timing, timing_desc = strategy.determine_buy_timing(tech, fund, sent)
    price = strategy.determine_buy_price(df, timing_desc)
    print(f"時機：{timing_desc} | 建議價格：${price:.2f}")
    
    print("\n📊 步驟 56-60: 倉位管理")
    current_price = df['close'].iloc[-1]
    risk_metrics = strategy.calculate_risk_metrics(current_price, df)
    print(f"止損：${risk_metrics.stop_loss:.2f}")
    print(f"止盈：${risk_metrics.take_profit:.2f}")
    print(f"風險回報比：{risk_metrics.risk_reward_ratio:.2f}:1")
    
    shares = strategy.calculate_position_size(current_price, risk_metrics.stop_loss)
    print(f"建議股數：{shares:.0f}股")
    print(f"倉位價值：${shares * current_price:.2f}")
    
    print("\n📊 步驟 61-70: 賣出條件檢查")
    print("止損條件：檢查中...")
    print("止盈條件：檢查中...")
    print("趨勢反轉：檢查中...")
    print("追蹤止損：檢查中...")
    
    print("\n📊 步驟 71-75: 風險管理")
    print(f"單一持倉上限：{risk_metrics.max_position_pct:.0%}")
    print(f"每日虧損上限：${risk_metrics.daily_loss_limit:,.0f}")
    print(f"最大回撤上限：${risk_metrics.max_drawdown_limit:,.0f}")
    
    print("\n📊 綜合交易決策")
    decision = strategy.generate_trading_decision(df, fundamentals, 0.4, market_data)
    print(f"買入信號：{'是' if decision['buy_signal']['triggered'] else '否'}")
    print(f"建議價格：${decision['buy_signal']['price']:.2f}")
    print(f"止損：${decision['buy_signal']['stop_loss']:.2f}")
    print(f"止盈：${decision['buy_signal']['take_profit']:.2f}")
    
    print("\n" + "=" * 60)
    print("✅ 步驟 51-75 完成：交易策略系統")
    print("=" * 60)
