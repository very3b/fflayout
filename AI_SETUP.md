# AI服务配置说明

## 功能概述

本系统集成了两个AI机器人：
- **robot0**: 使用qwen3-vl-plus进行图片文字识别
- **robot1**: 使用deepseek进行文本处理和工单回复生成

## 配置步骤

### 1. 安装依赖

```bash
pip install python-dotenv requests
```

### 2. 配置API密钥

创建 `.env` 文件（在项目根目录）：

```env
# Flask配置
SECRET_KEY=your-secret-key-here

# AI服务API密钥
DASHSCOPE_API_KEY=your-dashscope-api-key-here
DEEPSEEK_API_KEY=your-deepseek-api-key-here
```

### 3. 获取API密钥

#### QWEN API密钥
1. 访问 [阿里云百炼平台](https://bailian.console.aliyun.com/)
2. 注册并登录
3. 创建应用并获取API密钥

#### DeepSeek API密钥
1. 访问 [DeepSeek开放平台](https://platform.deepseek.com/)
2. 注册并登录
3. 创建API密钥

### 4. 功能说明

#### 自动回复流程
1. 用户创建工单（包含图片）
2. robot0自动识别图片中的文字
3. robot1基于文字内容和工单信息生成专业回复
4. 两个机器人的回复都会自动添加到工单中

#### 机器人角色
- **robot0 (AI助手-视觉识别)**: 专门处理图片文字识别
- **robot1 (AI助手-文本处理)**: 专门处理文本分析和回复生成

### 5. 测试AI服务

运行测试脚本验证配置：

```bash
python test_ai.py
```

测试脚本会检查：
- API密钥是否正确设置
- Qwen3-VL-Plus服务是否可用
- DeepSeek服务是否可用

## 注意事项

1. 确保API密钥安全，不要提交到版本控制
2. API调用可能产生费用，请注意使用量
3. 图片识别功能支持常见格式：jpg, jpeg, png, gif, bmp
4. 如果API调用失败，系统会记录错误但不会影响正常功能
5. 建议先运行测试脚本确认服务正常后再使用
