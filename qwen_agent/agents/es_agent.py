# Copyright 2023 The Qwen team, Alibaba Group. All rights reserved.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#    http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""
集成 Elasticsearch 的增强版 Assistant Agent
"""

import copy
from typing import Dict, Iterator, List, Literal, Optional, Union

from qwen_agent.agents.assistant import Assistant, format_knowledge_to_source_and_content, KNOWLEDGE_SNIPPET, KNOWLEDGE_TEMPLATE
from qwen_agent.llm import BaseChatModel
from qwen_agent.llm.schema import CONTENT, DEFAULT_SYSTEM_MESSAGE, ROLE, SYSTEM, ContentItem, Message
from qwen_agent.log import logger
from qwen_agent.tools import BaseTool


class ESAgent(Assistant):
    """
    集成 Elasticsearch 的增强版 Assistant Agent
    
    核心改进：
    1. 使用 ES 检索替代内置的文件解析+关键词搜索
    2. 支持配置 ES 连接参数
    3. 保持原有的 Assistant 所有功能（工具调用、文件读取等）
    """

    def __init__(self,
                 function_list: Optional[List[Union[str, Dict, BaseTool]]] = None,
                 llm: Optional[Union[Dict, BaseChatModel]] = None,
                 system_message: Optional[str] = DEFAULT_SYSTEM_MESSAGE,
                 name: Optional[str] = None,
                 description: Optional[str] = None,
                 files: Optional[List[str]] = None,
                 rag_cfg: Optional[Dict] = None,
                 es_cfg: Optional[Dict] = None):
        """
        初始化 ES 增强版 Agent
        
        Args:
            function_list: 工具列表
            llm: LLM 配置
            system_message: 系统提示词
            name: Agent 名称
            description: Agent 描述
            files: 文件列表（可选，如果使用 ES 则不需要）
            rag_cfg: RAG 配置（可选）
            es_cfg: ES 配置字典，包含:
                - es_host: ES 主机地址（默认 localhost）
                - es_port: ES 端口（默认 9200）
                - es_username: ES 用户名（默认 elastic）
                - es_password: ES 密码
                - default_index: 默认索引名称（默认 insurance_docs）
                - default_size: 默认返回结果数（默认 10）
        """
        # 如果提供了 ES 配置，使用 ES 检索工具
        if es_cfg:
            # 创建 ES 检索工具配置
            es_retrieval_cfg = {
                'name': 'es_retrieval',
                **es_cfg
            }
            
            # 将 ES 检索工具添加到工具列表
            function_list = function_list or []
            function_list = [es_retrieval_cfg] + list(function_list)
        
        # 调用父类初始化
        super().__init__(
            function_list=function_list,
            llm=llm,
            system_message=system_message,
            name=name,
            description=description,
            files=files,
            rag_cfg=rag_cfg
        )
        
        self.es_cfg = es_cfg
        self._es_retrieval_tool = None

    def _get_es_retrieval_tool(self):
        """获取 ES 检索工具实例"""
        if self._es_retrieval_tool is None and self.es_cfg:
            from qwen_agent.tools.es_retrieval import ESRetrieval
            self._es_retrieval_tool = ESRetrieval(cfg=self.es_cfg)
        return self._es_retrieval_tool

    def _run(self,
             messages: List[Message],
             lang: Literal['en', 'zh'] = 'en',
             knowledge: str = '',
             **kwargs) -> Iterator[List[Message]]:
        """
        增强版问答流程
        
        优先使用 ES 检索（如果配置了 es_cfg），否则使用默认的文件检索
        """
        # 如果配置了 ES 且没有外部知识，使用 ES 检索
        if self.es_cfg and not knowledge:
            es_tool = self._get_es_retrieval_tool()
            if es_tool:
                # 提取用户问题
                user_question = messages[-1][CONTENT]
                if isinstance(user_question, list):
                    user_question = ' '.join([item.get('text', '') for item in user_question if isinstance(item, dict)])
                
                logger.info(f'使用 ES 检索，查询: {user_question}')
                
                # 执行 ES 检索
                retrieved_docs = es_tool.call(params={'query': user_question})
                
                if retrieved_docs:
                    # 格式化检索结果
                    knowledge = format_knowledge_to_source_and_content(retrieved_docs)
                    logger.debug(f'ES 检索到 {len(knowledge)} 个文档片段')
        
        # 调用父类的运行逻辑，父类会负责将 knowledge 添加到消息中
        return super()._run(messages=messages, lang=lang, knowledge=knowledge, **kwargs)
