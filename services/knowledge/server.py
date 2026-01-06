"""
Knowledge Base Service gRPC Server
Compounding memory and learning loop
"""
import asyncio
import json
import os
import uuid
from concurrent import futures
from typing import Dict, List, Any, Optional

import grpc
from grpc import aio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
import structlog

structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ]
)
logger = structlog.get_logger()


class EmbeddingClient:
    """Client for generating embeddings"""
    
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.model = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
        self._client = None
    
    @property
    def client(self):
        if self._client is None and self.api_key:
            from openai import AsyncOpenAI
            self._client = AsyncOpenAI(api_key=self.api_key)
        return self._client
    
    async def embed(self, text: str) -> Optional[List[float]]:
        """Generate embedding for text"""
        if not self.client:
            return None
        
        try:
            response = await self.client.embeddings.create(
                input=text,
                model=self.model
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error("embedding_error", error=str(e))
            return None


class KnowledgeServicer:
    """gRPC Knowledge Base Service Implementation"""
    
    def __init__(self, db_url: str, redis_url: str):
        self.db_url = db_url
        self.redis_url = redis_url
        self.engine = create_async_engine(db_url, echo=False)
        self.session_factory = async_sessionmaker(self.engine, class_=AsyncSession, expire_on_commit=False)
        self.embedder = EmbeddingClient()
    
    async def StoreLearning(self, request, context):
        """Store a new learning/insight"""
        title = request.title if hasattr(request, 'title') else "Untitled Learning"
        description = request.description if hasattr(request, 'description') else ""
        category = request.category if hasattr(request, 'category') else "TITLE_FORMULA"
        tags = list(request.tags) if hasattr(request, 'tags') else []
        impact_score = request.impact_score if hasattr(request, 'impact_score') else 0.5
        
        logger.info("store_learning", title=title, category=category)
        
        learning_id = str(uuid.uuid4())
        
        # Generate embedding
        embedding_text = f"{title} {description}"
        embedding = await self.embedder.embed(embedding_text)
        
        async with self.session_factory() as session:
            if embedding:
                await session.execute(
                    """
                    INSERT INTO learnings (id, title, description, category, tags, impact_score, status, embedding)
                    VALUES (:id, :title, :description, :category, :tags, :impact_score, 'hypothesis', :embedding)
                    """,
                    {
                        "id": learning_id,
                        "title": title,
                        "description": description,
                        "category": category,
                        "tags": tags,
                        "impact_score": impact_score,
                        "embedding": embedding
                    }
                )
            else:
                await session.execute(
                    """
                    INSERT INTO learnings (id, title, description, category, tags, impact_score, status)
                    VALUES (:id, :title, :description, :category, :tags, :impact_score, 'hypothesis')
                    """,
                    {
                        "id": learning_id,
                        "title": title,
                        "description": description,
                        "category": category,
                        "tags": tags,
                        "impact_score": impact_score
                    }
                )
            await session.commit()
            
            return {
                "id": learning_id,
                "title": title,
                "description": description,
                "category": category,
                "tags": tags,
                "impact_score": impact_score,
                "status": "HYPOTHESIS"
            }
    
    async def GetLearning(self, request, context):
        """Get learning by ID"""
        learning_id = request.learning_id if hasattr(request, 'learning_id') else None
        
        async with self.session_factory() as session:
            result = await session.execute(
                "SELECT * FROM learnings WHERE id = :id",
                {"id": learning_id}
            )
            learning = result.fetchone()
            
            if not learning:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                return
            
            return {
                "id": str(learning.id),
                "title": learning.title,
                "description": learning.description,
                "category": learning.category,
                "tags": learning.tags or [],
                "impact_score": learning.impact_score,
                "times_validated": learning.times_validated or 0,
                "status": learning.status
            }
    
    async def SearchLearnings(self, request, context):
        """Search learnings"""
        category = request.category if hasattr(request, 'category') else None
        tags = list(request.tags) if hasattr(request, 'tags') else []
        page = request.pagination.page if hasattr(request, 'pagination') and request.pagination else 1
        page_size = request.pagination.page_size if hasattr(request, 'pagination') and request.pagination else 20
        offset = (page - 1) * page_size
        
        async with self.session_factory() as session:
            query = "SELECT * FROM learnings WHERE 1=1"
            params = {"limit": page_size, "offset": offset}
            
            if category:
                query += " AND category = :category"
                params["category"] = category
            
            query += " ORDER BY impact_score DESC, created_at DESC LIMIT :limit OFFSET :offset"
            
            result = await session.execute(query, params)
            learnings = result.fetchall()
            
            count_result = await session.execute("SELECT COUNT(*) FROM learnings")
            total = count_result.scalar()
            
            return {
                "learnings": [
                    {
                        "id": str(l.id),
                        "title": l.title,
                        "category": l.category,
                        "impact_score": l.impact_score,
                        "status": l.status
                    }
                    for l in learnings
                ],
                "pagination": {
                    "total_items": total,
                    "total_pages": (total + page_size - 1) // page_size,
                    "current_page": page,
                    "page_size": page_size
                }
            }
    
    async def StoreTemplate(self, request, context):
        """Store a content template"""
        name = request.name if hasattr(request, 'name') else "Untitled Template"
        template_type = request.template_type if hasattr(request, 'template_type') else "TITLE_TEMPLATE"
        template_text = request.template_text if hasattr(request, 'template_text') else ""
        variables = list(request.variables) if hasattr(request, 'variables') else []
        
        template_id = str(uuid.uuid4())
        
        # Generate embedding
        embedding = await self.embedder.embed(f"{name} {template_text}")
        
        async with self.session_factory() as session:
            await session.execute(
                """
                INSERT INTO templates (id, name, template_type, template_text, variables)
                VALUES (:id, :name, :template_type, :template_text, :variables)
                """,
                {
                    "id": template_id,
                    "name": name,
                    "template_type": template_type,
                    "template_text": template_text,
                    "variables": variables
                }
            )
            await session.commit()
            
            return {
                "id": template_id,
                "name": name,
                "template_type": template_type,
                "template_text": template_text,
                "variables": variables,
                "effectiveness_score": 0.0,
                "times_used": 0
            }
    
    async def GetTemplates(self, request, context):
        """Get templates by type"""
        template_type = request.template_type if hasattr(request, 'template_type') else None
        page = request.pagination.page if hasattr(request, 'pagination') and request.pagination else 1
        page_size = request.pagination.page_size if hasattr(request, 'pagination') and request.pagination else 20
        offset = (page - 1) * page_size
        
        async with self.session_factory() as session:
            query = "SELECT * FROM templates"
            params = {"limit": page_size, "offset": offset}
            
            if template_type:
                query += " WHERE template_type = :template_type"
                params["template_type"] = template_type
            
            query += " ORDER BY effectiveness_score DESC, times_used DESC LIMIT :limit OFFSET :offset"
            
            result = await session.execute(query, params)
            templates = result.fetchall()
            
            return {
                "templates": [
                    {
                        "id": str(t.id),
                        "name": t.name,
                        "template_type": t.template_type,
                        "template_text": t.template_text,
                        "variables": t.variables or [],
                        "effectiveness_score": t.effectiveness_score or 0.0,
                        "times_used": t.times_used or 0
                    }
                    for t in templates
                ]
            }
    
    async def StoreBestPractice(self, request, context):
        """Store a best practice"""
        title = request.title if hasattr(request, 'title') else "Untitled Best Practice"
        description = request.description if hasattr(request, 'description') else ""
        platform = request.platform if hasattr(request, 'platform') else "YOUTUBE"
        category = request.category if hasattr(request, 'category') else "POSTING_STRATEGY"
        action_items = list(request.action_items) if hasattr(request, 'action_items') else []
        avoid_items = list(request.avoid_items) if hasattr(request, 'avoid_items') else []
        
        bp_id = str(uuid.uuid4())
        
        async with self.session_factory() as session:
            await session.execute(
                """
                INSERT INTO best_practices (id, title, description, platform, category, action_items, avoid_items, confidence)
                VALUES (:id, :title, :description, :platform, :category, :action_items, :avoid_items, :confidence)
                """,
                {
                    "id": bp_id,
                    "title": title,
                    "description": description,
                    "platform": platform,
                    "category": category,
                    "action_items": action_items,
                    "avoid_items": avoid_items,
                    "confidence": 0.5
                }
            )
            await session.commit()
            
            return {
                "id": bp_id,
                "title": title,
                "description": description,
                "platform": platform,
                "category": category,
                "action_items": action_items,
                "avoid_items": avoid_items,
                "confidence": 0.5
            }
    
    async def GetBestPractices(self, request, context):
        """Get best practices"""
        platform = request.platform if hasattr(request, 'platform') else None
        category = request.category if hasattr(request, 'category') else None
        
        async with self.session_factory() as session:
            query = "SELECT * FROM best_practices WHERE 1=1"
            params = {}
            
            if platform:
                query += " AND platform = :platform"
                params["platform"] = platform
            if category:
                query += " AND category = :category"
                params["category"] = category
            
            query += " ORDER BY confidence DESC, times_validated DESC"
            
            result = await session.execute(query, params)
            practices = result.fetchall()
            
            return {
                "best_practices": [
                    {
                        "id": str(bp.id),
                        "title": bp.title,
                        "description": bp.description,
                        "platform": bp.platform,
                        "category": bp.category,
                        "action_items": bp.action_items or [],
                        "avoid_items": bp.avoid_items or [],
                        "confidence": bp.confidence or 0.5
                    }
                    for bp in practices
                ]
            }
    
    async def QueryKnowledge(self, request, context):
        """Semantic search across knowledge base"""
        query = request.query if hasattr(request, 'query') else ""
        max_results = request.max_results if hasattr(request, 'max_results') else 10
        
        logger.info("query_knowledge", query=query)
        
        # Generate query embedding
        query_embedding = await self.embedder.embed(query)
        
        results = []
        
        async with self.session_factory() as session:
            if query_embedding:
                # Vector similarity search on learnings
                result = await session.execute(
                    """
                    SELECT *, 1 - (embedding <=> :embedding) as similarity
                    FROM learnings
                    WHERE embedding IS NOT NULL
                    ORDER BY embedding <=> :embedding
                    LIMIT :limit
                    """,
                    {"embedding": query_embedding, "limit": max_results}
                )
                learnings = result.fetchall()
                
                for l in learnings:
                    results.append({
                        "type": "KNOWLEDGE_LEARNING",
                        "id": str(l.id),
                        "title": l.title,
                        "summary": l.description[:200] if l.description else "",
                        "relevance_score": float(l.similarity) if hasattr(l, 'similarity') else 0.5
                    })
            else:
                # Fallback to text search
                result = await session.execute(
                    """
                    SELECT * FROM learnings
                    WHERE title ILIKE :query OR description ILIKE :query
                    LIMIT :limit
                    """,
                    {"query": f"%{query}%", "limit": max_results}
                )
                learnings = result.fetchall()
                
                for l in learnings:
                    results.append({
                        "type": "KNOWLEDGE_LEARNING",
                        "id": str(l.id),
                        "title": l.title,
                        "summary": l.description[:200] if l.description else "",
                        "relevance_score": 0.5
                    })
        
        return {"results": results}
    
    async def GetPlaybooks(self, request, context):
        """Get playbooks"""
        platform = request.platform if hasattr(request, 'platform') else None
        
        async with self.session_factory() as session:
            query = "SELECT * FROM playbooks"
            params = {}
            
            if platform:
                query += " WHERE :platform = ANY(applicable_platforms)"
                params["platform"] = platform
            
            query += " ORDER BY success_rate DESC, times_used DESC"
            
            result = await session.execute(query, params)
            playbooks = result.fetchall()
            
            return {
                "playbooks": [
                    {
                        "id": str(p.id),
                        "name": p.name,
                        "description": p.description,
                        "applicable_platforms": p.applicable_platforms or [],
                        "steps": p.steps or [],
                        "success_rate": p.success_rate or 0.0,
                        "times_used": p.times_used or 0
                    }
                    for p in playbooks
                ]
            }
    
    async def CreatePlaybook(self, request, context):
        """Create a new playbook"""
        name = request.name if hasattr(request, 'name') else "Untitled Playbook"
        description = request.description if hasattr(request, 'description') else ""
        platforms = list(request.applicable_platforms) if hasattr(request, 'applicable_platforms') else []
        steps = list(request.steps) if hasattr(request, 'steps') else []
        
        playbook_id = str(uuid.uuid4())
        
        async with self.session_factory() as session:
            await session.execute(
                """
                INSERT INTO playbooks (id, name, description, applicable_platforms, steps)
                VALUES (:id, :name, :description, :platforms, :steps)
                """,
                {
                    "id": playbook_id,
                    "name": name,
                    "description": description,
                    "platforms": platforms,
                    "steps": json.dumps(steps)
                }
            )
            await session.commit()
            
            return {
                "id": playbook_id,
                "name": name,
                "description": description,
                "applicable_platforms": platforms,
                "steps": steps,
                "success_rate": 0.0,
                "times_used": 0
            }


async def serve():
    """Start the gRPC server"""
    port = os.getenv("SERVICE_PORT", "50057")
    db_url = os.getenv("DATABASE_URL", "postgresql+asyncpg://aegis:aegis_secret@localhost:5432/aegis")
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
    
    if "postgresql://" in db_url and "+asyncpg" not in db_url:
        db_url = db_url.replace("postgresql://", "postgresql+asyncpg://")
    
    server = aio.server(futures.ThreadPoolExecutor(max_workers=10))
    servicer = KnowledgeServicer(db_url, redis_url)
    server.add_insecure_port(f"[::]:{port}")
    
    logger.info("starting_knowledge_service", port=port)
    await server.start()
    
    try:
        await server.wait_for_termination()
    except KeyboardInterrupt:
        await server.stop(5)


if __name__ == "__main__":
    asyncio.run(serve())

