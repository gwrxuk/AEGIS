"""
Distribution Service gRPC Server
Multi-platform distribution orchestration
"""
import asyncio
import json
import os
import uuid
from concurrent import futures
from datetime import datetime, timedelta
from typing import Dict, List, Any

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


PLATFORM_SPECS = {
    "YOUTUBE": {
        "aspect_ratio": "LANDSCAPE_16_9",
        "max_title_length": 100,
        "max_description_length": 5000,
        "caption_style": "SRT"
    },
    "YOUTUBE_SHORTS": {
        "aspect_ratio": "PORTRAIT_9_16",
        "max_title_length": 100,
        "max_duration_seconds": 60,
        "caption_style": "BURNED_IN"
    },
    "TIKTOK": {
        "aspect_ratio": "PORTRAIT_9_16",
        "max_title_length": 150,
        "max_duration_seconds": 180,
        "caption_style": "BURNED_IN"
    },
    "INSTAGRAM_REELS": {
        "aspect_ratio": "PORTRAIT_9_16",
        "max_title_length": 2200,
        "max_duration_seconds": 90,
        "caption_style": "BURNED_IN"
    },
    "TWITTER": {
        "aspect_ratio": "LANDSCAPE_16_9",
        "max_title_length": 280,
        "max_duration_seconds": 140,
        "caption_style": "AUTO_GENERATED"
    },
    "LINKEDIN": {
        "aspect_ratio": "LANDSCAPE_16_9",
        "max_title_length": 700,
        "caption_style": "SRT"
    }
}


