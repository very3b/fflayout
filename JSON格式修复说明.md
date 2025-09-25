# JSON格式修复说明

## 问题描述

在导入CMOS版图题库时出现错误：
```
导入题库题目失败: 'list' object has no attribute 'get'
AttributeError: 'list' object has no attribute 'get'
```

## 问题原因

**JSON文件格式不匹配**：
- **当前格式**: JSON文件是一个数组（list）格式
- **期望格式**: 代码期望的是一个对象（object）格式，包含`questions`字段

## 修复方案

### 修改前（错误格式）
```json
[
  {
    "title": "CMOS版图基础概念",
    "question_content": "在CMOS模拟集成电路版图设计中，以下哪个说法是正确的？",
    "question_type": "choice",
    "correct_answer": "A",
    "options": "[\"A. NMOS和PMOS晶体管需要不同的衬底偏置\", \"B. 所有晶体管都可以使用相同的衬底\", \"C. 衬底偏置对电路性能没有影响\", \"D. 只有NMOS需要衬底偏置\"]",
    "reward_stars": 2,
    "time_limit": 60,
    "class_name": "",
    "creator_id": 1
  }
]
```

### 修改后（正确格式）
```json
{
  "questions": [
    {
      "title": "CMOS版图基础概念",
      "question_content": "在CMOS模拟集成电路版图设计中，以下哪个说法是正确的？",
      "question_type": "choice",
      "correct_answer": "A",
      "options": "[\"A. NMOS和PMOS晶体管需要不同的衬底偏置\", \"B. 所有晶体管都可以使用相同的衬底\", \"C. 衬底偏置对电路性能没有影响\", \"D. 只有NMOS需要衬底偏置\"]",
      "reward_stars": 2,
      "time_limit": 60,
      "class_name": "",
      "creator_id": 1
    }
  ]
}
```

## 修复的文件

### 1. cmos_layout_questions.json
- **修改前**: 直接是题目数组
- **修改后**: 包装在`{"questions": [...]}`对象中

### 2. cmos_advanced_layout_questions.json
- **修改前**: 直接是题目数组
- **修改后**: 包装在`{"questions": [...]}`对象中

### 3. cmos_practical_layout_questions.json
- **修改前**: 直接是题目数组
- **修改后**: 包装在`{"questions": [...]}`对象中

## 代码逻辑

### 导入函数期望的格式
```python
def import_questions_from_json(self, json_data):
    try:
        data = json.loads(json_data)
        questions = data.get('questions', [])  # 期望data是对象，有questions字段
        # ...
    except Exception as e:
        # ...
```

### 修复后的数据结构
```python
# 修复后的数据结构
data = {
    "questions": [
        {
            "title": "题目标题",
            "question_content": "题目内容",
            "question_type": "choice",  # 或 "open"
            "correct_answer": "A",      # 或 ""
            "options": "[\"选项1\", \"选项2\", \"选项3\", \"选项4\"]",
            "reward_stars": 2,
            "time_limit": 60,
            "class_name": "",
            "creator_id": 1
        }
    ]
}
```

## 验证方法

### 1. JSON格式验证
```python
import json

# 测试JSON格式
with open('cmos_layout_questions.json', 'r', encoding='utf-8') as f:
    data = json.load(f)
    
# 检查数据结构
if isinstance(data, dict) and 'questions' in data:
    print("✅ 格式正确")
    print(f"题目数量: {len(data['questions'])}")
else:
    print("❌ 格式错误")
```

### 2. 导入功能测试
1. 登录系统
2. 进入"题库管理"
3. 点击"导入题目"
4. 选择修复后的JSON文件
5. 检查是否成功导入

## 修复完成

✅ **cmos_layout_questions.json** - 已修复
✅ **cmos_advanced_layout_questions.json** - 已修复  
✅ **cmos_practical_layout_questions.json** - 已修复

## 使用说明

### 导入题库
1. 登录系统后进入"题库管理"
2. 点击"导入题目"
3. 选择修复后的JSON文件（任意一个）
4. 系统会自动解析并导入所有题目
5. 重复步骤导入其他题库文件

### 创建问答活动
1. 进入"我问你们答"系统
2. 点击"创建问答活动"
3. 在"从题库导入题目"部分选择题目
4. 系统会自动填充题目内容
5. 根据需要调整参数后发布

现在所有CMOS版图题库文件都可以正常导入了！
