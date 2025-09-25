# 大运牛肉卷牛牛牛 - API文档

![系统概览](./docs/01.png)

## 📋 工单系统API

### 工单管理

#### 创建工单
```http
POST /ticket/create
Content-Type: multipart/form-data

参数：
- title: 工单标题 (必填)
- content: 工单内容 (必填)
- files: 上传文件 (可选)
- priority: 优先级 (可选, 默认: medium)
```

#### 获取工单列表
```http
GET /ticket/
参数：
- status: 工单状态 (可选)
- page: 页码 (可选, 默认: 1)
- per_page: 每页数量 (可选, 默认: 10)
```

#### 获取工单详情
```http
GET /ticket/{ticket_id}
```

#### 回复工单
```http
POST /ticket/{ticket_id}/reply
Content-Type: multipart/form-data

参数：
- content: 回复内容 (必填)
- files: 上传文件 (可选)
```

#### 评价回复
```http
POST /ticket/reply/{reply_id}/rate
Content-Type: application/json

参数：
{
    "rating": 5  // 1-5星评价
}
```

#### 关闭工单
```http
POST /ticket/{ticket_id}/close
```

#### 删除工单
```http
POST /ticket/{ticket_id}/delete
```

## 📢 黑板报系统API

### 公告管理

#### 获取公告列表
```http
GET /bulletin/
参数：
- published_only: 只显示已发布 (可选, 默认: false)
```

#### 创建公告
```http
POST /bulletin/create
Content-Type: multipart/form-data

参数：
- title: 公告标题 (必填)
- content: 公告内容 (必填)
- files: 上传文件 (可选)
```

#### 编辑公告
```http
POST /bulletin/{bulletin_id}/edit
Content-Type: multipart/form-data

参数：
- title: 公告标题 (必填)
- content: 公告内容 (必填)
- files: 上传文件 (可选)
```

#### 发布公告
```http
POST /bulletin/{bulletin_id}/publish
```

#### 撤销公告
```http
POST /bulletin/{bulletin_id}/unpublish
```

#### 删除公告
```http
POST /bulletin/{bulletin_id}/delete
```

#### 上传图片
```http
POST /bulletin/upload_image
Content-Type: multipart/form-data

参数：
- image: 图片文件 (必填)
```

## ❓ 问答系统API

### 活动管理

#### 获取问答活动列表
```http
GET /qa/
参数：
- status: 活动状态 (可选)
- class_name: 班级名称 (可选)
```

#### 创建问答活动
```http
POST /qa/create
Content-Type: application/x-www-form-urlencoded

参数：
- title: 活动标题 (必填)
- question_text: 问题内容 (必填)
- question_type: 题目类型 (必填, choice/open)
- correct_answer: 正确答案 (选择题必填)
- options: 选项 (选择题必填, JSON格式)
- reward_stars: 奖励星星 (必填)
- time_limit: 时间限制 (必填)
- class_name: 班级名称 (必填)
```

#### 编辑问答活动
```http
POST /qa/{activity_id}/edit
Content-Type: application/x-www-form-urlencoded

参数：同创建活动
```

#### 开始活动
```http
POST /qa/{activity_id}/start
```

#### 结束活动
```http
POST /qa/{activity_id}/finish
```

#### 删除活动
```http
POST /qa/{activity_id}/delete
```

### 参与答题

#### 参与问答
```http
GET /qa/{activity_id}/participate
```

#### 提交答案
```http
POST /qa/{activity_id}/submit
Content-Type: application/x-www-form-urlencoded

参数：
- answer: 答案 (必填)
```

#### 查看结果
```http
GET /qa/{activity_id}/result
```

#### 查看排行榜
```http
GET /qa/{activity_id}/leaderboard
```

#### 查看回答列表
```http
GET /qa/{activity_id}/responses
```

#### 评价回答
```http
POST /qa/response/{response_id}/rate
Content-Type: application/json

参数：
{
    "stars": 5  // 1-5星评价
}
```

## 📚 题库管理API

### 题目管理

#### 获取题目列表
```http
GET /question_bank/
参数：
- type: 题目类型 (可选, choice/open)
- class: 班级名称 (可选)
```

#### 创建题目
```http
POST /question_bank/create
Content-Type: application/x-www-form-urlencoded

参数：
- title: 题目标题 (必填)
- question_content: 题目内容 (必填)
- question_type: 题目类型 (必填, choice/open)
- correct_answer: 正确答案 (选择题必填)
- options: 选项 (选择题必填, JSON格式)
- reward_stars: 奖励星星 (必填)
- time_limit: 时间限制 (必填)
```

