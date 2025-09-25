#!/usr/bin/env python3

print("开始测试...")

try:
    from dotenv import load_dotenv
    load_dotenv()
    print("✅ dotenv加载成功")
    
    import os
    dashscope = os.getenv('DASHSCOPE_API_KEY')
    deepseek = os.getenv('DEEPSEEK_API_KEY')
    
    print(f"DASHSCOPE_API_KEY: {'存在' if dashscope else '不存在'}")
    print(f"DEEPSEEK_API_KEY: {'存在' if deepseek else '不存在'}")
    
    if dashscope:
        print(f"DASHSCOPE_API_KEY前10位: {dashscope[:10]}")
    if deepseek:
        print(f"DEEPSEEK_API_KEY前10位: {deepseek[:10]}")
    
    from config import Config
    print("✅ Config加载成功")
    
    from ai_service import ai_service
    print("✅ AI服务加载成功")
    
    print("测试完成！")
    
except Exception as e:
    print(f"❌ 错误: {e}")
    import traceback
    traceback.print_exc()