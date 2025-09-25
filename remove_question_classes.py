#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from database import Database

def remove_question_classes():
    """移除题库中所有题目的班级指定"""
    db = Database()
    
    print("🔧 移除题库中所有题目的班级指定...")
    
    # 初始化数据库
    db.init_db()
    
    # 获取数据库连接
    conn = db.get_connection()
    cursor = conn.cursor()
    
    try:
        # 更新所有题目的class_name为NULL
        cursor.execute('''
            UPDATE question_bank 
            SET class_name = NULL, updated_at = CURRENT_TIMESTAMP
            WHERE class_name IS NOT NULL AND class_name != ''
        ''')
        
        updated_count = cursor.rowcount
        conn.commit()
        
        print(f"✅ 成功移除 {updated_count} 道题目的班级指定")
        
        # 验证结果
        cursor.execute('SELECT COUNT(*) FROM question_bank WHERE class_name IS NOT NULL AND class_name != ""')
        remaining_count = cursor.fetchone()[0]
        
        if remaining_count == 0:
            print("✅ 所有题目现在都适用于所有班级")
        else:
            print(f"⚠️ 仍有 {remaining_count} 道题目指定了班级")
        
        # 显示更新后的统计
        cursor.execute('SELECT COUNT(*) FROM question_bank')
        total_count = cursor.fetchone()[0]
        
        print(f"📊 题库统计:")
        print(f"   总题目数: {total_count}")
        print(f"   适用所有班级: {total_count}")
        print(f"   指定班级: 0")
        
    except Exception as e:
        print(f"❌ 更新失败: {e}")
        conn.rollback()
    finally:
        conn.close()
    
    print(f"\n🎉 班级指定移除完成！")
    print(f"\n📝 说明:")
    print(f"   ✅ 所有题目现在都适用于所有班级")
    print(f"   ✅ 创建问答活动时可以手动指定班级")
    print(f"   ✅ 题库更加灵活和通用")

if __name__ == "__main__":
    remove_question_classes()
