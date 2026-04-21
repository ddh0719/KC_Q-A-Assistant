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
Elasticsearch 向量检索工具
使用 Qwen3-Embedding 进行语义向量搜索
"""

from typing import Dict, Optional, Union

from qwen_agent.tools.base import BaseTool, register_tool


@register_tool('es_vector_search')
class ESVectorSearch(BaseTool):
    """基于 Elasticsearch 的向量检索工具（语义搜索）"""
    
    description = "使用向量相似度在 Elasticsearch 中搜索语义相关的内容。支持语义理解，不局限于关键词匹配。"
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
            },
            'use_hybrid': {
                'description': '是否使用混合检索（关键词+向量），默认为True',
                'type': 'boolean',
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
        self.embedding_model = self.cfg.get('embedding_model', 'text-embedding-v4')
        self.embedding_dimensions = self.cfg.get('embedding_dimensions', 1024)
        self.use_hybrid = self.cfg.get('use_hybrid', True)
        
        # 延迟初始化
        self._es_client = None
        self._embedding_client = None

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

    def _get_embedding_client(self):
        """获取或创建 Embedding 客户端"""
        if self._embedding_client is None:
            import os
            from openai import OpenAI
            
            self._embedding_client = OpenAI(
                api_key=os.getenv("DASHSCOPE_API_KEY"),
                base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
            )
        return self._embedding_client

    def get_embedding(self, text: str) -> list:
        """
        使用 Qwen3-Embedding 将文本转换为向量
        
        Args:
            text: 输入文本
        
        Returns:
            向量表示（list of floats）
        """
        client = self._get_embedding_client()
        
        try:
            response = client.embeddings.create(
                model=self.embedding_model,
                input=text,
                dimensions=self.embedding_dimensions,
                encoding_format="float"
            )
            return response.data[0].embedding
        except Exception as e:
            print(f"Embedding 生成失败: {e}")
            return []

    def vector_search(self, query: str, index_name: str = None, size: int = None) -> list:
        """
        纯向量检索（语义搜索）
        
        优点：理解语义，不局限于字面匹配
        缺点：可能召回不相关内容
        """
        index_name = index_name or self.default_index
        size = size or self.default_size
        
        es_client = self._get_es_client()
        
        # 将查询转换为向量
        query_vector = self.get_embedding(query)
        if not query_vector:
            print("无法生成查询向量，返回空结果")
            return []
        
        try:
            # 使用 kNN 向量搜索
            response = es_client.search(
                index=index_name,
                knn={
                    "field": "content_vector",  # ES 中存储向量的字段
                    "query_vector": query_vector,
                    "k": size,
                    "num_candidates": size * 2
                },
                size=size
            )
            
            return self._format_results(response['hits']['hits'], search_type='vector')
            
        except Exception as e:
            print(f"向量搜索失败: {e}")
            print("提示：请确保 ES 索引中包含 content_vector 字段且已配置为 dense_vector 类型")
            return []

    def hybrid_search(self, query: str, index_name: str = None, size: int = None) -> list:
        """
        混合检索（关键词 + 向量）- 手动合并结果
        
        注意：由于 ES Basic 许可证不支持 RRF，我们手动合并两种结果
        """
        index_name = index_name or self.default_index
        size = size or self.default_size
        
        es_client = self._get_es_client()
        
        # 生成向量
        query_vector = self.get_embedding(query)
        if not query_vector:
            # 降级为纯关键词搜索
            print("向量生成失败，降级为关键词搜索")
            return self.keyword_search(query, index_name, size)
        
        try:
            # 1. 执行关键词检索
            keyword_response = es_client.search(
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
            keyword_hits = keyword_response['hits']['hits']
            
            # 2. 执行向量检索
            vector_response = es_client.search(
                index=index_name,
                knn={
                    "field": "content_vector",
                    "query_vector": query_vector,
                    "k": size,
                    "num_candidates": size * 2
                },
                size=size
            )
            vector_hits = vector_response['hits']['hits']
            
            # 3. 手动合并结果（去重 + 重新排序）
            merged_results = self._merge_results(keyword_hits, vector_hits, size)
            
            return self._format_results(merged_results, search_type='hybrid')
            
        except Exception as e:
            print(f"混合搜索失败: {e}")
            # 降级策略
            print("尝试降级为纯向量搜索...")
            return self.vector_search(query, index_name, size)
    
    def _merge_results(self, keyword_hits: list, vector_hits: list, size: int) -> list:
        """
        手动合并关键词和向量检索结果
        
        策略：
        1. 去重（同一文档只保留最高分）
        2. 综合评分（关键词分数 + 向量分数）
        3. 排序返回前 size 个
        """
        merged = {}
        
        # 处理关键词结果
        for hit in keyword_hits:
            doc_id = hit['_id']
            score = hit.get('_score', 0)
            # 归一化到 0-1 范围
            normalized_score = min(score / 20.0, 1.0)  # ES 关键词分数通常较高
            
            merged[doc_id] = {
                'hit': hit,
                'keyword_score': normalized_score,
                'vector_score': 0.0,
                'combined_score': normalized_score
            }
        
        # 处理向量结果
        for hit in vector_hits:
            doc_id = hit['_id']
            # kNN 分数已经是 0-1 范围
            vector_score = hit.get('_score', 0)
            
            if doc_id in merged:
                # 文档已在关键词结果中，综合评分
                merged[doc_id]['vector_score'] = vector_score
                # 综合评分：关键词权重 40%，向量权重 60%
                merged[doc_id]['combined_score'] = (
                    merged[doc_id]['keyword_score'] * 0.4 + 
                    vector_score * 0.6
                )
            else:
                # 新文档，只考虑向量分数
                merged[doc_id] = {
                    'hit': hit,
                    'keyword_score': 0.0,
                    'vector_score': vector_score,
                    'combined_score': vector_score * 0.6  # 向量单独命中的给予权重
                }
        
        # 按综合分数排序
        sorted_results = sorted(
            merged.values(),
            key=lambda x: x['combined_score'],
            reverse=True
        )
        
        # 返回前 size 个
        return [item['hit'] for item in sorted_results[:size]]

    def keyword_search(self, query: str, index_name: str = None, size: int = None) -> list:
        """
        纯关键词检索（全文搜索）
        
        优点：精准匹配关键词
        缺点：无法理解语义
        """
        index_name = index_name or self.default_index
        size = size or self.default_size
        
        es_client = self._get_es_client()
        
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
            
            return self._format_results(response['hits']['hits'], search_type='keyword')
            
        except Exception as e:
            print(f"关键词搜索失败: {e}")
            return []

    def _format_results(self, hits: list, search_type: str = 'keyword') -> list:
        """
        格式化 ES 搜索结果
        """
        results = []
        for hit in hits:
            source = hit['_source']
            result = {
                'url': source.get('file_name', ''),
                'text': [source.get('content', '')],
                'score': hit.get('_score', 0),
                'search_type': search_type  # 标记搜索类型
            }
            results.append(result)
        return results

    def search(self, query: str, index_name: str = None, size: int = None, use_hybrid: bool = None) -> list:
        """
        智能搜索：根据配置选择检索策略
        
        Args:
            query: 查询文本
            index_name: ES 索引名称
            size: 返回结果数量
            use_hybrid: 是否使用混合检索（默认使用实例配置）
        
        Returns:
            检索到的文档列表
        """
        use_hybrid = use_hybrid if use_hybrid is not None else self.use_hybrid
        
        if use_hybrid:
            print(f"🔍 使用混合检索（关键词+向量）: {query}")
            return self.hybrid_search(query, index_name, size)
        else:
            print(f"🔍 使用向量检索: {query}")
            return self.vector_search(query, index_name, size)

    def call(self, params: Union[str, dict], **kwargs) -> list:
        """
        向量检索工具的调用接口
        
        Args:
            params: 包含 query 参数的字典或JSON字符串
        
        Returns:
            检索到的文档列表
        """
        params = self._verify_json_format_args(params)
        query = params.get('query', '')
        index_name = params.get('index_name', self.default_index)
        size = params.get('size', self.default_size)
        use_hybrid = params.get('use_hybrid', self.use_hybrid)
        
        if not query:
            return []
        
        return self.search(query=query, index_name=index_name, size=size, use_hybrid=use_hybrid)