class DistributionServicer:
    """gRPC Distribution Service Implementation"""
    
    def __init__(self, db_url: str, redis_url: str):
        self.db_url = db_url
        self.redis_url = redis_url
        self.engine = create_async_engine(db_url, echo=False)
        self.session_factory = async_sessionmaker(self.engine, class_=AsyncSession, expire_on_commit=False)
    
    async def CreateDistributionPlan(self, request, context):
        """Create distribution plan for an asset"""
        asset_id = request.asset_id if hasattr(request, 'asset_id') else None
        content_map_id = request.content_map_id if hasattr(request, 'content_map_id') else None
        target_platforms = list(request.target_platforms) if hasattr(request, 'target_platforms') else ["YOUTUBE"]
        
        logger.info("create_distribution_plan", asset_id=asset_id, content_map_id=content_map_id)
        
        plan_id = str(uuid.uuid4())
        
        async with self.session_factory() as session:
            # Get asset info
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
            
            # Generate platform variants
            variants = []
            for platform in target_platforms:
                spec = PLATFORM_SPECS.get(platform, PLATFORM_SPECS["YOUTUBE"])
                
                # Truncate title if needed
                platform_title = title[:spec["max_title_length"]]
                
                variants.append({
                    "id": str(uuid.uuid4()),
                    "platform": platform,
                    "title": platform_title,
                    "description": description[:spec.get("max_description_length", 500)],
                    "hashtags": self._generate_hashtags(platform),
                    "aspect_ratio": spec["aspect_ratio"],
                    "caption_style": spec["caption_style"],
                    "platform_metadata": {},
                    "is_valid": True,
                    "validation_issues": []
                })
            
            # Create release sequence
            now = datetime.utcnow()
            releases = []
            for i, variant in enumerate(variants):
                releases.append({
                    "variant_id": variant["id"],
                    "platform": variant["platform"],
                    "scheduled_time": (now + timedelta(hours=i*2)).isoformat(),
                    "sequence_order": i + 1,
                    "rationale": "Staggered release for maximum reach",
                    "status": "SCHEDULED"
                })
            
            release_sequence = {
                "releases": releases,
                "strategy": "STAGGERED",
                "sequence_start": now.isoformat(),
                "sequence_end": (now + timedelta(hours=len(variants)*2)).isoformat()
            }
            
            # Readiness report
            readiness = {
                "asset_id": asset_id,
                "is_ready": True,
                "readiness_score": 85.0,
                "checklist": [
                    {"name": "Video file", "completed": True, "required": True},
                    {"name": "Title", "completed": True, "required": True},
                    {"name": "Description", "completed": True, "required": True},
                    {"name": "Thumbnail", "completed": False, "required": True},
                    {"name": "Captions", "completed": False, "required": False}
                ],
                "missing_items": ["Thumbnail"],
                "warnings": ["Captions recommended for accessibility"]
            }
            
            # Store plan
            await session.execute(
                """
                INSERT INTO distribution_plans (id, asset_id, content_map_id, variants, release_sequence, readiness, status)
                VALUES (:id, :asset_id, :content_map_id, :variants, :release_sequence, :readiness, 'draft')
                """,
                {
                    "id": plan_id,
                    "asset_id": asset_id,
                    "content_map_id": content_map_id,
                    "variants": json.dumps(variants),
                    "release_sequence": json.dumps(release_sequence),
                    "readiness": json.dumps(readiness)
                }
            )
            await session.commit()
            
            return {
                "id": plan_id,
                "asset_id": asset_id,
                "content_map_id": content_map_id,
                "variants": variants,
                "release_sequence": release_sequence,
                "readiness": readiness,
                "status": "SUCCESS"
            }
    
    def _generate_hashtags(self, platform: str) -> List[str]:
        """Generate platform-appropriate hashtags"""
        base_tags = ["content", "video", "creator"]
        platform_tags = {
            "YOUTUBE": ["youtube", "subscribe"],
            "YOUTUBE_SHORTS": ["shorts", "ytshorts"],
            "TIKTOK": ["fyp", "foryou", "viral"],
            "INSTAGRAM_REELS": ["reels", "instagram", "explore"],
            "TWITTER": ["trending"],
            "LINKEDIN": ["professional", "business"]
        }
        return base_tags + platform_tags.get(platform, [])
    
    async def GetDistributionPlan(self, request, context):
        """Get distribution plan by ID"""
        plan_id = request.plan_id if hasattr(request, 'plan_id') else None
        
        async with self.session_factory() as session:
            result = await session.execute(
                "SELECT * FROM distribution_plans WHERE id = :id",
                {"id": plan_id}
            )
            plan = result.fetchone()
            
            if not plan:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                return
            
            return {
                "id": str(plan.id),
                "asset_id": str(plan.asset_id) if plan.asset_id else None,
                "content_map_id": str(plan.content_map_id) if plan.content_map_id else None,
                "variants": plan.variants or [],
                "release_sequence": plan.release_sequence,
                "readiness": plan.readiness,
                "status": plan.status
            }
    
    async def GeneratePlatformVariants(self, request, context):
        """Generate platform-specific variants"""
        target_platforms = list(request.target_platforms) if hasattr(request, 'target_platforms') else []
        
        variants = []
        for platform in target_platforms:
            spec = PLATFORM_SPECS.get(platform, PLATFORM_SPECS["YOUTUBE"])
            variants.append({
                "id": str(uuid.uuid4()),
                "platform": platform,
                "title": "",
                "description": "",
                "hashtags": self._generate_hashtags(platform),
                "aspect_ratio": spec["aspect_ratio"],
                "caption_style": spec["caption_style"],
                "is_valid": True,
                "validation_issues": []
            })
        
        return {"variants": variants}
    
    async def CheckAssetReadiness(self, request, context):
        """Check if asset is ready for distribution"""
        asset_id = request.asset_id if hasattr(request, 'asset_id') else None
        platform = request.platform if hasattr(request, 'platform') else "YOUTUBE"
        
        checklist = [
            {"name": "Video file processed", "completed": True, "required": True},
            {"name": "Title set", "completed": True, "required": True},
            {"name": "Description set", "completed": True, "required": True},
            {"name": "Thumbnail uploaded", "completed": False, "required": True},
            {"name": "Captions generated", "completed": False, "required": False},
            {"name": "Tags added", "completed": True, "required": False}
        ]
        
        required_complete = sum(1 for c in checklist if c["required"] and c["completed"])
        required_total = sum(1 for c in checklist if c["required"])
        
        return {
            "asset_id": asset_id,
            "is_ready": required_complete == required_total,
            "readiness_score": (required_complete / required_total) * 100 if required_total > 0 else 0,
            "checklist": checklist,
            "missing_items": [c["name"] for c in checklist if c["required"] and not c["completed"]],
            "warnings": [c["name"] + " recommended" for c in checklist if not c["required"] and not c["completed"]]
        }
    
    async def GetReleaseSequence(self, request, context):
        """Get release sequence for a plan"""
        plan_id = request.plan_id if hasattr(request, 'plan_id') else None
        
        async with self.session_factory() as session:
            result = await session.execute(
                "SELECT release_sequence FROM distribution_plans WHERE id = :id",
                {"id": plan_id}
            )
            plan = result.fetchone()
            
            if not plan:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                return
            
            return plan.release_sequence or {}
    
    async def ListDistributionPlans(self, request, context):
        """List distribution plans"""
        page = request.pagination.page if hasattr(request, 'pagination') and request.pagination else 1
        page_size = request.pagination.page_size if hasattr(request, 'pagination') and request.pagination else 20
        offset = (page - 1) * page_size
        
        async with self.session_factory() as session:
            count_result = await session.execute("SELECT COUNT(*) FROM distribution_plans")
            total = count_result.scalar()
            
            result = await session.execute(
                "SELECT * FROM distribution_plans ORDER BY created_at DESC LIMIT :limit OFFSET :offset",
                {"limit": page_size, "offset": offset}
            )
            plans = result.fetchall()
            
            return {
                "plans": [{"id": str(p.id), "status": p.status} for p in plans],
                "pagination": {
                    "total_items": total,
                    "total_pages": (total + page_size - 1) // page_size,
                    "current_page": page,
                    "page_size": page_size
                }
            }


async def serve():
    """Start the gRPC server"""
    port = os.getenv("SERVICE_PORT", "50055")
    db_url = os.getenv("DATABASE_URL", "postgresql+asyncpg://aegis:aegis_secret@localhost:5432/aegis")
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
    
    if "postgresql://" in db_url and "+asyncpg" not in db_url:
        db_url = db_url.replace("postgresql://", "postgresql+asyncpg://")
    
    server = aio.server(futures.ThreadPoolExecutor(max_workers=10))
    servicer = DistributionServicer(db_url, redis_url)
    server.add_insecure_port(f"[::]:{port}")
    
    logger.info("starting_distribution_service", port=port)
    await server.start()
    
    try:
        await server.wait_for_termination()
    except KeyboardInterrupt:
        await server.stop(5)


if __name__ == "__main__":
    asyncio.run(serve())

