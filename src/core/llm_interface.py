#!/usr/bin/env python3
"""
TradeFlow LLM 整合介面
========================

支持多種 LLM 提供者：
1. 本地 Ollama (需要安裝)
2. MiniMax (推薦 - 性價比高)
3. Qwen (淘寶)
4. OpenAI (穩定)
5. Claude (高質量)

作者：GTTD CEO
創建：2026-03-30
"""

import os
import json
from typing import Dict, Optional
from dataclasses import dataclass
import requests

# 配置
OLLAMA_HOST = os.getenv('OLLAMA_HOST', 'http://localhost:11434')
MINIMAX_API_KEY = os.getenv('MINIMAX_API_KEY', '')
MINIMAX_BASE_URL = os.getenv('MINIMAX_BASE_URL', 'https://api.minimax.chat/v1')
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')
ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY', '')
QWEN_API_KEY = os.getenv('QWEN_API_KEY', os.getenv('DASHSCOPE_API_KEY', ''))


@dataclass
class LLMResponse:
    """LLM 回應"""
    content: str
    provider: str
    success: bool
    model: str = ""
    error: str = ""


class LLMInterface:
    """
    統一 LLM 介面
    
    使用順序：
    1. Ollama (本地，省錢)
    2. Qwen (便宜)
    3. OpenAI (穩定)
    4. Claude (高質量)
    """
    
    def __init__(self):
        self.providers = []
        self.current_provider = None
        
        # 檢測可用提供者
        if self._check_ollama():
            self.providers.append('ollama')
            self.current_provider = 'ollama'
        if MINIMAX_API_KEY:
            self.providers.append('minimax')
            if not self.current_provider:
                self.current_provider = 'minimax'
        if QWEN_API_KEY:
            self.providers.append('qwen')
            if not self.current_provider:
                self.current_provider = 'qwen'
        if OPENAI_API_KEY:
            self.providers.append('openai')
            if not self.current_provider:
                self.current_provider = 'openai'
        if ANTHROPIC_API_KEY:
            self.providers.append('claude')
    
    def _check_ollama(self) -> bool:
        """檢查 Ollama 是否可用"""
        try:
            r = requests.get(f"{OLLAMA_HOST}/api/tags", timeout=2)
            return r.status_code == 200
        except:
            return False
    
    def analyze(self, prompt: str, system_prompt: str = None) -> LLMResponse:
        """分析股票"""
        
        # 嘗試每個提供者
        errors = []
        
        for provider in self.providers:
            try:
                if provider == 'ollama':
                    return self._call_ollama(prompt, system_prompt)
                elif provider == 'minimax':
                    return self._call_minimax(prompt, system_prompt)
                elif provider == 'qwen':
                    return self._call_qwen(prompt, system_prompt)
                elif provider == 'openai':
                    return self._call_openai(prompt, system_prompt)
                elif provider == 'claude':
                    return self._call_claude(prompt, system_prompt)
            except Exception as e:
                errors.append(f"{provider}: {str(e)}")
                continue
        
        # 全部失敗
        return LLMResponse(
            content=self._fallback_response(prompt),
            provider="fallback",
            success=False,
            error="; ".join(errors)
        )
    
    def _call_ollama(self, prompt: str, system_prompt: str = None) -> LLMResponse:
        """調用本地 Ollama"""
        payload = {
            "model": "llama3.2",
            "messages": [],
            "stream": False
        }
        
        if system_prompt:
            payload["messages"].append({"role": "system", "content": system_prompt})
        payload["messages"].append({"role": "user", "content": prompt})
        
        r = requests.post(
            f"{OLLAMA_HOST}/api/chat",
            json=payload,
            timeout=60
        )
        
        if r.status_code == 200:
            data = r.json()
            return LLMResponse(
                content=data['message']['content'],
                provider="ollama",
                success=True,
                model="llama3.2"
            )
        else:
            raise Exception(f"Ollama error: {r.status_code}")
    
    def _call_minimax(self, prompt: str, system_prompt: str = None) -> LLMResponse:
        """調用 MiniMax"""
        if not MINIMAX_API_KEY:
            raise Exception("No MiniMax API Key")
        
        url = f"{MINIMAX_BASE_URL}/text/chatcompletion_v2"
        headers = {
            "Authorization": f"Bearer {MINIMAX_API_KEY}",
            "Content-Type": "application/json"
        }
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        data = {
            "model": "MiniMax-Text-01",
            "messages": messages
        }
        
        r = requests.post(url, headers=headers, json=data, timeout=60)
        
        if r.status_code == 200:
            result = r.json()
            # MiniMax response format
            if 'choices' in result:
                return LLMResponse(
                    content=result['choices'][0]['message']['content'],
                    provider="minimax",
                    success=True,
                    model="MiniMax-Text-01"
                )
            elif 'output' in result:
                return LLMResponse(
                    content=result['output'],
                    provider="minimax",
                    success=True,
                    model="MiniMax-Text-01"
                )
            else:
                raise Exception(f"MiniMax unexpected response: {result}")
        else:
            raise Exception(f"MiniMax error: {r.status_code} - {r.text}")
    
    def _call_qwen(self, prompt: str, system_prompt: str = None) -> LLMResponse:
        """調用 Qwen"""
        if not QWEN_API_KEY:
            raise Exception("No Qwen API Key")
        
        url = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {QWEN_API_KEY}",
            "Content-Type": "application/json"
        }
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        data = {
            "model": "qwen-plus",
            "messages": messages
        }
        
        r = requests.post(url, headers=headers, json=data, timeout=60)
        
        if r.status_code == 200:
            result = r.json()
            return LLMResponse(
                content=result['choices'][0]['message']['content'],
                provider="qwen",
                success=True,
                model="qwen-plus"
            )
        else:
            raise Exception(f"Qwen error: {r.status_code}")
    
    def _call_openai(self, prompt: str, system_prompt: str = None) -> LLMResponse:
        """調用 OpenAI"""
        if not OPENAI_API_KEY:
            raise Exception("No OpenAI API Key")
        
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {OPENAI_API_KEY}",
            "Content-Type": "application/json"
        }
        
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        
        data = {
            "model": "gpt-4o-mini",
            "messages": messages
        }
        
        r = requests.post(url, headers=headers, json=data, timeout=60)
        
        if r.status_code == 200:
            result = r.json()
            return LLMResponse(
                content=result['choices'][0]['message']['content'],
                provider="openai",
                success=True,
                model="gpt-4o-mini"
            )
        else:
            raise Exception(f"OpenAI error: {r.status_code}")
    
    def _call_claude(self, prompt: str, system_prompt: str = None) -> LLMResponse:
        """調用 Claude"""
        if not ANTHROPIC_API_KEY:
            raise Exception("No Claude API Key")
        
        url = "https://api.anthropic.com/v1/messages"
        headers = {
            "x-api-key": ANTHROPIC_API_KEY,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json"
        }
        
        messages = []
        if system_prompt:
            messages.append({"role": "user", "content": f"System: {system_prompt}\n\n{prompt}"})
        else:
            messages.append({"role": "user", "content": prompt})
        
        data = {
            "model": "claude-3-haiku",
            "max_tokens": 1024,
            "messages": messages
        }
        
        r = requests.post(url, headers=headers, json=data, timeout=60)
        
        if r.status_code == 200:
            result = r.json()
            return LLMResponse(
                content=result['content'][0]['text'],
                provider="claude",
                success=True,
                model="claude-3-haiku"
            )
        else:
            raise Exception(f"Claude error: {r.status_code}")
    
    def _fallback_response(self, prompt: str) -> str:
        """本地 fallback 回應"""
        return f"""【本地分析】

由於所有 AI API 都暫時不可用，以下係基於規則嘅簡單分析：

{prompt[:500]}...

建議：
- 請確認網絡連接
- 或聯繫系統管理員
"""


