"""
Programming Service gRPC Server
Content mapping and planning
"""
import asyncio
import json
import os
import uuid
from concurrent import futures
from datetime import datetime, timedelta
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


class ProgrammingServicer:
    """gRPC Programming Service Implementation"""
    
    def __init__(self, db_url: str, redis_url: str):
        self.db_url = db_url
        self.redis_url = redis_url
        self.engine = create_async_engine(db_url, echo=False)
        self.session_factory = async_sessionmaker(self.engine, class_=AsyncSession, expire_on_commit=False)
    
    async def GenerateContentMap(self, request, context):
        """Generate content map from episode"""
        episode_id = request.episode_id if hasattr(request, 'episode_id') else None
        
        if not episode_id:
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("episode_id is required")
            return
        
        logger.info("generate_content_map", episode_id=episode_id)
        
        async with self.session_factory() as session:
            # Get episode
            episode_result = await session.execute(
                "SELECT * FROM episodes WHERE id = :id",
                {"id": episode_id}
            )
            episode = episode_result.fetchone()
            
            if not episode:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                context.set_details(f"Episode {episode_id} not found")
                return
            
            # Get narrative arcs for clip extraction
            arcs_result = await session.execute(
                "SELECT arcs FROM narrative_graphs WHERE episode_id = :id",
                {"id": episode_id}
            )
            graph = arcs_result.fetchone()
            arcs = graph.arcs if graph else []
            
            # Create content map
            content_map_id = str(uuid.uuid4())
            
            # Generate tentpole (full episode)
            tentpole = {
                "id": str(uuid.uuid4()),
                "title": episode.title,
                "description": episode.description or "",
                "content_type": "TENTPOLE",
                "narrative_summary": "Full episode content",
                "key_topics": [],
                "engagement_score": 0.7,
                "production_status": "IDENTIFIED",
                "target_audience": "GENERAL"
            }
            
            # Generate mini-episodes from arcs
            mini_episodes = []
            for i, arc in enumerate(arcs[:3]):  # Max 3 mini-episodes
                mini_episodes.append({
                    "id": str(uuid.uuid4()),
                    "title": f"{episode.title} - Part {i+1}",
                    "description": arc.get("title", f"Segment {i+1}"),
                    "content_type": "MINI_EPISODE",
                    "narrative_summary": arc.get("setup", {}).get("content_summary", ""),
                    "key_topics": [],
                    "engagement_score": arc.get("engagement_potential", 0.5),
                    "production_status": "IDENTIFIED",
                    "target_audience": "GENERAL"
                })
            
            # Generate short clips
            short_clips = []
            for i in range(min(5, len(arcs) * 2)):  # Up to 5 clips
                short_clips.append({
                    "id": str(uuid.uuid4()),
                    "title": f"{episode.title} - Clip {i+1}",
                    "description": "Short-form clip",
                    "content_type": "SHORT_CLIP",
                    "narrative_summary": "Key moment from episode",
                    "key_topics": [],
                    "engagement_score": 0.6,
                    "production_status": "IDENTIFIED",
                    "target_audience": "GENERAL"
                })
            
            # Store content map
            await session.execute(
                """
                INSERT INTO content_maps (id, episode_id, tentpole, mini_episodes, short_clips, reactive_content, status)
                VALUES (:id, :episode_id, :tentpole, :mini_episodes, :short_clips, '[]', 'draft')
                """,
                {
                    "id": content_map_id,
                    "episode_id": episode_id,
                    "tentpole": json.dumps(tentpole),
                    "mini_episodes": json.dumps(mini_episodes),
                    "short_clips": json.dumps(short_clips)
                }
            )
            
            # Create content assets
            all_assets = [tentpole] + mini_episodes + short_clips
            for asset in all_assets:
                await session.execute(
                    """
                    INSERT INTO content_assets (id, content_map_id, episode_id, title, description, content_type, 
                        narrative_summary, engagement_score, production_status, target_audience)
                    VALUES (:id, :content_map_id, :episode_id, :title, :description, :content_type,
                        :narrative_summary, :engagement_score, :production_status, :target_audience)
                    """,
                    {
                        "id": asset["id"],
                        "content_map_id": content_map_id,
                        "episode_id": episode_id,
                        "title": asset["title"],
                        "description": asset["description"],
                        "content_type": asset["content_type"],
                        "narrative_summary": asset["narrative_summary"],
                        "engagement_score": asset["engagement_score"],
                        "production_status": asset["production_status"],
                        "target_audience": asset["target_audience"]
                    }
                )
            
            await session.commit()
            
            return {
                "id": content_map_id,
                "episode_id": episode_id,
                "tentpole": tentpole,
                "mini_episodes": mini_episodes,
                "short_clips": short_clips,
                "reactive_content": [],
                "platform_assignments": [],
                "status": "SUCCESS"
            }
    
    async def GetContentMap(self, request, context):
        """Get content map by ID"""
        content_map_id = request.content_map_id if hasattr(request, 'content_map_id') else None
        
        async with self.session_factory() as session:
            result = await session.execute(
                "SELECT * FROM content_maps WHERE id = :id",
                {"id": content_map_id}
            )
            cm = result.fetchone()
            
            if not cm:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                return
            
            return {
                "id": str(cm.id),
                "episode_id": str(cm.episode_id),
                "tentpole": cm.tentpole,
                "mini_episodes": cm.mini_episodes or [],
                "short_clips": cm.short_clips or [],
                "reactive_content": cm.reactive_content or [],
                "platform_assignments": cm.platform_assignments or [],
                "status": cm.status
            }
    
    async def GenerateProgrammingPlan(self, request, context):
        """Generate weekly programming plan"""
        episode_ids = list(request.episode_ids) if hasattr(request, 'episode_ids') else []
        
        logger.info("generate_programming_plan", episode_ids=episode_ids)
        
        plan_id = str(uuid.uuid4())
        now = datetime.utcnow()
        week_start = now - timedelta(days=now.weekday())
        week_end = week_start + timedelta(days=7)
        
        scheduled_posts = []
        platforms = ["YOUTUBE", "YOUTUBE_SHORTS", "TIKTOK", "INSTAGRAM_REELS"]
        
        async with self.session_factory() as session:
            for i, episode_id in enumerate(episode_ids[:7]):  # Max 7 episodes per week
                # Get content map for episode
                result = await session.execute(
                    "SELECT * FROM content_maps WHERE episode_id = :id",
                    {"id": episode_id}
                )
                cm = result.fetchone()
                
                if cm:
                    # Schedule tentpole
                    tentpole = cm.tentpole if isinstance(cm.tentpole, dict) else json.loads(cm.tentpole or '{}')
                    if tentpole:
                        scheduled_posts.append({
                            "id": str(uuid.uuid4()),
                            "asset_id": tentpole.get("id"),
                            "platform": "YOUTUBE",
                            "scheduled_time": (week_start + timedelta(days=i)).isoformat(),
                            "rationale": "Primary content release",
                            "priority": 1
                        })
                    
                    # Schedule shorts
                    shorts = cm.short_clips if isinstance(cm.short_clips, list) else json.loads(cm.short_clips or '[]')
                    for j, clip in enumerate(shorts[:3]):
                        scheduled_posts.append({
                            "id": str(uuid.uuid4()),
                            "asset_id": clip.get("id"),
                            "platform": platforms[(i + j) % len(platforms)],
                            "scheduled_time": (week_start + timedelta(days=i, hours=j*4)).isoformat(),
                            "rationale": "Clip distribution",
                            "priority": 2
                        })
        
        return {
            "id": plan_id,
            "week_start": week_start.isoformat(),
            "week_end": week_end.isoformat(),
            "scheduled_posts": scheduled_posts,
            "total_posts": len(scheduled_posts),
            "posts_per_platform": {p: sum(1 for sp in scheduled_posts if sp["platform"] == p) for p in platforms},
            "topics_covered": []
        }
    
    async def ListContentMaps(self, request, context):
        """List content maps with pagination"""
        page = request.pagination.page if hasattr(request, 'pagination') and request.pagination else 1
        page_size = request.pagination.page_size if hasattr(request, 'pagination') and request.pagination else 20
        offset = (page - 1) * page_size
        
        async with self.session_factory() as session:
            count_result = await session.execute("SELECT COUNT(*) FROM content_maps")
            total = count_result.scalar()
            
            result = await session.execute(
                "SELECT * FROM content_maps ORDER BY created_at DESC LIMIT :limit OFFSET :offset",
                {"limit": page_size, "offset": offset}
            )
            maps = result.fetchall()
            
            return {
                "content_maps": [
                    {
                        "id": str(cm.id),
                        "episode_id": str(cm.episode_id),
                        "status": cm.status
                    }
                    for cm in maps
                ],
                "pagination": {
                    "total_items": total,
                    "total_pages": (total + page_size - 1) // page_size,
                    "current_page": page,
                    "page_size": page_size
                }
            }
    
    async def ExtractClipCandidates(self, request, context):
        """Extract clip candidates from episode"""
        episode_id = request.episode_id if hasattr(request, 'episode_id') else None
        max_candidates = request.max_candidates if hasattr(request, 'max_candidates') else 10
        
        async with self.session_factory() as session:
            # Get narrative arcs
            result = await session.execute(
                "SELECT arcs, nodes FROM narrative_graphs WHERE episode_id = :id",
                {"id": episode_id}
            )
            graph = result.fetchone()
            
            candidates = []
            if graph:
                arcs = graph.arcs or []
                for i, arc in enumerate(arcs[:max_candidates]):
                    candidates.append({
                        "suggested_title": arc.get("title", f"Clip {i+1}"),
                        "narrative_hook": arc.get("setup", {}).get("content_summary", ""),
                        "engagement_score": arc.get("engagement_potential", 0.5),
                        "suggested_type": "SHORT_CLIP",
                        "extraction_rationale": "High engagement potential narrative arc",
                        "recommended_platforms": ["YOUTUBE_SHORTS", "TIKTOK", "INSTAGRAM_REELS"]
                    })
            
            return {"candidates": candidates}


async def serve():
    """Start the gRPC server"""
    port = os.getenv("SERVICE_PORT", "50053")
    db_url = os.getenv("DATABASE_URL", "postgresql+asyncpg://aegis:aegis_secret@localhost:5432/aegis")
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
    
    if "postgresql://" in db_url and "+asyncpg" not in db_url:
        db_url = db_url.replace("postgresql://", "postgresql+asyncpg://")
    
    server = aio.server(futures.ThreadPoolExecutor(max_workers=10))
    servicer = ProgrammingServicer(db_url, redis_url)
    server.add_insecure_port(f"[::]:{port}")
    
    logger.info("starting_programming_service", port=port)
    await server.start()
    
    try:
        await server.wait_for_termination()
    except KeyboardInterrupt:
        await server.stop(5)


if __name__ == "__main__":
    asyncio.run(serve())

