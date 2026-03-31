#!/usr/bin/env python3
"""
TradeFlow 官方文檔管理器
=====================

集中管理所有工具的官方文檔

作者：GTTD CEO
創建：2026-03-31
"""

import os
import sys
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


DOCS_DIR = Path('/home/pveadmin/.openclaw/workspace/projects/TradeFlow/docs')
DOCS_DIR.mkdir(exist_ok=True)


@dataclass
class Doc:
    """文檔條目"""
    name: str           # 名稱 (e.g., "OpenClaw")
    command: str        # 命令 (e.g., "/openclaw")
    url: str           # 文檔 URL
    description: str   # 簡短描述
    category: str      # 分類: "ai", "trading", "system", "other"
    tags: List[str]    # 標籤


class DocManager:
    """
    文檔管理器
    ==========
    
    功能：
    - 添加文檔
    - 列出文檔
    - 搜索文檔
    - 獲取代碼片段
    """
    
    def __init__(self):
        self.docs_file = DOCS_DIR / 'docs.json'
        self.docs: List[Doc] = []
        self.load()
    
    def load(self):
        """載入文檔"""
        if self.docs_file.exists():
            with open(self.docs_file) as f:
                data = json.load(f)
                self.docs = [Doc(**d) for d in data]
        else:
            # 初始化默認文檔
            self.init_default_docs()
            self.save()
    
    def save(self):
        """保存文檔"""
        with open(self.docs_file, 'w') as f:
            json.dump([asdict(d) for d in self.docs], f, indent=2)
    
    def init_default_docs(self):
        """初始化默認文檔"""
        self.docs = [
            # AI / OpenClaw
            Doc(
                name="OpenClaw",
                command="/openclaw",
                url="https://docs.openclaw.ai",
                description="AI Agent 平台，自主運行",
                category="ai",
                tags=["openclaw", "agent", "gateway"]
            ),
            Doc(
                name="OpenClaw CLI",
                command="openclaw help",
                url="https://docs.openclaw.ai/cli",
                description="命令行工具，管理 Gateway 和 Agent",
                category="ai",
                tags=["openclaw", "cli", "command"]
            ),
            Doc(
                name="OpenClaw Skills",
                command="/skills",
                url="https://clawhub.com",
                description="Agent 技能市場",
                category="ai",
                tags=["openclaw", "skills", "marketplace"]
            ),
            
            # 富途 OpenAPI
            Doc(
                name="富途 OpenAPI",
                command="futu-api",
                url="https://openapi.futunn.com/futu-api-doc",
                description="富途量化接口，支持美股、港股、期權",
                category="trading",
                tags=["futu", "api", "trading", "options"]
            ),
            Doc(
                name="富途 OpenD",
                command="Futu OpenD",
                url="https://www.futunn.com/en/download/openAPI",
                description="富途客戶端，必須運行才能使用 API",
                category="trading",
                tags=["futu", "opend", "client"]
            ),
            Doc(
                name="富途 Python SDK",
                command="pip install futu-api",
                url="https://openapi.futunn.com/futu-api-doc/en/",
                description="Python 開發套件",
                category="trading",
                tags=["futu", "python", "sdk"]
            ),
            
            # Alpaca
            Doc(
                name="Alpaca Trading API",
                command="alpaca-trade-api",
                url="https://docs.alpaca.markets",
                description="美股經紀 API，支持股票、期權、加密貨幣",
                category="trading",
                tags=["alpaca", "api", "trading", "stocks"]
            ),
            Doc(
                name="Alpaca Data API",
                command="data.alpaca.markets",
                url="https://docs.alpaca.markets/data",
                description="實時和歷史市場數據",
                category="trading",
                tags=["alpaca", "data", "realtime"]
            ),
            
            # 股票數據
            Doc(
                name="yfinance",
                command="pip install yfinance",
                url="https://pypi.org/project/yfinance/",
                description="Yahoo Finance 數據，免費但有延遲",
                category="data",
                tags=["yfinance", "yahoo", "data", "free"]
            ),
            Doc(
                name="Finnhub",
                command="finnhub-python",
                url="https://finnhub.io/docs/api",
                description="免費層級可用，實時股票報價",
                category="data",
                tags=["finnhub", "api", "realtime"]
            ),
            
            # 開發工具
            Doc(
                name="Python",
                command="python3",
                url="https://docs.python.org/3/",
                description="Python 3.12 文檔",
                category="dev",
                tags=["python", "programming", "language"]
            ),
            Doc(
                name="Streamlit",
                command="streamlit",
                url="https://docs.streamlit.io/",
                description="Python Web 應用框架",
                category="dev",
                tags=["streamlit", "web", "dashboard"]
            ),
            Doc(
                name="Pandas",
                command="pandas",
                url="https://pandas.pydata.org/docs/",
                description="數據分析庫",
                category="dev",
                tags=["pandas", "data", "analysis"]
            ),
            
            # 其他工具
            Doc(
                name="Git",
                command="git",
                url="https://git-scm.com/docs",
                description="版本控制",
                category="dev",
                tags=["git", "version", "control"]
            ),
            Doc(
                name="GitHub",
                command="github",
                url="https://docs.github.com",
                description="代碼托管和協作平台",
                category="dev",
                tags=["github", "git", "repository"]
            ),
        ]
    
    def add(self, doc: Doc):
        """添加文檔"""
        # 檢查是否已存在
        for existing in self.docs:
            if existing.name == doc.name:
                # 更新
                self.docs.remove(existing)
                break
        
        self.docs.append(doc)
        self.save()
        return f"✅ 已添加: {doc.name}"
    
    def remove(self, name: str) -> bool:
        """刪除文檔"""
        for doc in self.docs:
            if doc.name == name:
                self.docs.remove(doc)
                self.save()
                return True
        return False
    
    def list_all(self, category: str = None) -> List[Doc]:
        """列出所有文檔"""
        if category:
            return [d for d in self.docs if d.category == category]
        return self.docs
    
    def search(self, query: str) -> List[Doc]:
        """搜索文檔"""
        query = query.lower()
        results = []
        
        for doc in self.docs:
            if (query in doc.name.lower() or
                query in doc.description.lower() or
                query in doc.command.lower() or
                any(query in tag.lower() for tag in doc.tags)):
                results.append(doc)
        
        return results
    
    def get(self, name: str) -> Optional[Doc]:
        """獲取指定文檔"""
        for doc in self.docs:
            if doc.name.lower() == name.lower():
                return doc
        return None
    
    def format_markdown(self, docs: List[Doc] = None) -> str:
        """格式化為 Markdown"""
        if docs is None:
            docs = self.docs
        
        if not docs:
            return "沒有文檔記錄"
        
        # 按分類分組
        by_category = {}
        for doc in docs:
            if doc.category not in by_category:
                by_category[doc.category] = []
            by_category[doc.category].append(doc)
        
        md = """
## 📚 TradeFlow 官方文檔

"""
        category_names = {
            'ai': '🤖 AI / OpenClaw',
            'trading': '📈 交易 API',
            'data': '💾 數據源',
            'dev': '🛠️ 開發工具',
            'other': '📦 其他'
        }
        
        for cat, cat_docs in by_category.items():
            md += f"\n### {category_names.get(cat, cat)}\n\n"
            
            for doc in cat_docs:
                md += f"""**{doc.name}**

- 命令: `{doc.command}`
- 描述: {doc.description}
- 連結: {doc.url}

"""
        
        return md
    
    def format_telegram(self, docs: List[Doc] = None) -> str:
        """格式化為 Telegram 消息"""
        if docs is None:
            docs = self.docs
        
        if not docs:
            return "沒有文檔記錄"
        
        msg = "📚 *TradeFlow 文檔*\n\n"
        
        # 按分類分組
        by_category = {}
        for doc in docs:
            if doc.category not in by_category:
                by_category[doc.category] = []
            by_category[doc.category].append(doc)
        
        for cat, cat_docs in by_category.items():
            cat_emoji = {
                'ai': '🤖',
                'trading': '📈',
                'data': '💾',
                'dev': '🛠️',
                'other': '📦'
            }.get(cat, '📦')
            
            msg += f"\n{cat_emoji} *{cat.upper()}*\n"
            
            for doc in cat_docs:
                msg += f"• {doc.name}: {doc.url}\n"
        
        return msg