# ============ 便捷函數 ============

def stock_analysis(symbol: str, price: float, rsi: float, macd: float, 
                  trend: str = "NEUTRAL") -> str:
    """
    股票分析
    
    Args:
        symbol: 股票代碼
        price: 現價
        rsi: RSI 值
        macd: MACD 值
        trend: 趨勢 (BULLISH/BEARISH/NEUTRAL)
    
    Returns:
        AI 分析結果
    """
    llm = LLMInterface()
    
    system_prompt = """你係一個專業的股票分析師。
回答要簡潔，1-2段為限。
主要分析技術面，適當結合市場情緒。
如果RSI低於30，表示超賣，可能是買入機會。
如果RSI高於70，表示超買，可能係賣出時機。"""
    
    prompt = f"""分析 {symbol}：
- 現價：${price:.2f}
- RSI：{rsi:.1f}
- MACD：{macd:.2f}
- 趨勢：{trend}

給出簡短嘅買入/賣出/持有建議，並解釋原因。"""
    
    result = llm.analyze(prompt, system_prompt)
    return result.content


def trade_explanation(symbol: str, action: str, reasons: list) -> str:
    """生成交易解釋"""
    llm = LLMInterface()
    
    prompt = f"""解釋以下交易決策：

股票：{symbol}
動作：{action}
原因：
{chr(10).join(['- ' + r for r in reasons])}

用普通投資者可以理解嘅方式解釋，1-2段為限。"""
    
    result = llm.analyze(prompt)
    return result.content


# ============ 主程序 ============

if __name__ == '__main__':
    print("=" * 60)
    print("🤖 TradeFlow LLM 整合測試")
    print("=" * 60)
    
    llm = LLMInterface()
    
    print(f"\n📡 可用提供者：{llm.providers}")
    print(f"🎯 當前使用：{llm.current_provider}")
    
    if llm.current_provider:
        print("\n🧪 測試分析...")
        result = stock_analysis('META', 525.0, 25.0, -2.5, 'NEUTRAL')
        print(f"\n📊 分析結果：\n{result}")
    else:
        print("\n⚠️ 沒有可用的 LLM 提供者")
        print("請設置以下環境變量之一：")
        print("  - OLLAMA_HOST (本地 Ollama)")
        print("  - QWEN_API_KEY / DASHSCOPE_API_KEY")
        print("  - OPENAI_API_KEY")
        print("  - ANTHROPIC_API_KEY")
