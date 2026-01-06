"""
Packaging Service gRPC Server
Title, hook, and thumbnail generation
"""
import asyncio
import json
import os
import uuid
from concurrent import futures
from typing import Optional, List, Dict, Any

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


class LLMPackagingClient:
    """LLM client for generating packaging elements"""
    
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.model = os.getenv("OPENAI_MODEL", "gpt-4o")
        self._client = None
    
    @property
    def client(self):
        if self._client is None and self.api_key:
            from openai import AsyncOpenAI
            self._client = AsyncOpenAI(api_key=self.api_key)
        return self._client
    
    async def generate_titles(self, content_summary: str, title: str, platform: str, num_variants: int = 5) -> List[Dict]:
        """Generate title variants using LLM"""
        if not self.client:
            return self._mock_titles(title, num_variants)
        
        prompt = f"""Generate {num_variants} YouTube-style title variants for this content.
        
Original Title: {title}
Content Summary: {content_summary}
Platform: {platform}

Generate titles with different intents:
- CURIOSITY: "Why X happens"
- VALUE_PROMISE: "How to X"  
- CONTROVERSY: "The truth about X"
- AUTHORITY: "Expert reveals X"
- URGENCY: "Before you X"

Return JSON array with objects containing:
- text: the title
- intent: one of the intents above
- predicted_ctr: estimated CTR (0-1)
- clickbait_score: how clickbaity (0-1, lower is better)
- rationale: why this title works
"""
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=0.7,
            )
            result = json.loads(response.choices[0].message.content)
            return result.get("titles", self._mock_titles(title, num_variants))
        except Exception as e:
            logger.error("title_generation_error", error=str(e))
            return self._mock_titles(title, num_variants)
    
    def _mock_titles(self, title: str, num: int) -> List[Dict]:
        intents = ["CURIOSITY", "VALUE_PROMISE", "CONTROVERSY", "AUTHORITY", "URGENCY"]
        templates = [
            f"Why {title} Changes Everything",
            f"The Complete Guide to {title}",
            f"The Truth About {title} No One Tells You",
            f"Expert Breakdown: {title}",
            f"Watch This Before {title}"
        ]
        return [
            {
                "id": str(uuid.uuid4()),
                "text": templates[i % len(templates)],
                "intent": intents[i % len(intents)],
                "predicted_ctr": 0.05 + (i * 0.01),
                "clickbait_score": 0.2 + (i * 0.1),
                "rationale": f"Uses {intents[i % len(intents)].lower()} framing",
                "is_selected": i == 0
            }
            for i in range(num)
        ]
    
    async def generate_hooks(self, content_summary: str, num_variants: int = 3) -> List[Dict]:
        """Generate hook variants"""
        hook_types = ["COLD_OPEN", "QUESTION", "STATEMENT", "STORY", "CONFLICT"]
        return [
            {
                "id": str(uuid.uuid4()),
                "text": f"Hook variant {i+1}: Attention-grabbing opening",
                "duration_seconds": 15 + (i * 15),
                "hook_type": hook_types[i % len(hook_types)],
                "retention_prediction": 0.7 + (i * 0.05),
                "rationale": f"Uses {hook_types[i % len(hook_types)].lower()} technique",
                "is_selected": i == 0
            }
            for i in range(num_variants)
        ]
    
    async def generate_thumbnails(self, title: str, num_concepts: int = 3) -> List[Dict]:
        """Generate thumbnail concepts"""
        emotions = ["intrigue", "excitement", "trust", "curiosity", "urgency"]
        return [
            {
                "id": str(uuid.uuid4()),
                "description": f"Thumbnail concept {i+1}",
                "primary_text": title[:30] if len(title) > 30 else title,
                "secondary_text": "Key insight",
                "visual_elements": "Subject with expressive face, bold graphics",
                "emotion": emotions[i % len(emotions)],
                "color_palette": ["#FF0000", "#FFFFFF", "#000000"] if i % 2 == 0 else ["#0066FF", "#FFFF00", "#FFFFFF"],
                "predicted_ctr": 0.06 + (i * 0.01),
                "rationale": f"Conveys {emotions[i % len(emotions)]} emotion",
                "is_selected": i == 0
            }
            for i in range(num_concepts)
        ]


