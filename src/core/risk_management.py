#!/usr/bin/env python3
"""
TradeFlow 智能風險管理系統
==========================

核心功能：
1. 倉位風險計算
2. 止損建議
3. 倉位大小計算
4. 風險預警

作者：GTTD CEO
創建：2026-03-31
"""

import os
import sys
from dataclasses import dataclass
from typing import Optional, Dict, List
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv('/home/pveadmin/.openclaw/workspace/projects/TradeFlow/.env')


@dataclass
class Position:
    """倉位"""
    symbol: str
    quantity: int
    avg_cost: float
    current_price: float
    stop_loss_pct: float = 0.05  # 默認 5% 止損
    
    @property
    def market_value(self) -> float:
        return self.quantity * self.current_price
    
    @property
    def cost_basis(self) -> float:
        return self.quantity * self.avg_cost
    
    @property
    def unrealized_pnl(self) -> float:
        return self.market_value - self.cost_basis
    
    @property
    def unrealized_pnl_pct(self) -> float:
        if self.cost_basis == 0:
            return 0
        return (self.unrealized_pnl / self.cost_basis) * 100
    
    @property
    def stop_loss_price(self) -> float:
        return self.avg_cost * (1 - self.stop_loss_pct)


@dataclass
class SellPutPosition:
    """Sell Put 倉位"""
    symbol: str
    strike: float
    premium: float
    quantity: int = 1  # 合約數
    days_to_expiry: int = 30
    current_stock_price: float = 0
    
    @property
    def margin_required(self) -> float:
        """所需保證金"""
        return self.strike * self.quantity * 100
    
    @property
    def max_loss(self) -> float:
        """最大虧損（如果被行權）"""
        return self.margin_required - (self.premium * self.quantity * 100)
    
    @property
    def potential_return(self) -> float:
        """潛在回報"""
        return (self.premium * self.quantity * 100) / self.margin_required * 100
    
    @property
    def risk_reward_ratio(self) -> float:
        """風險回報比"""
        if self.max_loss == 0:
            return 0
        return abs(self.potential_return / self.max_loss)
    
    @property
    def assignment_probability(self) -> float:
        """被行權概率（估算）"""
        if self.current_stock_price == 0:
            return 50  # 默認 50%
        
        # 簡化估算：低於 Strike 的幅度越大，被行權概率越高
        if self.current_stock_price < self.strike:
            distance = (self.strike - self.current_stock_price) / self.strike
            return min(95, 50 + distance * 50)
        else:
            distance = (self.current_stock_price - self.strike) / self.strike
            return max(5, 50 - distance * 50)


