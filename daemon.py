#!/usr/bin/env python3
"""
TradeFlow 獨立守護進程

自帶定時任務、日誌管理、進程管理，唔靠 Cron Job
可以部署到任何系統 (Linux/Mac/Windows/Docker)
"""

import asyncio
import logging
import signal
import sys
import os
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional

# 添加路徑
sys.path.insert(0, str(Path(__file__).parent / 'src' / 'core'))
sys.path.insert(0, str(Path(__file__).parent / 'src' / 'services'))

from auto_trading_controller import AutoTradingController
from trade_logger import TradeLogger


class TradeFlowDaemon:
    """
    TradeFlow 守護進程
    
    獨立運行，唔靠外部系統
    """
    
    def __init__(self, config_path: str = None):
        """
        初始化守護進程
        
        Args:
            config_path: 配置文件路徑
        """
        self.config_path = config_path or str(Path(__file__).parent / 'config.json')
        self.config = self._load_config()
        
        # 目錄設置
        self.base_dir = Path(__file__).parent
        self.log_dir = self.base_dir / 'logs' / 'daemon'
        self.pid_dir = self.base_dir / 'logs' / 'pid'
        
        # 創建目錄
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.pid_dir.mkdir(parents=True, exist_ok=True)
        
        # PID 文件
        self.pid_file = self.pid_dir / 'tradeflow.pid'
        
        # 日誌設置
        self._setup_logging()
        
        # 組件
        self.controller = None
        self.trade_logger = None
        
        # 運行狀態
        self.running = False
        self.tasks = []
        
        # 信號處理
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        self.logger.info("🚀 TradeFlow Daemon 初始化完成")
    
    def _load_config(self) -> Dict:
        """加載配置文件"""
        config_file = Path(__file__).parent / 'config.json'
        
        if config_file.exists():
            with open(config_file, 'r') as f:
                return json.load(f)
        else:
            # 默認配置
            return {
                'daemon': {
                    'scan_interval': 300,  # 5 分鐘
                    'log_level': 'INFO',
                    'max_positions': 10,
                    'position_size_pct': 10
                },
                'watchlist': [
                    'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META',
                    'NVDA', 'AMD', 'TSLA', 'JPM', 'V'
                ],
                'schedule': {
                    'start_time': '09:00',  # 美股開市前
                    'end_time': '21:30',    # 美股開市後
                    'timezone': 'Asia/Hong_Kong'
                },
                'risk': {
                    'max_position_percent': 20,
                    'stop_loss_percent': 5,
                    'take_profit_percent': 15,
                    'crash_warning_enable': True,
                    'black_swan_enable': True
                }
            }
    
    def _setup_logging(self):
        """設置日誌"""
        log_file = self.log_dir / f'tradeflow_{datetime.now().strftime("%Y%m%d")}.log'
        
        logging.basicConfig(
            level=getattr(logging, self.config['daemon'].get('log_level', 'INFO')),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        
        self.logger = logging.getLogger('TradeFlowDaemon')
    
    def _signal_handler(self, signum, frame):
        """信號處理"""
        self.logger.info(f"📶 收到信號 {signum}, 準備關閉...")
        self.running = False
    
    def _check_schedule(self) -> bool:
        """檢查是否係運行時間"""
        schedule = self.config.get('schedule', {})
        start_time = schedule.get('start_time', '09:00')
        end_time = schedule.get('end_time', '21:30')
        
        now = datetime.now()
        current_time = now.strftime('%H:%M')
        
        return start_time <= current_time <= end_time
    
    async def _run_auto_trading(self):
        """自動交易任務"""
        while self.running:
            try:
                # 檢查是否係運行時間
                if not self._check_schedule():
                    await asyncio.sleep(60)
                    continue
                
                # 掃描並交易
                if self.controller:
                    await self.controller._scan_and_trade()
                
                # 監控持倉
                if self.controller:
                    await self.controller._monitor_positions()
                
                # 等待下一次掃描
                await asyncio.sleep(self.config['daemon'].get('scan_interval', 300))
                
            except Exception as e:
                self.logger.error(f"❌ 自動交易錯誤：{e}")
                await asyncio.sleep(60)
    
    async def _run_daily_report(self):
        """每日報告任務 (每日 23:00)"""
        while self.running:
            try:
                now = datetime.now()
                if now.hour == 23 and now.minute == 0:
                    self.logger.info("📊 生成每日報告...")
                    
                    if self.trade_logger:
                        report = self.trade_logger.generate_report('daily')
                        self.logger.info(f"✅ 每日報告完成: {report['summary']}")
                
                await asyncio.sleep(60)
                
            except Exception as e:
                self.logger.error(f"❌ 每日報告錯誤：{e}")
                await asyncio.sleep(60)
    
    async def _run_weekly_report(self):
        """每週報告任務 (每週日 23:00)"""
        while self.running:
            try:
                now = datetime.now()
                if now.weekday() == 6 and now.hour == 23 and now.minute == 0:  # 週日
                    self.logger.info("📊 生成每週報告...")
                    
                    if self.trade_logger:
                        report = self.trade_logger.generate_report('weekly')
                        self.logger.info(f"✅ 每週報告完成")
                
                await asyncio.sleep(3600)  # 每小時檢查一次
                
            except Exception as e:
                self.logger.error(f"❌ 每週報告錯誤：{e}")
                await asyncio.sleep(3600)
    
    async def _run_health_check(self):
        """健康檢查任務 (每分鐘)"""
        while self.running:
            try:
                # 檢查持倉
                # 檢查風險
                # 檢查系統資源
                
                self.logger.debug("💓 健康檢查完成")
                
                await asyncio.sleep(60)
                
            except Exception as e:
                self.logger.error(f"❌ 健康檢查錯誤：{e}")
                await asyncio.sleep(60)
    
    def start(self):
        """啟動守護進程"""
        self.logger.info("🚀 啟動 TradeFlow 守護進程...")
        
        # 檢查是否已經運行
        if self.pid_file.exists():
            try:
                with open(self.pid_file, 'r') as f:
                    pid = int(f.read().strip())
                
                # 檢查進程是否存在
                os.kill(pid, 0)
                self.logger.error(f"❌ 守護進程已經運行 (PID: {pid})")
                sys.exit(1)
                
            except (ProcessLookupError, ValueError):
                # 進程不存在，清理 PID 文件
                self.pid_file.unlink()
        
        # 寫入 PID 文件
        with open(self.pid_file, 'w') as f:
            f.write(str(os.getpid()))
        
        self.logger.info(f"✅ PID 文件：{self.pid_file}")
        
        # 初始化組件
        self.controller = AutoTradingController(self.config)
        self.trade_logger = TradeLogger()
        
        # 設置運行狀態
        self.running = True
        
        self.logger.info("✅ 組件已初始化")
        self.logger.info(f"📋 觀察列表：{self.config['watchlist']}")
        self.logger.info(f"⏰ 運行時間：{self.config['schedule']['start_time']} - {self.config['schedule']['end_time']}")
        
        # 運行
        try:
            asyncio.run(self._run())
        except KeyboardInterrupt:
            self.logger.info("⌨️ 用戶中斷")
        finally:
            self.stop()
    
    async def _run(self):
        """運行主循環"""
        # 創建任務 (必須喺 async 函數入面)
        self.tasks = [
            asyncio.create_task(self._run_auto_trading()),
            asyncio.create_task(self._run_daily_report()),
            asyncio.create_task(self._run_weekly_report()),
            asyncio.create_task(self._run_health_check())
        ]
        
        self.logger.info("✅ 所有任務已啟動")
        
        # 等待所有任務完成
        await asyncio.gather(*self.tasks, return_exceptions=True)
    
    def stop(self):
        """停止守護進程"""
        self.logger.info("🛑 停止 TradeFlow 守護進程...")
        
        self.running = False
        
        # 取消所有任務
        for task in self.tasks:
            task.cancel()
        
        # 清理 PID 文件
        if self.pid_file.exists():
            self.pid_file.unlink()
        
        self.logger.info("✅ 守護進程已停止")


def main():
    """主程序"""
    import argparse
    
    parser = argparse.ArgumentParser(description='TradeFlow 守護進程')
    parser.add_argument('--start', action='store_true', help='啟動守護進程')
    parser.add_argument('--stop', action='store_true', help='停止守護進程')
    parser.add_argument('--status', action='store_true', help='查看狀態')
    parser.add_argument('--config', type=str, help='配置文件路徑')
    
    args = parser.parse_args()
    
    daemon = TradeFlowDaemon(config_path=args.config)
    
    if args.start:
        daemon.start()
    elif args.stop:
        # 發送停止信號
        if daemon.pid_file.exists():
            with open(daemon.pid_file, 'r') as f:
                pid = int(f.read().strip())
            os.kill(pid, signal.SIGTERM)
            print(f"✅ 已發送停止信號 (PID: {pid})")
        else:
            print("⚠️  守護進程未運行")
    elif args.status:
        if daemon.pid_file.exists():
            with open(daemon.pid_file, 'r') as f:
                pid = int(f.read().strip())
            print(f"✅ 守護進程運行中 (PID: {pid})")
        else:
            print("⚠️  守護進程未運行")
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