#### 编辑题目
```http
POST /question_bank/{question_id}/edit
Content-Type: application/x-www-form-urlencoded

参数：同创建题目
```

#### 删除题目
```http
POST /question_bank/{question_id}/delete
```

#### 删除所有题目
```http
POST /question_bank/delete_all
```

### 批量操作

#### 导入题目
```http
POST /question_bank/import
Content-Type: multipart/form-data

参数：
- file: JSON文件 (必填)
```

#### 导出题目
```http
GET /question_bank/export
参数：
- type: 题目类型 (可选)
- class: 班级名称 (可选)
```

### API接口

#### 获取题目列表API
```http
GET /question_bank/api/questions
返回：
{
    "success": true,
    "questions": [
        {
            "id": 1,
            "title": "题目标题",
            "question_type": "choice"
        }
    ]
}
```

#### 获取题目详情API
```http
GET /question_bank/api/questions/{question_id}
返回：
{
    "success": true,
    "question": {
        "id": 1,
        "title": "题目标题",
        "question_content": "题目内容",
        "question_type": "choice",
        "correct_answer": "A",
        "options": "[\"选项A\", \"选项B\", \"选项C\", \"选项D\"]",
        "reward_stars": 2,
        "time_limit": 60
    }
}
```

#### 使用题目
```http
GET /question_bank/{question_id}/use
重定向到问答创建页面，并预填充题目数据
```

## 👥 分组评价系统API

### 分组管理

#### 获取分组状态
```http
GET /student/get_grouping_status
返回：
{
    "success": true,
    "status": "active",
    "current_selector_id": 123,
    "deadline": "2024-12-31 23:59:59",
    "group": {
        "id": 1,
        "group_name": "A组",
        "leader_name": "张三"
    },
    "members": [
        {
            "id": 123,
            "name": "张三",
            "username": "2024001",
            "member_order": 1
        }
    ]
}
```

#### 获取活跃评价任务
```http
GET /student/get_active_evaluations
返回：
{
    "success": true,
    "tasks": [
        {
            "id": 1,
            "task_name": "小组评价",
            "task_type": "group_evaluation",
            "weight_percentage": 50,
            "is_completed": false
        }
    ]
}
```

#### 获取评价表单
```http
GET /student/get_evaluation_form/{task_id}
返回：
{
    "success": true,
    "task": {
        "id": 1,
        "task_name": "小组评价",
        "task_type": "group_evaluation"
    },
    "type": "group_evaluation",
    "groups": [
        {
            "id": 1,
            "group_name": "A组",
            "members": [
                {
                    "id": 123,
                    "name": "张三",
                    "username": "2024001",
                    "member_order": 1
                }
            ]
        }
    ]
}
```

#### 提交评价
```http
POST /student/submit_evaluation
Content-Type: application/json

参数：
{
    "task_id": 1,
    "evaluations": [
        {
            "group_1": 5,
            "group_2": 4,
            "group_3": 3,
            "group_4": 2
        }
    ]
}
```

#### 获取评价历史
```http
GET /student/get_evaluation_history
返回：
{
    "success": true,
    "evaluation_history": [
        {
            "id": 1,
            "task_name": "小组评价",
            "task_type": "group_evaluation",
            "weight_percentage": 50,
            "status": "completed",
            "records": [
                {
                    "evaluated_target": "A组",
                    "score": 5,
                    "created_at": "2024-12-01 10:00:00"
                }
            ]
        }
    ]
}
```

#### 获取个人成绩
```http
GET /student/get_my_grades
返回：
{
    "success": true,
    "grades": [
        {
            "task_name": "小组评价",
            "task_type": "group_evaluation",
            "weight_percentage": 50,
            "rank": 1,
            "total_groups": 4,
            "mapped_score": 100,
            "weighted_score": 50.0
        }
    ]
}
```

#### 获取小组排名
```http
GET /student/get_group_ranking
返回：
{
    "success": true,
    "my_group": {
        "id": 1,
        "group_name": "A组",
        "class_name": "25集成电路3-2班"
    },
    "ranking_data": [
        {
            "id": 1,
            "task_name": "小组评价",
            "group_rankings": [
                {
                    "group_id": 1,
                    "group_name": "A组",
                    "member_count": 5,
                    "total_score": 20,
                    "evaluation_count": 4,
                    "avg_score": 5.0,
                    "rank": 1,
                    "is_my_group": true
                }
            ]
        }
    ]
}
```

