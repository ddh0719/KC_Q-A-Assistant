"""
ES增强版保险问答助手 - Web GUI版本
基于 Elasticsearch 的智能检索 + Gradio Web界面
适合分享给同事使用，零配置、浏览器访问
"""

import os
from typing import List, Optional
from qwen_agent.agents import ESAgent
from qwen_agent.gui import WebUI


def init_es_agent_service() -> ESAgent:
    """
    初始化 ES 增强版保险问答助手
    
    Returns:
        ESAgent 实例
    """
    # LLM 配置
    llm_cfg = {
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
    system_message = """你是一个专业的保险知识助手，基于 Elasticsearch 检索到的保险文档回答问题。

你的主要职责：
1. 基于 ES 检索到的保险文档内容回答用户问题；
2. 如果文档中有明确依据，优先引用文档事实进行解释；
3. 如果文档未覆盖问题，明确告知用户"当前资料中暂无明确信息"；
4. 回答保持准确、简洁、易懂，始终使用中文；
5. 如果检索到多个相关文档，综合整理后给出完整回答。

注意：
- 你使用的是 Elasticsearch 全文检索引擎，能够快速精准地找到相关信息
- 请基于检索结果作答，不要编造文档中没有的信息
"""

    # 创建 ES 增强版 Agent
    bot = ESAgent(
        llm=llm_cfg,
        name='ES保险问答助手',
        description='基于 Elasticsearch 的智能保险问答系统',
        system_message=system_message,
        es_cfg=es_cfg,
        files=[]  # 使用 ES 时不需要传入文件
    )
    
    print("✓ ES Agent 初始化成功！")
    print(f"  - ES 主机: {es_cfg['es_host']}:{es_cfg['es_port']}")
    print(f"  - 索引名称: {es_cfg['default_index']}")
    
    return bot


def app_tui() -> None:
    """
    终端对话模式（调试用）
    """
    print("="*80)
    print("ES 增强版保险问答系统 - 终端模式")
    print("="*80)
    
    bot = init_es_agent_service()
    messages = []
    
    while True:
        try:
            query = input('\n您的问题: ').strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\n程序退出")
            break
        
        if not query:
            print('问题不能为空，请重新输入。')
            continue
        
        if query.lower() in ['quit', 'exit', '退出']:
            print("\n感谢使用，再见！")
            break
        
        messages.append({'role': 'user', 'content': query})
        
        print("\nAI 回答:")
        print("-"*80)
        
        response = []
        try:
            for response in bot.run(messages=messages):
                # 流式输出
                print(response[0]['content'], end='', flush=True)
            
            print("\n" + "-"*80)
            
            if response:
                messages.extend(response)
                
        except Exception as e:
            print(f"\n\n发生错误: {e}")
            print("请检查 ES 服务是否运行，以及网络连接是否正常。")
            import traceback
            traceback.print_exc()
            break


def app_gui() -> None:
    """
    Web GUI 模式（推荐使用）
    
    特点：
    - 类似 ChatGPT 的聊天界面
    - 支持流式输出
    - 多用户可以同时访问
    - 可以通过局域网或互联网分享
    """
    print("="*80)
    print("ES 增强版保险问答系统 - Web 界面模式")
    print("="*80)
    
    bot = init_es_agent_service()
    
    # 聊天机器人配置
    chatbot_config = {
        'prompt.suggestions': [
            '工伤保险和雇主险有什么区别？',
            '雇主责任险的优势是什么？',
            '施工保的适用范围有哪些？',
            '平安商业综合责任保险主要保障哪些风险？',
            '企业团体意外险适合什么场景？',
        ],
        'verbose': True,  # 显示详细信息
    }
    
    # 获取本机 IP 地址
    import socket
    try:
        hostname = socket.gethostname()
        local_ip = socket.gethostbyname(hostname)
    except:
        local_ip = "127.0.0.1"
    
    # 启动 Web UI
    print("\n" + "="*80)
    print("🌐 Web 界面已启动！")
    print("="*80)
    print(f"\n📍 本机访问地址:")
    print(f"   http://127.0.0.1:7860")
    print(f"   http://localhost:7860")
    print(f"\n📍 局域网访问地址 (同事使用):")
    print(f"   http://{local_ip}:7860")
    print(f"\n💡 提示:")
    print(f"   - 在浏览器中复制上述地址即可访问")
    print(f"   - 同事请使用局域网访问地址")
    print(f"   - 按 Ctrl+C 停止服务")
    print("\n" + "="*80 + "\n")
    
    WebUI(bot, chatbot_config=chatbot_config).run(
        server_name="0.0.0.0",  # 允许局域网访问
        server_port=7860,       # 端口号
        share=False,            # 不创建公共链接（更安全）
        show_error=True         # 显示错误信息
    )


if __name__ == '__main__':
    import sys
    
    # 根据命令行参数选择模式
    if len(sys.argv) > 1 and sys.argv[1] in ['tui', '--tui', '-t']:
        # 终端模式
        app_tui()
    else:
        # 默认使用 Web GUI 模式
        app_gui()
