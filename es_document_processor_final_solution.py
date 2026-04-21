"""
最终版ES文档处理器 - 解决搜索问题
"""

import os
import re
from pathlib import Path
from elasticsearch import Elasticsearch
from elasticsearch.helpers import bulk


class ESProcessor:
    def __init__(self, host="localhost", port=9200, username="elastic", password="N4vK*Nqi-Ctr7K=ALm2L"):
        """
        初始化ES连接
        """
        self.es_host = host
        self.es_port = port
        self.username = username
        self.password = password
        
        # 连接到ES
        self.client = Elasticsearch(
            [{'host': host, 'port': port, 'scheme': 'https'}],
            basic_auth=(username, password),
            verify_certs=False,
            ssl_show_warn=False
        )
        
        # 测试连接
        try:
            if self.client.ping():
                print("SUCCESS: 成功连接到 Elasticsearch！")
            else:
                print("ERROR: 无法连接到 Elasticsearch")
        except Exception as e:
            print(f"ERROR: 连接失败: {e}")
    
    def create_index(self, index_name="company_docs", recreate=False):
        """
        创建ES索引
        """
        # 如果索引已存在且不需要重新创建，则跳过
        if self.client.indices.exists(index=index_name):
            if not recreate:
                print(f"INFO: 索引 '{index_name}' 已存在")
                return True
            else:
                print(f"DELETE: 删除现有索引 '{index_name}'")
                self.client.indices.delete(index=index_name)
        
        # 定义索引映射，使用标准分析器，稍后我们会改进搜索策略
        mapping = {
            "mappings": {
                "properties": {
                    "file_name": {
                        "type": "keyword"
                    },
                    "chunk_id": {
                        "type": "integer"
                    },
                    "content": {
                        "type": "text",
                        "analyzer": "standard",
                        "search_analyzer": "standard"
                    }
                }
            }
        }
        
        try:
            self.client.indices.create(index=index_name, body=mapping)
            print(f"SUCCESS: 索引 '{index_name}' 创建成功")
            return True
        except Exception as e:
            print(f"ERROR: 创建索引失败: {e}")
            return False
    
    def read_txt_file(self, file_path):
        """
        读取TXT文件内容
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            return content
        except UnicodeDecodeError:
            # 如果UTF-8解码失败，尝试其他编码
            try:
                with open(file_path, 'r', encoding='gbk') as f:
                    content = f.read()
                return content
            except UnicodeDecodeError:
                with open(file_path, 'r', encoding='latin-1') as f:
                    content = f.read()
                return content
    
    def read_pdf_file(self, file_path):
        """
        读取PDF文件内容
        """
        try:
            from pypdf import PdfReader
            reader = PdfReader(file_path)
            content = ""
            for page in reader.pages:
                content += page.extract_text() + "\n"
            return content
        except ImportError:
            print("WARNING: 未安装pypdf库，跳过PDF文件处理")
            return ""
        except Exception as e:
            print(f"WARNING: 读取PDF文件失败: {e}")
            return ""
    
    def chunk_text(self, text, chunk_size=500, overlap=50):
        """
        将文本分割成块（改进版：按问题和段落分块）
        """
        # 首先尝试按问题分块（Q1、Q2等）
        import re
        
        # 查找所有问题标记（Q1、Q2、Q3等）
        question_pattern = r'(?:^|\n)(Q\d+[：:].*?(?=\nQ\d+[：:]|$))'
        questions = re.findall(question_pattern, text, re.DOTALL)
        
        if questions and len(questions) > 1:
            # 如果找到了多个问题，按问题分块
            chunks = [q.strip() for q in questions if len(q.strip()) > 10]
            return chunks
        
        # 如果没有找到问题标记，使用原来的分块策略
        chunks = []
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]
            
            # 确保不在句子中间切断
            if end < len(text):
                # 找到最近的句子边界
                last_period = chunk.rfind('.')
                last_exclamation = chunk.rfind('!')
                last_question = chunk.rfind('?')
                last_space = chunk.rfind(' ')
                
                cut_point = max(last_period, last_exclamation, last_question, last_space)
                if cut_point > chunk_size // 2:  # 只有在合理位置才切割
                    chunk = text[start:start + cut_point + 1]
                    end = start + cut_point + 1
            
            chunks.append(chunk.strip())
            start = end - overlap if end - overlap > start else end
        
        return [chunk for chunk in chunks if len(chunk.strip()) > 10]  # 过滤掉太短的块
    
    def index_documents(self, docs_folder_path, index_name="company_docs"):
        """
        索引文档到ES
        """
        docs_path = Path(docs_folder_path)
        if not docs_path.exists():
            print(f"ERROR: 文档文件夹不存在: {docs_folder_path}")
            return False
        
        # 获取所有文档文件
        txt_files = list(docs_path.glob("*.txt"))
        pdf_files = list(docs_path.glob("*.pdf"))
        all_files = txt_files + pdf_files
        
        if not all_files:
            print("ERROR: 在文档文件夹中未找到任何TXT或PDF文件")
            return False
        
        print(f"INFO: 找到 {len(all_files)} 个文档文件")
        
        # 准备索引操作
        actions = []
        total_chunks = 0
        
        for file_path in all_files:
            print(f"PROCESSING: 处理文件: {file_path.name}")
            
            # 读取文件内容
            if file_path.suffix.lower() == '.txt':
                content = self.read_txt_file(str(file_path))
            elif file_path.suffix.lower() == '.pdf':
                content = self.read_pdf_file(str(file_path))
            else:
                continue  # 跳过不支持的文件类型
            
            if not content.strip():
                print(f"SKIPPED: 文件内容为空，跳过: {file_path.name}")
                continue
            
            # 分割文本
            chunks = self.chunk_text(content)
            print(f"CHUNKED: 文件分割为 {len(chunks)} 个块")
            
            # 为每个块创建索引操作
            for i, chunk in enumerate(chunks):
                action = {
                    "_index": index_name,
                    "_source": {
                        "file_name": file_path.name,
                        "chunk_id": i,
                        "content": chunk
                    }
                }
                actions.append(action)
                total_chunks += 1
        
        if actions:
            try:
                # 批量索引 - 使用options()替代过时的参数传递方式
                success_count, failed_items = bulk(
                    self.client.options(request_timeout=60),
                    actions
                )
                print(f"SUCCESS: 成功索引 {success_count} 个文档块")
                if failed_items:
                    print(f"WARNING: 有 {len(failed_items)} 个文档块索引失败")
                
                # 刷新索引，确保文档立即可搜索
                self.client.indices.refresh(index=index_name)
                print(f"INFO: 已刷新索引，文档立即可搜索")
                return True
            except Exception as e:
                print(f"ERROR: 批量索引失败: {e}")
                return False
        else:
            print("ERROR: 没有文档块需要索引")
            return False
    
    def extract_keywords(self, query):
        """
        从查询中提取关键词（改进版）
        """
        import re
        
        # 先移除停用词和标点符号
        stop_words = ['和', '与', '及', '的', '了', '是', '在', '有', '吗', '什么', '？', '，', '。', '、', '；', '：', 
                      '"', '"', '\'', '\'', '（', '）', '【', '】', '《', '》', '\s']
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
    
    def search(self, query, index_name="company_docs", size=10):
        """
        执行搜索（通用版：短语匹配 + 关键词匹配）
        """
        # 首先尝试提取关键词
        keywords = self.extract_keywords(query)
        
        print(f"DEBUG: 从查询 '{query}' 中提取到关键词: {keywords}")
        
        if keywords:
            # 策略1：使用短语匹配提高精准度
            search_body = {
                "query": {
                    "bool": {
                        "must": [
                            {
                                "match_phrase": {
                                    "content": query
                                }
                            }
                        ],
                        "should": [
                            {
                                "multi_match": {
                                    "query": query,
                                    "fields": ["content^2", "file_name"],
                                    "type": "best_fields"
                                }
                            }
                        ],
                        "minimum_should_match": 0
                    }
                },
                "size": size,
                "_source": ["file_name", "chunk_id", "content"],
                "highlight": {
                    "fields": {
                        "content": {
                            "fragment_size": 200,
                            "number_of_fragments": 1
                        }
                    }
                }
            }
            
            try:
                print(f"DEBUG: 执行短语匹配搜索")
                response = self.client.search(
                    index=index_name,
                    query=search_body["query"],
                    size=search_body["size"]
                )
                print(f"DEBUG: ES返回响应: {response['hits']['total']}")
                hits = response['hits']['hits']
                print(f"DEBUG: 找到 {len(hits)} 个hits")
                
                if hits:
                    results = []
                    for hit in hits:
                        source = hit['_source']
                        result = {
                            'file_name': source['file_name'],
                            'chunk_id': source['chunk_id'],
                            'content': source['content'],
                            'score': hit['_score']
                        }
                        # 如果有高亮显示，使用高亮内容
                        if 'highlight' in hit:
                            result['highlight'] = hit['highlight'].get('content', [''])[0]
                        results.append(result)
                    
                    return results
            except Exception as e:
                print(f"ERROR: 短语搜索失败: {e}")
            
            # 策略2：如果短语匹配失败，使用关键词匹配
            print(f"INFO: 短语匹配无结果，尝试关键词匹配...")
            
            # 构建通用的关键词查询
            should_clauses = []
            for keyword in keywords:
                should_clauses.append({
                    "match": {
                        "content": {
                            "query": keyword,
                            "boost": 1
                        }
                    }
                })
            
            search_body = {
                "query": {
                    "bool": {
                        "should": should_clauses,
                        "minimum_should_match": 1
                    }
                },
                "size": size,
                "_source": ["file_name", "chunk_id", "content"]
            }
            
            try:
                print(f"DEBUG: 执行关键词匹配搜索")
                response = self.client.search(
                    index=index_name,
                    query=search_body["query"],
                    size=search_body["size"]
                )
                print(f"DEBUG: ES返回响应: {response['hits']['total']}")
                hits = response['hits']['hits']
                print(f"DEBUG: 找到 {len(hits)} 个hits")
                
                # 返回所有相关结果
                results = []
                for hit in hits:
                    source = hit['_source']
                    result = {
                        'file_name': source['file_name'],
                        'chunk_id': source['chunk_id'],
                        'content': source['content'],
                        'score': hit['_score']
                    }
                    results.append(result)
                
                print(f"DEBUG: 找到 {len(results)} 个相关结果")
                return results
            except Exception as e:
                print(f"ERROR: 关键词搜索失败: {e}")
                import traceback
                traceback.print_exc()
                return []
        else:
            # 如果没有提取到关键词，使用原始查询
            search_body = {
                "query": {
                    "multi_match": {
                        "query": query,
                        "fields": ["content^2", "file_name"],
                        "type": "best_fields"
                    }
                },
                "size": size,
                "_source": ["file_name", "chunk_id", "content"]
            }
        
        try:
            response = self.client.search(
                index=index_name,
                query=search_body["query"],
                size=search_body["size"]
            )
            hits = response['hits']['hits']
            
            results = []
            for hit in hits:
                source = hit['_source']
                result = {
                    'file_name': source['file_name'],
                    'chunk_id': source['chunk_id'],
                    'content': source['content'],
                    'score': hit['_score']
                }
                results.append(result)
            
            return results
        except Exception as e:
            print(f"ERROR: 搜索失败: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def search_with_fallback(self, query, index_name="company_docs", size=10):
        """
        带有后备策略的搜索（通用版）
        """
        # 首先尝试正常搜索
        results = self.search(query, index_name, size)
        
        if not results:
            print("INFO: 正常搜索未找到结果，尝试后备策略...")
            # 尝试使用单个关键词搜索
            keywords = self.extract_keywords(query)
            for keyword in keywords:
                if len(keyword) >= 1:  # 只要不是空的就尝试
                    try:
                        response = self.client.search(
                            index=index_name,
                            query={
                                "multi_match": {
                                    "query": keyword,
                                    "fields": ["content^2", "file_name"],
                                    "type": "best_fields"
                                }
                            },
                            size=size
                        )
                        hits = response['hits']['hits']
                        
                        results = []
                        for hit in hits:
                            source = hit['_source']
                            result = {
                                'file_name': source['file_name'],
                                'chunk_id': source['chunk_id'],
                                'content': source['content'],
                                'score': hit['_score']
                            }
                            results.append(result)
                        
                        if results:
                            print(f"INFO: 使用后备关键词 '{keyword}' 找到 {len(results)} 个结果")
                            break
                    except Exception as e:
                        print(f"ERROR: 后备搜索失败: {e}")
        
        return results


def main():
    # 创建ES处理器实例
    es_processor = ESProcessor()
    
    # 创建索引
    index_name = "company_docs"
    es_processor.create_index(index_name=index_name, recreate=True)
    
    # 索引文档
    docs_folder = "docs"
    es_processor.index_documents(docs_folder, index_name=index_name)
    
    # 执行测试搜索
    search_query = "RNA-seq项目的样品采集需要注意什么？"
    print(f"")
    print(f"SEARCH: 测试搜索查询: {search_query}")
    results = es_processor.search_with_fallback(search_query, index_name=index_name)
    
    print(f"")
    print(f"RESULTS: 搜索结果 ({len(results)} 个匹配项):")
    print("="*80)
    if results:
        for i, result in enumerate(results, 1):
            print(f"")
            print(f"{i}. 文件: {result['file_name']} (块 {result['chunk_id']}) [相关度: {result['score']:.2f}]")
            # 处理内容中的特殊字符，避免编码错误
            content_preview = result['content'][:200]
            # 移除可能导致编码问题的特殊字符
            content_preview = content_preview.replace('\u2022', '-').replace('\u2014', '-').replace('\u2013', '-')
            print(f"   内容预览: {content_preview}...")
            print("-" * 80)
        
        print(f"\nSUMMARY: 成功找到 {len(results)} 个相关文档！")
    else:
        print("")
        print("未找到相关结果")


if __name__ == "__main__":
    main()
