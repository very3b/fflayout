#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from database import Database

def create_test_bulletin():
    """创建测试黑板报"""
    db = Database()
    
    # 初始化数据库
    db.init_db()
    
    # 创建测试黑板报
    bulletin_id = db.create_bulletin(
        title="欢迎使用黑板报系统",
        content="这是第一个测试黑板报。黑板报系统支持富文本编辑和附件上传功能。",
        content_html="<p>这是第一个测试黑板报。黑板报系统支持<strong>富文本编辑</strong>和<em>附件上传</em>功能。</p>",
        files="",
        author_id=1  # 假设itmgr的ID是1
    )
    
    if bulletin_id:
        # 发布黑板报
        db.publish_bulletin(bulletin_id, 1)
        print(f"测试黑板报创建成功，ID: {bulletin_id}")
    else:
        print("测试黑板报创建失败")

if __name__ == "__main__":
    create_test_bulletin()
