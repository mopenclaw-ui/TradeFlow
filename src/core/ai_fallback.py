#!/usr/bin/env python3
"""
TradeFlow AI 分析系統 - Multi-Provider Fallback
當 primary AI 失敗時自動切換到備用 AI
"""

import os
import json
import time
from typing import Dict, Optional, List
from dataclasses import dataclass
from enum import Enum

class AIProvider(Enum):
    QWEN = "qwen"
    OPENAI = "openai"
    CLAUDE = "claude"

@dataclass
class AIResponse:
    """AI 回應"""
    content: str
    provider: str
    success: bool
    error: str = None

class AIFallback:
    """
    AI 多提供者 Fallback 系統
    
    順序：Qwen → OpenAI → Claude → 本地分析
    """
    
    def __init__(self):
        self.providers = [
            AIProvider.QWEN,
            AIProvider.OPENAI,
            AIProvider.CLAUDE,
        ]
        self.current_index = 0
        
        # API Keys
        self.qwen_key = os.getenv('DASHSCOPE_API_KEY', os.getenv('OPENAI_API_KEY', ''))
        self.openai_key = os.getenv('OPENAI_API_KEY', '')
        self.claude_key = os.getenv('ANTHROPIC_API_KEY', '')
    
    def analyze(self, prompt: str, context: Dict = None) -> AIResponse:
        """
        分析股票
        
        Args:
            prompt: 分析提示
            context: 額外上下文
        
        Returns:
            AIResponse
        """
        errors = []
        
        for i, provider in enumerate(self.providers):
            try:
                if provider == AIProvider.QWEN:
                    result = self._call_qwen(prompt, context)
                elif provider == AIProvider.OPENAI:
                    result = self._call_openai(prompt, context)
                elif provider == AIProvider.CLAUDE:
                    result = self._call_claude(prompt, context)
                
                if result:
                    return AIResponse(
                        content=result,
                        provider=provider.value,
                        success=True
                    )
            except Exception as e:
                errors.append(f"{provider.value}: {str(e)}")
                continue
        
        # 全部失敗，使用本地分析
        return self._fallback_local(prompt, context, errors)
    
    def _call_qwen(self, prompt: str, context: Dict = None) -> Optional[str]:
        """調用 Qwen"""
        if not self.qwen_key:
            raise Exception("Qwen API Key 未設置")
        
        import requests
        
        url = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.qwen_key}",
            "Content-Type": "application/json"
        }
        data = {
            "model": "qwen-plus",
            "messages": [{"role": "user", "content": prompt}]
        }
        
        resp = requests.post(url, headers=headers, json=data, timeout=30)
        if resp.status_code == 200:
            return resp.json()['choices'][0]['message']['content']
        else:
            raise Exception(f"Qwen error: {resp.status_code}")
    
    def _call_openai(self, prompt: str, context: Dict = None) -> Optional[str]:
        """調用 OpenAI"""
        if not self.openai_key:
            raise Exception("OpenAI API Key 未設置")
        
        import requests
        
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.openai_key}",
            "Content-Type": "application/json"
        }
        data = {
            "model": "gpt-4o-mini",
            "messages": [{"role": "user", "content": prompt}]
        }
        
        resp = requests.post(url, headers=headers, json=data, timeout=30)
        if resp.status_code == 200:
            return resp.json()['choices'][0]['message']['content']
        else:
            raise Exception(f"OpenAI error: {resp.status_code}")
    
    def _call_claude(self, prompt: str, context: Dict = None) -> Optional[str]:
        """調用 Claude"""
        if not self.claude_key:
            raise Exception("Claude API Key 未設置")
        
        import requests
        
        url = "https://api.anthropic.com/v1/messages"
        headers = {
            "x-api-key": self.claude_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json"
        }
        data = {
            "model": "claude-3-haiku",
            "max_tokens": 1024,
            "messages": [{"role": "user", "content": prompt}]
        }
        
        resp = requests.post(url, headers=headers, json=data, timeout=30)
        if resp.status_code == 200:
            return resp.json()['content'][0]['text']
        else:
            raise Exception(f"Claude error: {resp.status_code}")
    
    def _fallback_local(self, prompt: str, context: Dict, errors: List[str]) -> AIResponse:
        """本地 fallback 分析"""
        
        # 簡單的本地分析邏輯
        local_analysis = f"【本地分析】AI API 全部失敗: {', '.join(errors[:2])}\n\n"
        
        if context:
            # 根據上下文做簡單分析
            symbol = context.get('symbol', 'UNKNOWN')
            rsi = context.get('rsi', 50)
            price = context.get('price', 0)
            
            if rsi < 30:
                local_analysis += f"{symbol}: RSI={rsi:.1f} 超賣，建議關注"
            elif rsi > 70:
                local_analysis += f"{symbol}: RSI={rsi:.1f} 超買，建議謹慎"
            else:
                local_analysis += f"{symbol}: RSI={rsi:.1f} 中性"
        
        return AIResponse(
            content=local_analysis,
            provider="local",
            success=False,
            error="; ".join(errors)
        )

# 便捷函數
def quick_analyze(symbol: str, rsi: float, macd: float, price: float) -> str:
    """快速分析"""
    ai = AIFallback()
    
    prompt = f"""分析 {symbol}:
- RSI: {rsi:.1f}
- MACD: {macd:.2f}
- 價格: ${price:.2f}

給出買入/賣出/持有建議，1-2句。"""
    
    context = {'symbol': symbol, 'rsi': rsi, 'macd': macd, 'price': price}
    result = ai.analyze(prompt, context)
    
    return result.content

if __name__ == '__main__':
    # 測試
    ai = AIFallback()
    
    print("🧪 測試 AI Fallback...")
    print(f"Qwen Key: {'✅' if ai.qwen_key else '❌'}")
    print(f"OpenAI Key: {'✅' if ai.openai_key else '❌'}")
    print(f"Claude Key: {'✅' if ai.claude_key else '❌'}")
    
    if ai.qwen_key or ai.openai_key or ai.claude_key:
        result = quick_analyze('META', 25.0, -2.5, 525.0)
        print(f"\n📊 分析結果:\n{result}")