class RiskCalculator:
    """
    風險計算器
    ==========
    
    計算：
    - 倉位風險
    - 止損價位
    - 倉位大小
    - 組合風險
    """
    
    def __init__(self, portfolio_value: float = 100000):
        self.portfolio_value = portfolio_value
        self.max_position_risk = 0.02  # 每筆最多虧 2%
        self.max_portfolio_risk = 0.10  # 組合最多虧 10%
        self.positions: List[Position] = []
        self.sell_put_positions: List[SellPutPosition] = []
    
    def calculate_position_size(self, price: float, stop_loss_pct: float = 0.05,
                              risk_amount: float = None) -> int:
        """
        計算倉位大小
        
        Args:
            price: 股票價格
            stop_loss_pct: 止損百分比
            risk_amount: 願意虧損的金額（預設為 portfolio * max_position_risk）
        
        Returns:
            可買入的股數
        """
        if risk_amount is None:
            risk_amount = self.portfolio_value * self.max_position_risk
        
        # 每股風險
        risk_per_share = price * stop_loss_pct
        
        # 倉位大小
        shares = int(risk_amount / risk_per_share)
        
        return shares
    
    def calculate_stop_loss(self, entry_price: float, 
                           stop_loss_pct: float = 0.05) -> float:
        """計算止損價"""
        return entry_price * (1 - stop_loss_pct)
    
    def calculate_risk_metrics(self, position: Position) -> Dict:
        """計算倉位風險指標"""
        return {
            'symbol': position.symbol,
            'market_value': position.market_value,
            'unrealized_pnl': position.unrealized_pnl,
            'unrealized_pnl_pct': position.unrealized_pnl_pct,
            'position_weight': position.market_value / self.portfolio_value * 100,
            'stop_loss_price': position.stop_loss_price,
            'distance_to_stop': (position.current_price - position.stop_loss_price) / position.current_price * 100,
            'risk_amount': position.market_value * position.stop_loss_pct,
            'risk_rating': self._rate_risk(position)
        }
    
    def _rate_risk(self, position: Position) -> str:
        """評估風險等級"""
        weight = position.market_value / self.portfolio_value * 100
        
        if position.unrealized_pnl_pct < -10:
            return "🔴 嚴重虧損"
        elif position.unrealized_pnl_pct < -5:
            return "🟠 大幅虧損"
        elif weight > 20:
            return "🟡 倉位過重"
        else:
            return "🟢 正常"
    
    def calculate_portfolio_risk(self) -> Dict:
        """計算組合風險"""
        total_market_value = sum(p.market_value for p in self.positions)
        total_unrealized_pnl = sum(p.unrealized_pnl for p in self.positions)
        
        # Sell Put 風險
        sell_put_margin = sum(p.margin_required for p in self.sell_put_positions)
        sell_put_potential_loss = sum(p.max_loss for p in self.sell_put_positions)
        
        return {
            'total_market_value': total_market_value,
            'total_unrealized_pnl': total_unrealized_pnl,
            'unrealized_pnl_pct': (total_unrealized_pnl / self.portfolio_value) * 100 if self.portfolio_value > 0 else 0,
            'cash_available': self.portfolio_value - total_market_value,
            'sell_put_margin_used': sell_put_margin,
            'sell_put_potential_loss': sell_put_potential_loss,
            'total_risk_exposure': total_market_value + sell_put_margin,
            'risk_rating': self._rate_portfolio_risk(total_unrealized_pnl, sell_put_potential_loss)
        }
    
    def _rate_portfolio_risk(self, unrealized_pnl: float, 
                            sell_put_loss: float) -> str:
        """評估組合風險"""
        total_loss = abs(unrealized_pnl) + sell_put_loss
        risk_pct = total_loss / self.portfolio_value * 100
        
        if risk_pct > 15:
            return "🔴 極高風險"
        elif risk_pct > 10:
            return "🟠 高風險"
        elif risk_pct > 5:
            return "🟡 中等風險"
        else:
            return "🟢 低風險"
    
    def get_alerts(self) -> List[Dict]:
        """生成風險預警"""
        alerts = []
        
        # 倉位預警
        for position in self.positions:
            metrics = self.calculate_risk_metrics(position)
            
            # 虧損預警
            if metrics['unrealized_pnl_pct'] < -8:
                alerts.append({
                    'type': 'stop_loss',
                    'symbol': position.symbol,
                    'message': f"🚨 {position.symbol} 虧損 {metrics['unrealized_pnl_pct']:.1f}%，建議考慮止損",
                    'priority': 'high'
                })
            elif metrics['distance_to_stop'] < 3:
                alerts.append({
                    'type': 'near_stop',
                    'symbol': position.symbol,
                    'message': f"⚠️ {position.symbol} 接近止損價 ${metrics['stop_loss_price']:.2f}",
                    'priority': 'medium'
                })
            
            # 倉位過重
            if metrics['position_weight'] > 25:
                alerts.append({
                    'type': 'overweight',
                    'symbol': position.symbol,
                    'message': f"⚠️ {position.symbol} 倉位佔 {metrics['position_weight']:.1f}%，建議減持",
                    'priority': 'medium'
                })
        
        # Sell Put 預警
        for put in self.sell_put_positions:
            prob = put.assignment_probability
            if prob > 70:
                alerts.append({
                    'type': 'high_assignment_risk',
                    'symbol': put.symbol,
                    'message': f"🚨 {put.symbol} Sell Put 被行權概率 {prob:.0f}%",
                    'priority': 'high'
                })
        
        return alerts


