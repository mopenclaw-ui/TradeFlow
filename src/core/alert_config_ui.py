#!/usr/bin/env python3
"""
TradeFlow Alert 配置系統
=====================

讓用戶配置自己的 Telegram Bot

作者：GTTD CEO
創建：2026-03-31
"""

import os
import sys
import json
import streamlit as st
from pathlib import Path
from typing import Optional, Dict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class AlertConfig:
    """
    Alert 配置管理器
    ===============
    
    管理用戶的 Telegram 配置
    """
    
    def __init__(self, config_file: str = None):
        self.config_file = config_file or '/home/pveadmin/.openclaw/workspace/projects/TradeFlow/config/alert_config.json'
        self.config_file = Path(self.config_file)
        self.config = self.load()
    
    def load(self) -> Dict:
        """載入配置"""
        if self.config_file.exists():
            with open(self.config_file) as f:
                return json.load(f)
        return {
            'users': {},
            'default_user': None
        }
    
    def save(self):
        """保存配置"""
        self.config_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_file, 'w') as f:
            json.dump(self.config, f, indent=2)
    
    def add_user(self, user_id: str, bot_token: str, chat_id: str, name: str = None) -> bool:
        """
        添加用戶配置
        
        Args:
            user_id: 用戶 ID
            bot_token: Telegram Bot Token
            chat_id: Telegram Chat ID
            name: 用戶名稱（可選）
        
        Returns:
            True 如果成功
        """
        if not bot_token or not chat_id:
            return False
        
        self.config['users'][user_id] = {
            'bot_token': bot_token,
            'chat_id': chat_id,
            'name': name or user_id
        }
        
        # 如果是第一個用戶，設為默認
        if not self.config['default_user']:
            self.config['default_user'] = user_id
        
        self.save()
        return True
    
    def remove_user(self, user_id: str) -> bool:
        """刪除用戶"""
        if user_id in self.config['users']:
            del self.config['users'][user_id]
            
            # 如果刪除的是默認用戶，重新設定
            if self.config['default_user'] == user_id:
                self.config['default_user'] = list(self.config['users'].keys())[0] if self.config['users'] else None
            
            self.save()
            return True
        return False
    
    def get_user(self, user_id: str = None) -> Optional[Dict]:
        """獲取用戶配置"""
        if user_id is None:
            user_id = self.config['default_user']
        
        return self.config['users'].get(user_id)
    
    def list_users(self) -> Dict:
        """列出所有用戶"""
        return self.config['users']
    
    def set_default(self, user_id: str):
        """設為默認用戶"""
        if user_id in self.config['users']:
            self.config['default_user'] = user_id
            self.save()
    
    def test_connection(self, bot_token: str, chat_id: str) -> Dict:
        """
        測試連接
        
        Returns:
            dict: {'success': bool, 'message': str}
        """
        try:
            import requests
            
            # 發送測試消息
            url = f'https://api.telegram.org/bot{bot_token}/sendMessage'
            data = {
                'chat_id': chat_id,
                'text': '✅ *TradeFlow Alert 測試成功！*\n\n你的 Telegram 配置正確。',
                'parse_mode': 'Markdown'
            }
            
            r = requests.post(url, data=data, timeout=10)
            
            if r.status_code == 200:
                return {'success': True, 'message': '發送成功！'}
            else:
                return {'success': False, 'message': f'錯誤: {r.status_code}'}
        
        except Exception as e:
            return {'success': False, 'message': f'連接失敗: {str(e)}'}


