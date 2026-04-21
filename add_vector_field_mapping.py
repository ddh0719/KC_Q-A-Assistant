"""
为 ES 索引添加向量字段映射
添加 content_vector 字段用于语义检索
"""

import os
from elasticsearch import Elasticsearch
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

def get_es_client():
    """创建 ES 客户端连接"""
    client = Elasticsearch(
        [{'host': ES_CONFIG['host'], 'port': ES_CONFIG['port'], 'scheme': 'https'}],
        basic_auth=(ES_CONFIG['username'], ES_CONFIG['password']),
        verify_certs=False,
        ssl_show_warn=False
    )
    return client

def add_vector_field_mapping():
    """
    为索引添加 content_vector 字段
    """
    print("="*80)
    print("步骤 1: 为 ES 索引添加向量字段映射")
    print("="*80)
    
    client = get_es_client()
    index_name = ES_CONFIG['index']
    
    # 检查索引是否存在
    if not client.indices.exists(index=index_name):
        print(f"❌ 索引 {index_name} 不存在！")
        return False
    
    print(f"✓ 找到索引: {index_name}")
    
    # 添加向量字段映射
    print("\n正在添加 content_vector 字段映射...")
    
    try:
        client.indices.put_mapping(
            index=index_name,
            body={
                "properties": {
                    "content_vector": {
                        "type": "dense_vector",
                        "dims": 1024,
                        "index": True,
                        "similarity": "cosine"  # 使用余弦相似度
                    }
                }
            }
        )
        
        print("✓ 向量字段映射添加成功！")
        
        # 验证映射
        mapping = client.indices.get_mapping(index=index_name)
        print(f"\n当前索引映射结构:")
        import json
        print(json.dumps(mapping[index_name]['mappings']['properties'], 
                        indent=2, ensure_ascii=False))
        
        return True
        
    except Exception as e:
        print(f"❌ 添加映射失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = add_vector_field_mapping()
    if success:
        print("\n" + "="*80)
        print("✓ 步骤 1 完成！接下来运行: python add_vectors_to_documents.py")
        print("="*80)
    else:
        print("\n❌ 操作失败，请检查 ES 服务是否正常运行")