class SellPutScanner:
    """
    Sell Put 智能掃描器（帶風險管理）
    """
    
    def __init__(self, portfolio_value: float = 100000):
        self.risk_calc = RiskCalculator(portfolio_value)
        self.min_premium = 0.5  # 最低 Premium
        self.min_monthly_return = 1.0  # 最低月回報 1%
        self.max_margin_pct = 10  # 最大使用保證金 10%
    
    def evaluate_sell_put(self, symbol: str, strike: float, 
                         premium: float, current_price: float,
                         days_to_expiry: int = 30) -> Dict:
        """
        評估 Sell Put 機會
        
        Returns:
            dict: 評估結果和建議
        """
        put = SellPutPosition(
            symbol=symbol,
            strike=strike,
            premium=premium,
            quantity=1,
            days_to_expiry=days_to_expiry,
            current_stock_price=current_price
        )
        
        # 基本評估
        monthly_return = put.potential_return * (30 / days_to_expiry) if days_to_expiry > 0 else 0
        
        # 風險評估
        risk_assessment = self._assess_risk(put)
        
        # 建議
        if risk_assessment['score'] >= 80:
            recommendation = "💵 強烈建議"
        elif risk_assessment['score'] >= 60:
            recommendation = "✅ 可以考慮"
        elif risk_assessment['score'] >= 40:
            recommendation = "⚠️ 謹慎考慮"
        else:
            recommendation = "❌ 不建議"
        
        return {
            'symbol': symbol,
            'strike': strike,
            'premium': premium,
            'current_price': current_price,
            'margin_required': put.margin_required,
            'potential_return': put.potential_return,
            'monthly_return': monthly_return,
            'assignment_probability': put.assignment_probability,
            'risk_score': risk_assessment['score'],
            'risk_factors': risk_assessment['factors'],
            'recommendation': recommendation
        }
    
    def _assess_risk(self, put: SellPutPosition) -> Dict:
        """評估風險"""
        score = 50  # 基礎分
        factors = []
        
        # 月回報評估
        monthly_return = put.potential_return * (30 / put.days_to_expiry) if put.days_to_expiry > 0 else 0
        if monthly_return >= 2:
            score += 20
            factors.append(f"月回報 {monthly_return:.1f}% 高")
        elif monthly_return >= 1:
            score += 10
            factors.append(f"月回報 {monthly_return:.1f}% 中")
        else:
            score -= 10
            factors.append(f"月回報 {monthly_return:.1f}% 低")
        
        # 被行權概率
        prob = put.assignment_probability
        if prob <= 30:
            score += 20
            factors.append(f"被行權概率 {prob:.0f}% 低")
        elif prob <= 50:
            score += 10
            factors.append(f"被行權概率 {prob:.0f}% 中")
        else:
            score -= 15
            factors.append(f"被行權概率 {prob:.0f}% 高")
        
        # 風險回報比
        if put.risk_reward_ratio >= 0.3:
            score += 10
            factors.append(f"風險回報比 {put.risk_reward_ratio:.2f} 合理")
        
        return {
            'score': max(0, min(100, score)),
            'factors': factors
        }


def main():
    """主程序"""
    print("""
============================================================
📊 TradeFlow 智能風險管理系統
============================================================
""")
    
    # 創建風險計算器
    calc = RiskCalculator(portfolio_value=100000)
    
    # 添加測試倉位
    calc.positions.append(Position(
        symbol='AAPL',
        quantity=100,
        avg_cost=250,
        current_price=240,
        stop_loss_pct=0.05
    ))
    
    calc.positions.append(Position(
        symbol='NVDA',
        quantity=50,
        avg_cost=180,
        current_price=165,
        stop_loss_pct=0.07
    ))
    
    # 添加 Sell Put
    calc.sell_put_positions.append(SellPutPosition(
        symbol='MSFT',
        strike=350,
        premium=5.00,
        quantity=1,
        days_to_expiry=30,
        current_stock_price=360
    ))
    
    # 計算風險
    print("\n📊 倉位風險:")
    for position in calc.positions:
        metrics = calc.calculate_risk_metrics(position)
        print(f"\n  {position.symbol}:")
        print(f"    市場價值: ${metrics['market_value']:,.2f}")
        print(f"    未實現盈虧: ${metrics['unrealized_pnl']:,.2f} ({metrics['unrealized_pnl_pct']:+.1f}%)")
        print(f"    止損價: ${metrics['stop_loss_price']:.2f}")
        print(f"    風險評級: {metrics['risk_rating']}")
    
    print("\n" + "=" * 60)
    print("\n📊 組合風險:")
    portfolio_risk = calc.calculate_portfolio_risk()
    print(f"  總市場價值: ${portfolio_risk['total_market_value']:,.2f}")
    print(f"  總未實現盈虧: ${portfolio_risk['total_unrealized_pnl']:,.2f}")
    print(f"  可用現金: ${portfolio_risk['cash_available']:,.2f}")
    print(f"  Sell Put 保證金: ${portfolio_risk['sell_put_margin_used']:,.2f}")
    print(f"  風險評級: {portfolio_risk['risk_rating']}")
    
    print("\n" + "=" * 60)
    print("\n🚨 風險預警:")
    alerts = calc.get_alerts()
    if alerts:
        for alert in alerts:
            print(f"  [{alert['priority'].upper()}] {alert['message']}")
    else:
        print("  沒有預警")
    
    # Sell Put 評估
    print("\n" + "=" * 60)
    print("\n💵 Sell Put 評估:")
    scanner = SellPutScanner()
    
    result = scanner.evaluate_sell_put(
        symbol='AAPL',
        strike=234,
        premium=4.50,
        current_price=246,
        days_to_expiry=30
    )
    
    print(f"\n  {result['symbol']}:")
    print(f"    Strike: ${result['strike']:.2f}")
    print(f"    Premium: ${result['premium']:.2f}")
    print(f"    月回報: {result['monthly_return']:.2f}%")
    print(f"    被行權概率: {result['assignment_probability']:.0f}%")
    print(f"    風險評分: {result['risk_score']}/100")
    print(f"    建議: {result['recommendation']}")
    
    print("\n============================================================")


if __name__ == '__main__':
    main()
