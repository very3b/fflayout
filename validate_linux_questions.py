#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
import os

def validate_json_file(filename):
    """验证JSON文件格式"""
    print(f"🔍 验证文件: {filename}")
    
    if not os.path.exists(filename):
        print(f"❌ 文件不存在: {filename}")
        return False
    
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        print(f"✅ JSON格式正确")
        
        # 检查必要字段
        required_fields = ['export_time', 'total_questions', 'questions']
        for field in required_fields:
            if field not in data:
                print(f"❌ 缺少必要字段: {field}")
                return False
        
        print(f"✅ 包含必要字段")
        
        # 检查题目数量
        actual_count = len(data['questions'])
        declared_count = data['total_questions']
        
        if actual_count != declared_count:
            print(f"⚠️ 题目数量不匹配: 声明{declared_count}，实际{actual_count}")
        else:
            print(f"✅ 题目数量正确: {actual_count}")
        
        # 检查每道题目的格式
        question_fields = ['title', 'question_content', 'question_type', 'correct_answer', 'options', 'reward_stars', 'time_limit', 'class_name']
        
        for i, question in enumerate(data['questions']):
            for field in question_fields:
                if field not in question:
                    print(f"❌ 题目{i+1}缺少字段: {field}")
                    return False
        
        print(f"✅ 所有题目格式正确")
        
        # 统计题目类型
        choice_count = sum(1 for q in data['questions'] if q['question_type'] == 'choice')
        open_count = sum(1 for q in data['questions'] if q['question_type'] == 'open')
        
        print(f"📊 题目类型统计:")
        print(f"   - 选择题: {choice_count} 道")
        print(f"   - 开放式抢答题: {open_count} 道")
        
        # 检查选择题的选项格式
        for i, question in enumerate(data['questions']):
            if question['question_type'] == 'choice':
                try:
                    options = json.loads(question['options'])
                    if not isinstance(options, list) or len(options) != 4:
                        print(f"❌ 题目{i+1}选项格式错误")
                        return False
                except:
                    print(f"❌ 题目{i+1}选项JSON格式错误")
                    return False
        
        print(f"✅ 选择题选项格式正确")
        
        return True
        
    except json.JSONDecodeError as e:
        print(f"❌ JSON格式错误: {e}")
        return False
    except Exception as e:
        print(f"❌ 验证失败: {e}")
        return False

def main():
    """主函数"""
    print("🧪 验证Linux命令题目JSON文件...")
    
    files = [
        'linux_commands_questions.json',
        'linux_advanced_questions.json'
    ]
    
    all_valid = True
    
    for filename in files:
        print(f"\n{'='*50}")
        if not validate_json_file(filename):
            all_valid = False
        print(f"{'='*50}")
    
    print(f"\n🎉 验证完成!")
    if all_valid:
        print("✅ 所有JSON文件格式正确，可以用于题库导入")
    else:
        print("❌ 部分JSON文件格式有误，请检查后重新导入")
    
    print(f"\n📝 使用说明:")
    print("1. 在题库管理页面点击'导入题目'")
    print("2. 选择对应的JSON文件")
    print("3. 点击'导入'按钮")
    print("4. 系统会自动导入所有题目到题库中")

if __name__ == "__main__":
    main()
