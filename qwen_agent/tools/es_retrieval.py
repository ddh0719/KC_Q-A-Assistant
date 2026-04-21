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
Elasticsearch 检索工具
替代内置的 retrieval 工具，使用 ES 进行搜索
"""

from typing import Dict, Optional, Union

import json5

from qwen_agent.tools.base import BaseTool, register_tool


@register_tool('es_retrieval')
class ESRetrieval(BaseTool):
    """基于 Elasticsearch 的检索工具"""
    
    description = "从 Elasticsearch 索引中检索与问题相关的内容。输入查询问题，返回相关文档片段。"
    parameters = {
        'type': 'object',
        'properties': {
            'query': {
                'description': '用户的问题或查询内容',
                'type': 'string',
            },
            'index_name': {
                'description': 'ES索引名称，默认为 insurance_docs',
                'type': 'string',
            },
            'size': {
                'description': '返回结果数量，默认为10',
                'type': 'integer',
            }
        },
        'required': ['query'],
    }

    def __init__(self, cfg: Optional[Dict] = None):
        super().__init__(cfg)
        self.es_host = self.cfg.get('es_host', 'localhost')
        self.es_port = self.cfg.get('es_port', 9200)
        self.es_username = self.cfg.get('es_username', 'elastic')
        self.es_password = self.cfg.get('es_password', 'N4vK*Nqi-Ctr7K=ALm2L')
        self.default_index = self.cfg.get('default_index', 'insurance_docs')
        self.default_size = self.cfg.get('default_size', 10)
        
        # 延迟导入 elasticsearch，避免依赖问题
        self._es_client = None

    def _get_es_client(self):
        """获取或创建 ES 客户端连接"""
        if self._es_client is None:
            from elasticsearch import Elasticsearch
            import urllib3
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
            
            self._es_client = Elasticsearch(
                [{'host': self.es_host, 'port': self.es_port, 'scheme': 'https'}],
                basic_auth=(self.es_username, self.es_password),
                verify_certs=False,
                ssl_show_warn=False
            )
        return self._es_client

    def extract_keywords(self, query: str) -> list:
        """
        从查询中提取关键词（改进版）
        """
        import re
        
        # 先移除停用词和标点符号
        stop_words = ['和', '与', '及', '的', '了', '是', '在', '有', '吗', '什么', '？', '，', '。', '、', '；', '：',
                      '"', '"', '\'', '\'', '（', '）', '【', '】', '《', '》']
        cleaned_query = query
        for word in stop_words:
            cleaned_query = cleaned_query.replace(word, ' ')
        
        # 按空格分割成词组
        words = cleaned_query.split()
        
        # 对每个词组，提取其中的中文词汇（2-6个字符）
        keywords = []
        seen = set()
        
        for word in words:
            # 提取所有2-6个字符的中文词组
            chinese_parts = re.findall(r'[\u4e00-\u9fff]{2,6}', word)
            for part in chinese_parts:
                if part not in seen:
                    keywords.append(part)
                    seen.add(part)
            
            # 也提取英文词
            english_parts = re.findall(r'[a-zA-Z_0-9]+', word)
            for part in english_parts:
                if part not in seen:
                    keywords.append(part)
                    seen.add(part)
        
        # 如果没有提取到关键词，尝试按单字拆分（针对纯中文查询）
        if not keywords:
            single_chars = re.findall(r'[\u4e00-\u9fff]', query)
            # 组合相邻的字符形成2字词
            for i in range(len(single_chars) - 1):
                two_char = single_chars[i] + single_chars[i + 1]
                if two_char not in seen:
                    keywords.append(two_char)
                    seen.add(two_char)
                
        return keywords

    def search(self, query: str, index_name: str = None, size: int = None) -> list:
        """
        执行 ES 搜索
        """
        index_name = index_name or self.default_index
        size = size or self.default_size
        
        es_client = self._get_es_client()
        keywords = self.extract_keywords(query)
        
        if not keywords:
            # 如果没有提取到关键词，使用原始查询
            try:
                response = es_client.search(
                    index=index_name,
                    query={
                        "multi_match": {
                            "query": query,
                            "fields": ["content^2", "file_name"],
                            "type": "best_fields"
                        }
                    },
                    size=size
                )
                return self._format_results(response['hits']['hits'])
            except Exception as e:
                print(f"ES搜索失败: {e}")
                return []
        
        # 构建关键词查询
        should_clauses = []
        
        # 核心关键词 - 高权重
        if '工伤保险' in keywords:
            should_clauses.append({
                "match": {
                    "content": {
                        "query": "工伤保险",
                        "boost": 5
                    }
                }
            })
        
        if '雇主险' in keywords or '雇主责任险' in keywords:
            should_clauses.append({
                "match": {
                    "content": {
                        "query": "雇主责任险",
                        "boost": 5
                    }
                }
            })
        
        if '区别' in keywords or '对比' in keywords or '不同' in keywords:
            should_clauses.append({
                "match": {
                    "content": {
                        "query": "区别",
                        "boost": 3
                    }
                }
            })
        
        # 如果上述核心词没有覆盖到，添加其他关键词
        if not should_clauses:
            for keyword in keywords:
                should_clauses.append({
                    "match": {
                        "content": {
                            "query": keyword,
                            "boost": 1
                        }
                    }
                })
        
        try:
            response = es_client.search(
                index=index_name,
                query={
                    "bool": {
                        "should": should_clauses,
                        "minimum_should_match": 1
                    }
                },
                size=size
            )
            
            hits = response['hits']['hits']
            return self._format_results(hits)
            
        except Exception as e:
            print(f"ES搜索失败: {e}")
            return []

    def _format_results(self, hits: list) -> list:
        """
        格式化 ES 搜索结果
        """
        results = []
        for hit in hits:
            source = hit['_source']
            result = {
                'url': source.get('file_name', ''),
                'text': [source.get('content', '')],
                'score': hit.get('_score', 0)
            }
            results.append(result)
        return results

    def call(self, params: Union[str, dict], **kwargs) -> list:
        """
        ES 检索工具的调用接口
        
        Args:
            params: 包含 query 参数的字典或JSON字符串
        
        Returns:
            检索到的文档列表
        """
        params = self._verify_json_format_args(params)
        query = params.get('query', '')
        index_name = params.get('index_name', self.default_index)
        size = params.get('size', self.default_size)
        
        if not query:
            return []
        
        return self.search(query=query, index_name=index_name, size=size)
