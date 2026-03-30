"""
搜索 API 路由
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import time

from app.services.embedder import embedding_service
from app.supabase_client import supabase_service

router = APIRouter(prefix="/search", tags=["search"])


class SearchRequest(BaseModel):
    """搜索请求"""
    query: str
    limit: int = 10
    threshold: float = 0.5  # 相似度阈值
    filters: Optional[Dict[str, Any]] = None  # {platform: "x", author: "xxx"}


class SearchResult(BaseModel):
    """搜索结果"""
    id: int
    score: float
    platform: str
    post_id: str
    author: Optional[str]
    title: Optional[str]
    content_preview: Optional[str]
    url: str
    likes: int
    retweets: int
    views: int
    fetched_at: str


class SearchResponse(BaseModel):
    """搜索响应"""
    results: List[SearchResult]
    total: int
    query: str
    embedding_time_ms: float
    search_time_ms: float


@router.post("", response_model=SearchResponse)
async def semantic_search(request: SearchRequest):
    """
    语义搜索

    使用 OpenAI Embeddings + pgvector 进行相似度搜索
    """
    # 1. 生成查询向量
    embed_start = time.time()
    query_embedding = await embedding_service.generate_embedding(request.query)
    embed_time = (time.time() - embed_start) * 1000

    if not query_embedding:
        raise HTTPException(status_code=500, detail="生成查询向量失败")

    # 2. 向量搜索
    search_start = time.time()

    filters = request.filters or {}
    results = await supabase_service.search_similar_documents(
        query_embedding=query_embedding,
        threshold=request.threshold,
        limit=request.limit,
        platform=filters.get("platform"),
        author=filters.get("author")
    )

    search_time = (time.time() - search_start) * 1000

    # 3. 格式化结果
    search_results = []
    for item in results:
        search_results.append(SearchResult(
            id=item.get("id"),
            score=item.get("similarity", 0),
            platform=item.get("platform"),
            post_id=item.get("post_id"),
            author=item.get("author"),
            title=item.get("title"),
            content_preview=item.get("content_preview"),
            url=item.get("url"),
            likes=item.get("likes", 0),
            retweets=item.get("retweets", 0),
            views=item.get("views", 0),
            fetched_at=str(item.get("fetched_at"))
        ))

    return SearchResponse(
        results=search_results,
        total=len(search_results),
        query=request.query,
        embedding_time_ms=embed_time,
        search_time_ms=search_time
    )


@router.get("/similar/{document_id}")
async def find_similar_documents(
    document_id: int,
    limit: int = 5,
    threshold: float = 0.6
):
    """
    查找相似文档

    基于指定文档的内容查找相似文档
    """
    # 1. 获取文档向量
    # 这里简化处理，实际需要查询 documents 表获取 embedding
    # 由于 embedding 通常很大，可能不应该直接返回

    return {
        "message": "实现中：需要先从数据库获取文档向量，然后搜索相似文档",
        "document_id": document_id,
        "limit": limit
    }