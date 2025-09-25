#!/usr/bin/env python3
"""
手动触发AI回复
"""

import os
import sys
from dotenv import load_dotenv

def trigger_ai_for_ticket(ticket_id):
    """为指定工单触发AI回复"""
    load_dotenv()
    
    try:
        from database import Database
        from ai_service import ai_service
        
        db = Database()
        conn = db.get_connection()
        
        # 获取工单信息
        ticket = conn.execute('SELECT * FROM tickets WHERE id = ?', (ticket_id,)).fetchone()
        if not ticket:
            print(f"❌ 工单 {ticket_id} 不存在")
            return
        
        ticket_dict = dict(ticket)
        print(f"📋 工单 {ticket_id}: {ticket_dict['title']}")
        
        # 获取AI机器人ID
        robot0 = conn.execute("SELECT id FROM users WHERE username = 'robot0'").fetchone()
        robot1 = conn.execute("SELECT id FROM users WHERE username = 'robot1'").fetchone()
        
        if not robot0 or not robot1:
            print("❌ AI机器人用户不存在")
            return
        
        robot0_id = robot0['id']
        robot1_id = robot1['id']
        
        print(f"🤖 Robot0 ID: {robot0_id}")
        print(f"🤖 Robot1 ID: {robot1_id}")
        
        # 立即添加robot0的回复
        initial_reply = "👋 感谢您提交工单！我已经收到您的信息，正在为您分析问题..."
        print("📝 添加robot0初始回复...")
        
        db.add_ticket_reply(
            ticket_id=ticket_id,
            content=initial_reply,
            content_html=f"<p>{initial_reply}</p>",
            files="",
            author_id=robot0_id
        )
        
        # 使用robot1进行深度分析和回复
        print("🧠 生成robot1回复...")
        try:
            combined_content = f"{ticket_dict['description']}\n{ticket_dict.get('content_html', '')}"
            robot1_reply = ai_service.generate_ticket_reply(
                ticket_dict['title'], 
                combined_content, 
                ""
            )
            
            if not robot1_reply:
                robot1_reply = "🤖 基于您的问题，我为您提供以下建议：\n\n1. 请详细描述您遇到的具体问题\n2. 如果有错误信息，请提供完整的错误日志\n3. 说明您已经尝试过的解决方法\n\n这样我能更准确地为您提供帮助！"
            
            print(f"✅ Robot1回复生成成功: {robot1_reply[:100]}...")
            
            # 添加robot1的回复
            db.add_ticket_reply(
                ticket_id=ticket_id,
                content=robot1_reply,
                content_html=f"<p>{robot1_reply.replace(chr(10), '<br>')}</p>",
                files="",
                author_id=robot1_id
            )
            
            print("✅ AI回复添加成功！")
            
        except Exception as e:
            print(f"❌ Robot1回复生成失败: {e}")
            
            # 添加错误回复
            error_reply = "🤖 抱歉，AI服务暂时遇到问题，但我会尽力为您提供帮助！\n\n请详细描述您的问题，我会尽快为您提供支持。"
            db.add_ticket_reply(
                ticket_id=ticket_id,
                content=error_reply,
                content_html=f"<p>{error_reply.replace(chr(10), '<br>')}</p>",
                files="",
                author_id=robot1_id
            )
        
        conn.close()
        
    except Exception as e:
        print(f"❌ 触发AI回复失败: {e}")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        ticket_id = int(sys.argv[1])
        trigger_ai_for_ticket(ticket_id)
    else:
        print("用法: python trigger_ai_reply.py <ticket_id>")
        print("例如: python trigger_ai_reply.py 18")