def render_config_page():
    """渲染配置頁面"""
    st.title("📱 TradeFlow Alert 配置")
    st.markdown("---")
    
    # 初始化配置
    config = AlertConfig()
    
    # 顯示現有用戶
    users = config.list_users()
    default_user = config.config.get('default_user')
    
    st.subheader("👥 已配置的用戶")
    
    if users:
        for user_id, user_config in users.items():
            col1, col2, col3 = st.columns([2, 1, 1])
            
            with col1:
                name = user_config.get('name', user_id)
                is_default = user_id == default_user
                st.text(f"{name} {'(默認)' if is_default else ''}")
            
            with col2:
                if st.button(f"設為默認", key=f"set_{user_id}"):
                    config.set_default(user_id)
                    st.rerun()
            
            with col3:
                if st.button(f"刪除", key=f"del_{user_id}"):
                    config.remove_user(user_id)
                    st.rerun()
    else:
        st.info("還沒有配置用戶，請添加新用戶")
    
    st.markdown("---")
    
    # 添加新用戶
    st.subheader("➕ 添加新用戶")
    
    with st.form("add_user_form"):
        user_id = st.text_input("用戶 ID", placeholder="e.g., user_001")
        name = st.text_input("用戶名稱（可選）", placeholder="e.g., 老麥")
        
        st.markdown("**Telegram 配置**")
        st.markdown("*請到 @BotFather 創建 Bot 並獲取 Token*")
        bot_token = st.text_input("Bot Token", type="password", placeholder="123456789:ABCdef...")
        
        st.markdown("*請到 @userinfobot 或 @getidsbot 獲取你的 Chat ID*")
        chat_id = st.text_input("Chat ID", placeholder="123456789")
        
        submitted = st.form_submit_button("添加用戶")
        
        if submitted:
            if not user_id or not bot_token or not chat_id:
                st.error("請填寫所有必填欄位")
            else:
                # 測試連接
                test_result = config.test_connection(bot_token, chat_id)
                
                if test_result['success']:
                    config.add_user(user_id, bot_token, chat_id, name)
                    st.success(f"✅ 用戶 {user_id} 添加成功！")
                else:
                    st.error(f"❌ 連接失敗: {test_result['message']}")
                    st.info("請確認 Bot Token 和 Chat ID 是否正確")
    
    st.markdown("---")
    
    # 說明
    with st.expander("📖 如何獲取 Telegram 配置"):
        st.markdown("""
        ### 1. 創建 Bot
        
        1. 在 Telegram 搜索 @BotFather
        2. 發送 `/newbot`
        3. 輸入 Bot 名稱（如：MyAlertBot）
        4. 獲取 Bot Token
        
        ### 2. 獲取 Chat ID
        
        1. 在 Telegram 搜索 @userinfobot
        2. 發送 `/start`
        3. 複製你的 Chat ID
        
        ### 3. 測試連接
        
        添加配置後，系統會自動發送測試消息
        """)
    
    return config


def test_alert_for_user(user_id: str = None):
    """測試發送 Alert"""
    config = AlertConfig()
    user = config.get_user(user_id)
    
    if not user:
        return False, "找不到用戶配置"
    
    try:
        import requests
        
        url = f"https://api.telegram.org/bot{user['bot_token']}/sendMessage"
        data = {
            'chat_id': user['chat_id'],
            'text': f"✅ *TradeFlow Alert 測試*\n\n時間：__datetime.now().strftime('%Y-%m-%d %H:%M')__",
            'parse_mode': 'Markdown'
        }
        
        r = requests.post(url, data=data, timeout=10)
        
        if r.status_code == 200:
            return True, "發送成功"
        else:
            return False, f"錯誤: {r.status_code}"
    
    except Exception as e:
        return False, str(e)


def send_alert_to_user(user_id: str, message: str) -> bool:
    """發送 Alert 到指定用戶"""
    config = AlertConfig()
    user = config.get_user(user_id)
    
    if not user:
        return False
    
    try:
        import requests
        
        url = f"https://api.telegram.org/bot{user['bot_token']}/sendMessage"
        data = {
            'chat_id': user['chat_id'],
            'text': message,
            'parse_mode': 'Markdown'
        }
        
        r = requests.post(url, data=data, timeout=10)
        return r.status_code == 200
    
    except:
        return False


def send_alert_to_all(message: str) -> Dict:
    """發送 Alert 到所有用戶"""
    config = AlertConfig()
    results = {}
    
    for user_id in config.list_users():
        success = send_alert_to_user(user_id, message)
        results[user_id] = success
    
    return results


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='TradeFlow Alert 配置')
    parser.add_argument('--config', action='store_true', help='運行配置 UI')
    parser.add_argument('--test', type=str, help='測試發送到指定用戶')
    args = parser.parse_args()
    
    if args.config:
        render_config_page()
    elif args.test:
        success, msg = test_alert_for_user(args.test)
        print(f"{'✅' if success else '❌'} {msg}")
    else:
        print("""
TradeFlow Alert 配置系統
========================

用法:
  python alert_config_ui.py --config    # 運行配置 UI
  python alert_config_ui.py --test     # 測試發送
        """)