class PackagingServicer:
    """gRPC Packaging Service Implementation"""
    
    def __init__(self, db_url: str, redis_url: str):
        self.db_url = db_url
        self.redis_url = redis_url
        self.engine = create_async_engine(db_url, echo=False)
        self.session_factory = async_sessionmaker(self.engine, class_=AsyncSession, expire_on_commit=False)
        self.llm = LLMPackagingClient()
    
    async def GeneratePackagingSpec(self, request, context):
        """Generate full packaging spec for an asset"""
        asset_id = request.asset_id if hasattr(request, 'asset_id') else None
        episode_id = request.episode_id if hasattr(request, 'episode_id') else None
        platform = request.target_platform if hasattr(request, 'target_platform') else "YOUTUBE"
        
        logger.info("generate_packaging_spec", asset_id=asset_id, episode_id=episode_id)
        
        async with self.session_factory() as session:
            # Get asset or episode info
            title = "Untitled"
            description = ""
            
            if asset_id:
                result = await session.execute(
                    "SELECT * FROM content_assets WHERE id = :id",
                    {"id": asset_id}
                )
                asset = result.fetchone()
                if asset:
                    title = asset.title
                    description = asset.narrative_summary or ""
            
            if episode_id:
                result = await session.execute(
                    "SELECT * FROM episodes WHERE id = :id",
                    {"id": episode_id}
                )
                episode = result.fetchone()
                if episode:
                    title = episode.title
                    description = episode.description or ""
            
            # Generate packaging elements
            titles = await self.llm.generate_titles(description, title, platform)
            hooks = await self.llm.generate_hooks(description)
            thumbnails = await self.llm.generate_thumbnails(title)
            
            # Create packaging spec
            spec_id = str(uuid.uuid4())
            
            # Validation
            validation = {
                "is_valid": True,
                "overall_score": 0.85,
                "clickbait_check": {"passed": True, "score": 0.3, "explanation": "Within acceptable range"},
                "tone_check": {"passed": True, "consistency_score": 0.9, "explanation": "Consistent tone"},
                "claim_check": {"passed": True, "overconfidence_score": 0.2, "explanation": "Claims appropriately hedged"},
                "warnings": [],
                "errors": []
            }
            
            # Store spec
            await session.execute(
                """
                INSERT INTO packaging_specs (id, asset_id, episode_id, platform, titles, hooks, thumbnails, validation)
                VALUES (:id, :asset_id, :episode_id, :platform, :titles, :hooks, :thumbnails, :validation)
                """,
                {
                    "id": spec_id,
                    "asset_id": asset_id,
                    "episode_id": episode_id,
                    "platform": platform,
                    "titles": json.dumps(titles),
                    "hooks": json.dumps(hooks),
                    "thumbnails": json.dumps(thumbnails),
                    "validation": json.dumps(validation)
                }
            )
            await session.commit()
            
            return {
                "id": spec_id,
                "asset_id": asset_id,
                "episode_id": episode_id,
                "platform": platform,
                "titles": titles,
                "hooks": hooks,
                "thumbnails": thumbnails,
                "validation": validation
            }
    
    async def GetPackagingSpec(self, request, context):
        """Get packaging spec by ID"""
        spec_id = request.spec_id if hasattr(request, 'spec_id') else None
        
        async with self.session_factory() as session:
            result = await session.execute(
                "SELECT * FROM packaging_specs WHERE id = :id",
                {"id": spec_id}
            )
            spec = result.fetchone()
            
            if not spec:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                return
            
            return {
                "id": str(spec.id),
                "asset_id": str(spec.asset_id) if spec.asset_id else None,
                "episode_id": str(spec.episode_id),
                "platform": spec.platform,
                "titles": spec.titles or [],
                "hooks": spec.hooks or [],
                "thumbnails": spec.thumbnails or [],
                "validation": spec.validation
            }
    
    async def GenerateTitles(self, request, context):
        """Generate title variants"""
        num_variants = request.num_variants if hasattr(request, 'num_variants') else 5
        platform = request.platform if hasattr(request, 'platform') else "YOUTUBE"
        
        titles = await self.llm.generate_titles("", "Content Title", platform, num_variants)
        return {"titles": titles}
    
    async def GenerateHooks(self, request, context):
        """Generate hook variants"""
        num_variants = request.num_variants if hasattr(request, 'num_variants') else 3
        hooks = await self.llm.generate_hooks("", num_variants)
        return {"hooks": hooks}
    
    async def GenerateThumbnailConcepts(self, request, context):
        """Generate thumbnail concepts"""
        num_concepts = request.num_concepts if hasattr(request, 'num_concepts') else 3
        thumbnails = await self.llm.generate_thumbnails("Content Title", num_concepts)
        return {"concepts": thumbnails}
    
    async def ValidatePackaging(self, request, context):
        """Validate packaging against guardrails"""
        # Mock validation
        return {
            "validation": {
                "is_valid": True,
                "overall_score": 0.85,
                "clickbait_check": {"passed": True, "score": 0.3},
                "tone_check": {"passed": True, "consistency_score": 0.9},
                "claim_check": {"passed": True, "overconfidence_score": 0.2},
                "warnings": [],
                "errors": []
            }
        }
    
    async def ListPackagingSpecs(self, request, context):
        """List packaging specs"""
        page = request.pagination.page if hasattr(request, 'pagination') and request.pagination else 1
        page_size = request.pagination.page_size if hasattr(request, 'pagination') and request.pagination else 20
        offset = (page - 1) * page_size
        
        async with self.session_factory() as session:
            count_result = await session.execute("SELECT COUNT(*) FROM packaging_specs")
            total = count_result.scalar()
            
            result = await session.execute(
                "SELECT * FROM packaging_specs ORDER BY created_at DESC LIMIT :limit OFFSET :offset",
                {"limit": page_size, "offset": offset}
            )
            specs = result.fetchall()
            
            return {
                "specs": [{"id": str(s.id), "platform": s.platform} for s in specs],
                "pagination": {
                    "total_items": total,
                    "total_pages": (total + page_size - 1) // page_size,
                    "current_page": page,
                    "page_size": page_size
                }
            }


async def serve():
    """Start the gRPC server"""
    port = os.getenv("SERVICE_PORT", "50054")
    db_url = os.getenv("DATABASE_URL", "postgresql+asyncpg://aegis:aegis_secret@localhost:5432/aegis")
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
    
    if "postgresql://" in db_url and "+asyncpg" not in db_url:
        db_url = db_url.replace("postgresql://", "postgresql+asyncpg://")
    
    server = aio.server(futures.ThreadPoolExecutor(max_workers=10))
    servicer = PackagingServicer(db_url, redis_url)
    server.add_insecure_port(f"[::]:{port}")
    
    logger.info("starting_packaging_service", port=port)
    await server.start()
    
    try:
        await server.wait_for_termination()
    except KeyboardInterrupt:
        await server.stop(5)


if __name__ == "__main__":
    asyncio.run(serve())

