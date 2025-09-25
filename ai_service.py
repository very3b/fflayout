import requests
import json
import base64
import os
from typing import Optional, Dict, Any
from config import Config
from openai import OpenAI

class AIService:
    def __init__(self):
        self.qwen_api_key = Config.QWEN_API_KEY
        self.deepseek_api_key = Config.DEEPSEEK_API_KEY
        self.qwen_endpoint = Config.QWEN_ENDPOINT
        
        # 初始化qwen客户端
        self.qwen_client = OpenAI(
            api_key=self.qwen_api_key,
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
            timeout=30.0  # 30秒超时
        )
        
        # 初始化deepseek客户端
        self.deepseek_client = OpenAI(
            api_key=self.deepseek_api_key,
            base_url="https://api.deepseek.com",
            timeout=30.0  # 30秒超时
        )
    
    def recognize_image_text(self, image_path: str) -> Optional[str]:
        """使用qwen3-vl-plus识别图片中的文字"""
        try:
            # 读取图片并转换为base64
            with open(image_path, 'rb') as image_file:
                image_data = base64.b64encode(image_file.read()).decode('utf-8')
            
            # 使用OpenAI客户端调用qwen3-vl-plus
            completion = self.qwen_client.chat.completions.create(
                model="qwen3-vl-plus",
                messages=[
                    {
                        "role": "system",
                        "content": "你是一位高级CMOS模拟版图工程师和CAD工程师，具有丰富的集成电路设计经验。"
                    },
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{image_data}"
                                }
                            },
                            {
                                "type": "text",
                                "text": "作为CMOS模拟版图工程师，请识别这张图片中的所有文字内容，包括标题、正文、注释等，并按照原始格式输出。同时，请从专业角度分析图片中可能涉及的技术内容。"
                            }
                        ]
                    }
                ],
                stream=False
            )
            
            if completion.choices and len(completion.choices) > 0:
                return completion.choices[0].message.content
            
            return None
            
        except Exception as e:
            error_msg = str(e)
            print(f"图片文字识别失败: {e}")
            
            # 处理特定的错误情况
            if "Insufficient Balance" in error_msg or "402" in error_msg:
                print("Qwen服务余额不足")
            elif "401" in error_msg or "Unauthorized" in error_msg:
                print("Qwen服务认证失败")
            elif "ascii" in error_msg and "codec" in error_msg:
                print("Qwen服务编码错误，请检查.env文件中的API密钥格式")
            else:
                print(f"Qwen服务调用失败: {error_msg}")
            
            return None
    
    def process_text_with_deepseek(self, text: str, context: str = "") -> Optional[str]:
        """使用deepseek处理文字内容"""
        try:
            prompt = f"""
基于以下识别的文字内容，请进行以下处理：
1. 整理和优化文字格式
2. 纠正可能的识别错误
3. 补充缺失的标点符号
4. 保持原文的完整性和准确性

识别的文字内容：
{text}

上下文信息：
{context}

请输出处理后的文字内容：
"""
            
            completion = self.deepseek_client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=2000
            )
            
            if completion.choices and len(completion.choices) > 0:
                return completion.choices[0].message.content
            
            return None
            
        except Exception as e:
            print(f"文字处理失败: {e}")
            return None
    
    def generate_ticket_reply(self, ticket_title: str, ticket_content: str, recognized_text: str = "") -> str:
        """生成工单回复内容"""
        try:
            prompt = f"""
作为高级CMOS模拟版图工程师和CAD工程师，请基于以下工单信息生成一个专业的回复：

工单标题：{ticket_title}
工单内容：{ticket_content}
识别的图片文字：{recognized_text}

请从CMOS模拟版图工程师的专业角度生成回复，包括：
1. 对技术问题的专业分析和理解
2. 基于集成电路设计经验的解决方案或建议
3. 相关的技术注意事项和最佳实践
4. 可能的设计规范和工艺要求

回复应该专业、准确，体现CMOS模拟版图工程师的专业水准。
"""
            
            completion = self.deepseek_client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {
                        "role": "system",
                        "content": "你是一位高级CMOS模拟版图工程师和CAD工程师，具有丰富的集成电路设计经验，专门负责CMOS模拟电路的设计、版图绘制和CAD工具使用。"
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.7,
                max_tokens=1000
            )
            
            if completion.choices and len(completion.choices) > 0:
                return completion.choices[0].message.content
            
            return "抱歉，我暂时无法处理这个工单，请稍后再试。"
            
        except Exception as e:
            error_msg = str(e)
            print(f"生成工单回复失败: {e}")
            
            # 处理特定的错误情况
            if "Insufficient Balance" in error_msg or "402" in error_msg:
                return f"🤖 基于您的问题，我为您提供以下建议：\n\n1. 请详细描述您遇到的具体问题\n2. 如果有错误信息，请提供完整的错误日志\n3. 说明您已经尝试过的解决方法\n\n💡 提示：AI服务暂时不可用，但我会尽力为您提供帮助！"
            elif "401" in error_msg or "Unauthorized" in error_msg:
                return f"🤖 基于您的问题，我为您提供以下建议：\n\n1. 请详细描述您遇到的具体问题\n2. 如果有错误信息，请提供完整的错误日志\n3. 说明您已经尝试过的解决方法\n\n💡 提示：AI服务配置异常，但我会尽力为您提供帮助！"
            else:
                return f"🤖 基于您的问题，我为您提供以下建议：\n\n1. 请详细描述您遇到的具体问题\n2. 如果有错误信息，请提供完整的错误日志\n3. 说明您已经尝试过的解决方法\n\n💡 提示：AI服务暂时不可用，但我会尽力为您提供帮助！"

    def test_ai_services(self) -> Dict[str, bool]:
        """测试AI服务是否正常工作"""
        results = {
            'qwen': False,
            'deepseek': False
        }
        
        # 测试qwen服务
        try:
            test_completion = self.qwen_client.chat.completions.create(
                model="qwen3-vl-plus",
                messages=[
                    {
                        "role": "user",
                        "content": "Hello, please respond with 'qwen service is working'"
                    }
                ],
                stream=False
            )
            if test_completion.choices and len(test_completion.choices) > 0:
                results['qwen'] = True
                print("✅ Qwen服务测试成功")
            else:
                print("❌ Qwen服务测试失败：无响应")
        except Exception as e:
            print(f"❌ Qwen服务测试失败: {e}")
        
        # 测试deepseek服务
        try:
            test_completion = self.deepseek_client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful assistant"
                    },
                    {
                        "role": "user",
                        "content": "Hello, please respond with 'deepseek service is working'"
                    }
                ],
                stream=False
            )
            if test_completion.choices and len(test_completion.choices) > 0:
                results['deepseek'] = True
                print("✅ DeepSeek服务测试成功")
            else:
                print("❌ DeepSeek服务测试失败：无响应")
        except Exception as e:
            print(f"❌ DeepSeek服务测试失败: {e}")
        
        return results

# 创建全局AI服务实例
ai_service = AIService()
