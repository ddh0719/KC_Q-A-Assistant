"""
为现有文档添加向量数据
批量生成向量并更新到 ES
"""

import os
import time
from elasticsearch import Elasticsearch, helpers
from openai import OpenAI
import urllib3

# 禁用 SSL 警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ES 连接配置
ES_CONFIG = {
    'host': 'localhost',
    'port': 9200,
    'username': 'elastic',
    'password': 'N4vK*Nqi-Ctr7K=ALm2L',
    'index': 'company_docs'
}

# Embedding 配置
EMBEDDING_CONFIG = {
    'model': 'text-embedding-v4',
    'dimensions': 1024,
    'api_key': os.getenv('DASHSCOPE_API_KEY'),
    'base_url': 'https://dashscope.aliyuncs.com/compatible-mode/v1'
}

def get_es_client():
    """创建 ES 客户端连接"""
    client = Elasticsearch(
        [{'host': ES_CONFIG['host'], 'port': ES_CONFIG['port'], 'scheme': 'https'}],
        basic_auth=(ES_CONFIG['username'], ES_CONFIG['password']),
        verify_certs=False,
        ssl_show_warn=False
    )
    return client

def get_embedding_client():
    """创建 Embedding 客户端"""
    client = OpenAI(
        api_key=EMBEDDING_CONFIG['api_key'],
        base_url=EMBEDDING_CONFIG['base_url']
    )
    return client

def get_embedding(text: str) -> list:
    """
    生成文本的向量表示
    """
    client = get_embedding_client()
    
    try:
        # 截断过长的文本（API 限制）
        if len(text) > 8000:
            text = text[:8000]
        
        response = client.embeddings.create(
            model=EMBEDDING_CONFIG['model'],
            input=text,
            dimensions=EMBEDDING_CONFIG['dimensions'],
            encoding_format="float"
        )
        
        return response.data[0].embedding
        
    except Exception as e:
        print(f"  ❌ Embedding 生成失败: {e}")
        return []

def get_all_documents():
    """
    获取所有文档
    """
    client = get_es_client()
    index_name = ES_CONFIG['index']
    
    print("正在获取所有文档...")
    
    # 查询所有文档
    query = {
        "query": {"match_all": {}},
        "_source": ["content", "file_name"],
        "size": 10000  # 假设文档不超过10000条
    }
    
    response = client.search(index=index_name, body=query)
    
    total = response['hits']['total']['value']
    print(f"✓ 找到 {total} 个文档需要处理")
    
    return response['hits']['hits']

def update_documents_with_vectors(hits):
    """
    为每个文档生成向量并更新
    """
    client = get_es_client()
    index_name = ES_CONFIG['index']
    
    total = len(hits)
    success_count = 0
    failed_count = 0
    
    print("\n" + "="*80)
    print("开始生成向量数据...")
    print("="*80)
    
    for i, hit in enumerate(hits, 1):
        doc_id = hit['_id']
        source = hit['_source']
        content = source.get('content', '')
        file_name = source.get('file_name', 'unknown')
        
        print(f"\n[{i}/{total}] 处理文档: {file_name} (ID: {doc_id})")
        
        if not content or len(content.strip()) == 0:
            print("  ⚠️ 内容为空，跳过")
            failed_count += 1
            continue
        
        # 生成向量
        print("  正在生成向量...")
        vector = get_embedding(content)
        
        if not vector:
            print("  ❌ 向量生成失败，跳过")
            failed_count += 1
            continue
        
        # 更新文档
        print(f"  正在更新文档 (向量维度: {len(vector)})...")
        try:
            client.update(
                index=index_name,
                id=doc_id,
                body={
                    "doc": {
                        "content_vector": vector
                    }
                }
            )
            print("  ✓ 更新成功")
            success_count += 1
            
        except Exception as e:
            print(f"  ❌ 更新失败: {e}")
            failed_count += 1
        
        # API 限流控制（避免请求过快）
        if i < total:
            time.sleep(0.5)
        
        # 每 10 个文档显示一次进度汇总
        if i % 10 == 0:
            print(f"\n{'─'*80}")
            print(f"进度: {i}/{total} | 成功: {success_count} | 失败: {failed_count}")
            print(f"{'─'*80}")
    
    return success_count, failed_count

def verify_vector_coverage():
    """
    验证向量覆盖率
    """
    print("\n" + "="*80)
    print("验证向量数据覆盖率...")
    print("="*80)
    
    client = get_es_client()
    index_name = ES_CONFIG['index']
    
    # 统计有向量的文档数
    query = {
        "query": {
            "exists": {
                "field": "content_vector"
            }
        }
    }
    
    response = client.search(index=index_name, body=query)
    vector_count = response['hits']['total']['value']
    
    # 统计总文档数
    total_query = {
        "query": {"match_all": {}}
    }
    total_response = client.search(index=index_name, body=total_query)
    total_count = total_response['hits']['total']['value']
    
    print(f"\n✓ 向量覆盖率: {vector_count}/{total_count} ({vector_count/total_count*100:.1f}%)")
    
    return vector_count, total_count

if __name__ == '__main__':
    print("="*80)
    print("步骤 2: 为现有文档生成并添加向量数据")
    print("="*80)
    
    # 检查 API Key
    if not EMBEDDING_CONFIG['api_key']:
        print("❌ 错误: 未设置 DASHSCOPE_API_KEY 环境变量")
        print("请设置: $env:DASHSCOPE_API_KEY=\"your-api-key\"")
        exit(1)
    
    # 获取所有文档
    hits = get_all_documents()
    
    if not hits:
        print("❌ 没有找到文档")
        exit(1)
    
    # 更新文档
    start_time = time.time()
    success_count, failed_count = update_documents_with_vectors(hits)
    end_time = time.time()
    
    # 验证
    vector_count, total_count = verify_vector_coverage()
    
    # 总结
    print("\n" + "="*80)
    print("处理完成！")
    print("="*80)
    print(f"总文档数: {total_count}")
    print(f"成功处理: {success_count}")
    print(f"失败: {failed_count}")
    print(f"耗时: {end_time - start_time:.1f} 秒")
    print(f"平均速度: {(end_time - start_time)/max(success_count, 1):.1f} 秒/文档")
    print("="*80)
    
    if vector_count == total_count:
        print("\n✓ 所有文档已成功添加向量数据！")
        print("现在可以使用混合检索功能: python es_agent_vector_gui.py")
    else:
        print(f"\n⚠️ 部分文档向量生成失败 ({total_count - vector_count} 个)")
        print("可以重新运行此脚本处理失败的文档")
