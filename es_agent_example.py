"""
ES增强版 Qwen Agent 使用示例
展示如何使用 ESAgent 进行基于 Elasticsearch 的智能问答
"""

import os
import sys
from qwen_agent.agents import ESAgent

# 配置 LLM
llm_cfg = {
    # 使用 DashScope 提供的模型服务
    'model': 'deepseek-v3',
    'model_server': 'https://dashscope.aliyuncs.com/compatible-mode/v1',
    'api_key': os.getenv('DASHSCOPE_API_KEY', 'your-api-key-here'),
    'generate_cfg': {
        'top_p': 0.8
    }
}

# ES 配置
es_cfg = {
    'es_host': 'localhost',
    'es_port': 9200,
    'es_username': 'elastic',
    'es_password': 'N4vK*Nqi-Ctr7K=ALm2L',
    'default_index': 'insurance_docs',
    'default_size': 10,
}

# 系统提示词
system_instruction = '''你是一个专业的保险知识助手。
基于检索到的保险文档内容，准确回答用户的问题。
如果文档中没有相关信息，请如实告知用户。
你总是用中文回复用户。'''

# 创建 ES 增强版 Agent
print("="*80)
print("初始化 ES 增强版 Qwen Agent")
print("="*80)

bot = ESAgent(
    llm=llm_cfg,
    system_message=system_instruction,
    es_cfg=es_cfg,
    files=[]  # 使用 ES 时不需要传入文件
)

print("✓ Agent 初始化成功！")
print()

# 测试问题列表
test_questions = [
    "工伤保险和雇主险有什么区别？",
    "雇主责任险的优势是什么？",
    "施工保的适用范围有哪些？",
]

# 交互式问答
print("="*80)
print("ES 增强版保险问答系统")
print("="*80)
print("输入 'quit' 或 'exit' 退出")
print()

messages = []

while True:
    # 获取用户输入
    try:
        user_input = input("您的问题: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\n\n程序退出")
        break
    
    if not user_input:
        continue
    
    if user_input.lower() in ['quit', 'exit', '退出']:
        print("\n感谢使用，再见！")
        break
    
    # 将用户问题添加到消息历史
    messages.append({'role': 'user', 'content': user_input})
    
    print("\n" + "="*80)
    print("AI 回答:")
    print("="*80)
    
    # 调用 Agent 获取回答
    response = []
    try:
        for response in bot.run(messages=messages):
            # 流式输出
            print(response[0]['content'], end='', flush=True)
        
        print("\n" + "="*80)
        
        # 将 AI 回答添加到消息历史
        if response:
            messages.extend(response)
            
    except Exception as e:
        print(f"\n\n发生错误: {e}")
        print("请检查 ES 服务是否运行，以及网络连接是否正常。")
        import traceback
        traceback.print_exc()
        break

print("\n对话结束")