#### 获取得分王
```http
GET /student/get_top_scorers
返回：
{
    "success": true,
    "top_scorers": [
        {
            "id": 123,
            "name": "张三",
            "username": "2024001",
            "group_name": "A组",
            "total_score": 95.5,
            "rank": 1
        }
    ],
    "top_ticket_stars": [
        {
            "id": 123,
            "name": "张三",
            "username": "2024001",
            "group_name": "A组",
            "ticket_stars": 15
        }
    ]
}
```

## 🔐 认证系统API

### 用户认证

#### 用户登录
```http
POST /login
Content-Type: application/x-www-form-urlencoded

参数：
- username: 用户名 (必填)
- password: 密码 (必填)
```

#### 用户登出
```http
GET /logout
```

#### 检查登录状态
```http
GET /check_login
返回：
{
    "logged_in": true,
    "username": "itmgr",
    "role": "itmgr",
    "user_id": 1
}
```

## 📊 数据统计API

### 工单统计

#### 获取工单统计
```http
GET /teacher/ticket_stats
返回：
{
    "total_tickets": 100,
    "open_tickets": 20,
    "in_progress_tickets": 30,
    "closed_tickets": 50,
    "avg_response_time": 2.5,
    "avg_rating": 4.2
}
```

### 问答统计

#### 获取问答统计
```http
GET /teacher/qa_stats
返回：
{
    "total_activities": 50,
    "active_activities": 5,
    "finished_activities": 45,
    "total_participants": 200,
    "avg_participation_rate": 85.5
}
```

### 学生统计

#### 获取学生统计
```http
GET /teacher/student_stats
返回：
{
    "total_students": 100,
    "active_students": 95,
    "total_groups": 20,
    "avg_group_size": 5.0
}
```

## 🔧 通用API

### 文件上传

#### 上传文件
```http
POST /upload
Content-Type: multipart/form-data

参数：
- file: 文件 (必填)
- type: 文件类型 (可选, image/document)

返回：
{
    "success": true,
    "filename": "uploaded_file.jpg",
    "url": "/static/uploads/uploaded_file.jpg"
}
```

### 数据导出

#### 导出Excel
```http
GET /export/excel
参数：
- type: 数据类型 (必填, students/grades/tickets)
- class: 班级名称 (可选)

返回：Excel文件下载
```

## 📝 API响应格式

### 成功响应
```json
{
    "success": true,
    "data": {
        // 具体数据
    },
    "message": "操作成功"
}
```

### 错误响应
```json
{
    "success": false,
    "error": "错误类型",
    "message": "错误描述",
    "code": 400
}
```

### 分页响应
```json
{
    "success": true,
    "data": {
        "items": [
            // 数据列表
        ],
        "pagination": {
            "page": 1,
            "per_page": 10,
            "total": 100,
            "pages": 10
        }
    }
}
```

## 🔒 权限说明

### 权限级别
- **public**: 公开访问
- **student**: 学生权限
- **teacher**: 教师权限
- **admin**: 管理员权限

### 权限检查
所有API都会检查用户登录状态和权限级别，未授权访问会返回401错误。

## 📋 错误代码

| 错误代码 | 说明 |
|---------|------|
| 200 | 成功 |
| 400 | 请求参数错误 |
| 401 | 未授权访问 |
| 403 | 权限不足 |
| 404 | 资源不存在 |
| 500 | 服务器内部错误 |

## 🚀 使用示例

### JavaScript示例

#### 创建工单
```javascript
const formData = new FormData();
formData.append('title', '工单标题');
formData.append('content', '工单内容');
formData.append('files', fileInput.files[0]);

fetch('/ticket/create', {
    method: 'POST',
    body: formData
})
.then(response => response.json())
.then(data => {
    if (data.success) {
        console.log('工单创建成功');
    } else {
        console.error('创建失败:', data.message);
    }
});
```

#### 提交评价
```javascript
const evaluationData = {
    task_id: 1,
    evaluations: [
        {
            "group_1": 5,
            "group_2": 4,
            "group_3": 3,
            "group_4": 2
        }
    ]
};

fetch('/student/submit_evaluation', {
    method: 'POST',
    headers: {
        'Content-Type': 'application/json',
    },
    body: JSON.stringify(evaluationData)
})
.then(response => response.json())
.then(data => {
    if (data.success) {
        console.log('评价提交成功');
    } else {
        console.error('提交失败:', data.message);
    }
});
```

### Python示例

#### 获取工单列表
```python
import requests

response = requests.get('http://localhost:5000/ticket/')
if response.status_code == 200:
    data = response.json()
    print(f"工单总数: {len(data['tickets'])}")
else:
    print(f"请求失败: {response.status_code}")
```

---

**API版本**：v2.0.0  
**最后更新**：2024年12月  
**维护状态**：持续更新中
