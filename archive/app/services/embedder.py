"""
OpenAI 向量化服务
生成文本向量并存储到 Supabase
"""
from openai import AsyncOpenAI
from typing import List, Optional
from app.config import settings


class EmbeddingService:
    """OpenAI 向量化服务"""

    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_EMBEDDING_MODEL
        self.dimension = 1536  # text-embedding-3-small

    async def generate_embedding(self, text: str) -> Optional[List[float]]:
        """
        生成文本向量

        Args:
            text: 输入文本

        Returns:
            1536维向量或 None
        """
        if not text or not text.strip():
            return None

        try:
            # 截断超长文本 (OpenAI 限制约 8000 tokens)
            if len(text) > 8000:
                text = text[:8000]

            response = await self.client.embeddings.create(
                model=self.model,
                input=text
            )

            return response.data[0].embedding
        except Exception as e:
            print(f"生成向量失败: {e}")
            return None

    async def generate_embeddings_batch(
        self,
        texts: List[str],
        batch_size: int = 100
    ) -> List[Optional[List[float]]]:
        """
        批量生成向量

        Args:
            texts: 文本列表
            batch_size: 每批处理数量

        Returns:
            向量列表
        """
        results = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            batch = [t[:8000] if len(t) > 8000 else t for t in batch if t and t.strip()]

            if not batch:
                results.extend([None] * len(batch))
                continue

            try:
                response = await self.client.embeddings.create(
                    model=self.model,
                    input=batch
                )

                embeddings = [item.embedding for item in response.data]
                results.extend(embeddings)

            except Exception as e:
                print(f"批量生成向量失败: {e}")
                results.extend([None] * len(batch))

        return results

    def truncate_text_for_embedding(self, text: str, max_tokens: int = 8000) -> str:
        """
        截断文本以适应向量模型限制

        简单估算: 1 token ≈ 4 个字符 (英文) 或 1-2 个中文字符
        保守策略: 8000 tokens ≈ 6000 字符
        """
        if len(text) <= 6000:
            return text

        # 保留开头和结尾的重要信息
        # 开头保留更多内容 (通常包含标题和主要内容)
        head_len = 4000
        tail_len = 2000

        return text[:head_len] + "\n\n...\n\n" + text[-tail_len:]


# 全局向量化服务实例
embedding_service = EmbeddingService()