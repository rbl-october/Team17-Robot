"""Explicit operator CLI; never sends a message unless --send-test is supplied."""
import argparse
import os
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from dotenv import load_dotenv
from integrations import zalo_call
load_dotenv(Path(__file__).resolve().parents[1]/'backend'/'.env')
p=argparse.ArgumentParser()
p.add_argument('--get-chat-id',action='store_true',help='Read one incoming update after you message the bot')
p.add_argument('--send-test',action='store_true',help='Explicitly send ONE message to configured ZALO_CHAT_ID')
a=p.parse_args()
try:
    token=os.getenv('ZALO_BOT_TOKEN','')
    if a.send_test:
        chat=os.getenv('ZALO_CHAT_ID','')
        if not chat:raise ValueError('Chưa có ZALO_CHAT_ID')
        result=zalo_call(token,'sendMessage',{'chat_id':chat,'text':'[Nhóm 17] Tin nhắn kiểm tra kết nối Zalo từ backend.'})
        print('Zalo accepted:',result.get('ok'))
    elif a.get_chat_id:
        result=zalo_call(token,'getUpdates',{'timeout':30},timeout=40)
        event=result.get('result') or {}
        events=event if isinstance(event,list) else [event]
        found=False
        for item in events:
            chat=item.get('message',{}).get('chat',{}).get('id')
            if chat:print('ZALO_CHAT_ID='+str(chat));found=True
        if not found:print('Chưa có tin nhắn mới. Hãy nhắn bot rồi chạy lại. Nếu có webhook, xem docs trước khi dùng getUpdates.')
    else:
        result=zalo_call(token,'getMe',{})
        print('Bot token valid:',result.get('ok'))
except Exception as e:
    print('Lỗi:',str(e));sys.exit(1)
