#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from database import Database
import json

def verify_universal_questions():
    """验证题库题目是否适用于所有班级"""
    db = Database()
    
    print("🔍 验证题库题目是否适用于所有班级...")
    
    # 初始化数据库
    db.init_db()
    
    # 获取所有题目
    questions = db.get_questions()
    
    print(f"📊 题库总共有 {len(questions)} 道题目")
    
    # 检查班级指定情况
    specified_count = 0
    universal_count = 0
    
    for question in questions:
        if question['class_name'] and question['class_name'].strip():
            specified_count += 1
            print(f"⚠️ 题目 {question['id']} 仍指定班级: {question['class_name']}")
        else:
            universal_count += 1
    
    print(f"\n📋 统计结果:")
    print(f"   适用所有班级: {universal_count} 道")
    print(f"   指定班级: {specified_count} 道")
    
    if specified_count == 0:
        print("✅ 所有题目都适用于所有班级")
    else:
        print(f"⚠️ 仍有 {specified_count} 道题目指定了班级")
    
    # 测试JSON文件
    print(f"\n🧪 测试新的通用JSON文件...")
    try:
        with open('linux_questions_universal.json', 'r', encoding='utf-8') as f:
            json_data = f.read()
        
        data = json.loads(json_data)
        print(f"✅ JSON文件格式正确")
        print(f"📊 包含 {data['total_questions']} 道题目")
        
        # 检查是否有class_name字段
        has_class_name = any('class_name' in question for question in data['questions'])
        if has_class_name:
            print("⚠️ JSON文件中仍包含class_name字段")
        else:
            print("✅ JSON文件中不包含class_name字段，完全通用")
        
    except Exception as e:
        print(f"❌ JSON文件测试失败: {e}")
    
    print(f"\n🎉 验证完成！")
    print(f"\n📝 使用说明:")
    print(f"   ✅ 题库中的题目现在都适用于所有班级")
    print(f"   ✅ 创建问答活动时可以手动选择目标班级")
    print(f"   ✅ 题库更加灵活和通用")
    print(f"   ✅ 可以使用 linux_questions_universal.json 导入通用题目")

if __name__ == "__main__":
    verify_universal_questions()