def main():
    """主程序"""
    import argparse
    
    manager = DocManager()
    
    parser = argparse.ArgumentParser(description='TradeFlow 文檔管理器')
    subparsers = parser.add_subparsers(dest='command', help='命令')
    
    # list
    list_parser = subparsers.add_parser('list', help='列出所有文檔')
    list_parser.add_argument('--category', '-c', help='按分類篩選')
    list_parser.add_argument('--format', '-f', choices=['text', 'md', 'telegram'], 
                           default='text', help='輸出格式')
    
    # add
    add_parser = subparsers.add_parser('add', help='添加文檔')
    add_parser.add_argument('--name', '-n', required=True, help='名稱')
    add_parser.add_argument('--command', '-c', required=True, help='命令')
    add_parser.add_argument('--url', '-u', required=True, help='URL')
    add_parser.add_argument('--description', '-d', required=True, help='描述')
    add_parser.add_argument('--category', '-g', default='other', 
                           choices=['ai', 'trading', 'data', 'dev', 'other'],
                           help='分類')
    add_parser.add_argument('--tags', '-t', nargs='*', help='標籤')
    
    # remove
    rm_parser = subparsers.add_parser('remove', help='刪除文檔')
    rm_parser.add_argument('--name', '-n', required=True, help='名稱')
    
    # search
    search_parser = subparsers.add_parser('search', help='搜索文檔')
    search_parser.add_argument('query', help='搜索關鍵詞')
    
    # get
    get_parser = subparsers.add_parser('get', help='獲取文檔')
    get_parser.add_argument('name', help='文檔名稱')
    
    args = parser.parse_args()
    
    if args.command == 'list':
        docs = manager.list_all(args.category)
        if args.format == 'text':
            for doc in docs:
                print(f"{doc.name}: {doc.url}")
        elif args.format == 'md':
            print(manager.format_markdown(docs))
        else:
            print(manager.format_telegram(docs))
    
    elif args.command == 'add':
        doc = Doc(
            name=args.name,
            command=args.command,
            url=args.url,
            description=args.description,
            category=args.category,
            tags=args.tags or []
        )
        print(manager.add(doc))
    
    elif args.command == 'remove':
        if manager.remove(args.name):
            print(f"✅ 已刪除: {args.name}")
        else:
            print(f"❌ 找不到: {args.name}")
    
    elif args.command == 'search':
        results = manager.search(args.query)
        if results:
            print(f"找到 {len(results)} 個結果:\n")
            for doc in results:
                print(f"• {doc.name}: {doc.url}")
        else:
            print("沒有找到結果")
    
    elif args.command == 'get':
        doc = manager.get(args.name)
        if doc:
            print(f"""
📄 {doc.name}

命令: {doc.command}
描述: {doc.description}
URL: {doc.url}
分類: {doc.category}
標籤: {', '.join(doc.tags)}
""")
        else:
            print(f"❌ 找不到: {args.name}")
    
    else:
        # 預設顯示列表
        print("📚 TradeFlow 文檔列表\n")
        for doc in manager.docs:
            print(f"• {doc.name}: {doc.command}")


if __name__ == '__main__':
    main()
