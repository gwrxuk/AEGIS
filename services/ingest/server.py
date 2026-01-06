"""
Ingest Service gRPC Server
"""
import asyncio
import os
import uuid
from concurrent import futures
from datetime import datetime
from typing import Optional

import grpc
from grpc import aio
from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

# gRPC generated imports will be available after proto compilation
# For now, we define the service implementation

import structlog

# Configure logging
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ]
)
logger = structlog.get_logger()


class IngestServicer:
    """gRPC Ingest Service Implementation"""
    
    def __init__(self, db_url: str, redis_url: str):
        self.db_url = db_url
        self.redis_url = redis_url
        self.engine = create_async_engine(db_url, echo=False)
        self.session_factory = async_sessionmaker(self.engine, class_=AsyncSession, expire_on_commit=False)
        self.media_path = os.getenv("MEDIA_PATH", "/app/media")
        
    async def IngestMedia(self, request, context):
        """Ingest new media content"""
        logger.info("ingest_media_request", title=request.title if hasattr(request, 'title') else "unknown")
        
        try:
            async with self.session_factory() as session:
                # Create episode record
                episode_id = str(uuid.uuid4())
                job_id = str(uuid.uuid4())
                
                # Insert episode
                await session.execute(
                    """
                    INSERT INTO episodes (id, title, description, creator_notes, guests, metadata, processing_status)
                    VALUES (:id, :title, :description, :creator_notes, :guests, :metadata, 'pending')
                    """,
                    {
                        "id": episode_id,
                        "title": request.title if hasattr(request, 'title') else "Untitled",
                        "description": request.description if hasattr(request, 'description') else "",
                        "creator_notes": request.creator_notes if hasattr(request, 'creator_notes') else "",
                        "guests": request.guest_names if hasattr(request, 'guest_names') else [],
                        "metadata": dict(request.metadata) if hasattr(request, 'metadata') else {},
                    }
                )
                
                # Create ingest job
                await session.execute(
                    """
                    INSERT INTO ingest_jobs (id, episode_id, status, progress, current_step)
                    VALUES (:id, :episode_id, 'pending', 0, 'queued')
                    """,
                    {"id": job_id, "episode_id": episode_id}
                )
                
                await session.commit()
                
                # Return response (actual protobuf response would be constructed here)
                logger.info("ingest_media_success", episode_id=episode_id, job_id=job_id)
                
                return {
                    "episode_id": episode_id,
                    "job_id": job_id,
                    "status": "PENDING",
                    "message": "Media ingestion queued"
                }
                
        except Exception as e:
            logger.error("ingest_media_error", error=str(e))
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details(str(e))
            raise
    
    async def GetIngestStatus(self, request, context):
        """Get status of an ingest job"""
        job_id = request.job_id if hasattr(request, 'job_id') else None
        
        if not job_id:
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("job_id is required")
            return
        
        async with self.session_factory() as session:
            result = await session.execute(
                """
                SELECT id, episode_id, status, progress, current_step, error_message
                FROM ingest_jobs WHERE id = :id
                """,
                {"id": job_id}
            )
            row = result.fetchone()
            
            if not row:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                context.set_details(f"Job {job_id} not found")
                return
            
            return {
                "job_id": row.id,
                "episode_id": row.episode_id,
                "status": row.status.upper(),
                "progress": row.progress or 0,
                "current_step": row.current_step or "",
                "error_message": row.error_message or ""
            }
    
    async def GetEpisode(self, request, context):
        """Get Episode Intelligence Object"""
        episode_id = request.episode_id if hasattr(request, 'episode_id') else None
        
        if not episode_id:
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("episode_id is required")
            return
        
        async with self.session_factory() as session:
            # Get episode
            result = await session.execute(
                """
                SELECT * FROM episodes WHERE id = :id
                """,
                {"id": episode_id}
            )
            episode = result.fetchone()
            
            if not episode:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                context.set_details(f"Episode {episode_id} not found")
                return
            
            # Get transcripts
            transcripts_result = await session.execute(
                """
                SELECT * FROM transcripts WHERE episode_id = :id ORDER BY start_time
                """,
                {"id": episode_id}
            )
            transcripts = transcripts_result.fetchall()
            
            # Get topics
            topics_result = await session.execute(
                """
                SELECT * FROM topics WHERE episode_id = :id ORDER BY start_time
                """,
                {"id": episode_id}
            )
            topics = topics_result.fetchall()
            
            # Get entities
            entities_result = await session.execute(
                """
                SELECT * FROM named_entities WHERE episode_id = :id
                """,
                {"id": episode_id}
            )
            entities = entities_result.fetchall()
            
            # Get claims
            claims_result = await session.execute(
                """
                SELECT * FROM claims WHERE episode_id = :id
                """,
                {"id": episode_id}
            )
            claims = claims_result.fetchall()
            
            return {
                "id": str(episode.id),
                "title": episode.title,
                "description": episode.description or "",
                "duration_seconds": episode.duration_seconds or 0,
                "transcript": [
                    {
                        "time_range": {"start_seconds": t.start_time, "end_seconds": t.end_time},
                        "speaker": t.speaker or "",
                        "text": t.text,
                        "confidence": t.confidence or 1.0
                    }
                    for t in transcripts
                ],
                "topics": [
                    {
                        "time_range": {"start_seconds": t.start_time, "end_seconds": t.end_time},
                        "topic": t.topic,
                        "summary": t.summary or "",
                        "keywords": t.keywords or []
                    }
                    for t in topics
                ],
                "entities": [
                    {
                        "name": e.name,
                        "entity_type": e.entity_type,
                        "mentions": e.mentions or [],
                        "confidence": e.confidence or 1.0
                    }
                    for e in entities
                ],
                "claims": [
                    {
                        "text": c.text,
                        "time_range": {"start_seconds": c.start_time, "end_seconds": c.end_time},
                        "certainty_score": c.certainty_score or 0.5,
                        "supporting_entities": c.supporting_entities or []
                    }
                    for c in claims
                ],
                "guests": episode.guests or [],
                "creator_notes": episode.creator_notes or "",
                "metadata": episode.metadata or {},
                "processing_status": episode.processing_status.upper()
            }
    
    async def ListEpisodes(self, request, context):
        """List all episodes with pagination"""
        page = request.pagination.page if hasattr(request, 'pagination') and request.pagination else 1
        page_size = request.pagination.page_size if hasattr(request, 'pagination') and request.pagination else 20
        
        offset = (page - 1) * page_size
        
        async with self.session_factory() as session:
            # Get total count
            count_result = await session.execute("SELECT COUNT(*) FROM episodes")
            total_items = count_result.scalar()
            
            # Get episodes
            result = await session.execute(
                """
                SELECT * FROM episodes 
                ORDER BY created_at DESC 
                LIMIT :limit OFFSET :offset
                """,
                {"limit": page_size, "offset": offset}
            )
            episodes = result.fetchall()
            
            return {
                "episodes": [
                    {
                        "id": str(e.id),
                        "title": e.title,
                        "description": e.description or "",
                        "duration_seconds": e.duration_seconds or 0,
                        "processing_status": e.processing_status.upper()
                    }
                    for e in episodes
                ],
                "pagination": {
                    "total_items": total_items,
                    "total_pages": (total_items + page_size - 1) // page_size,
                    "current_page": page,
                    "page_size": page_size
                }
            }
    
    async def UpdateEpisode(self, request, context):
        """Update episode metadata"""
        episode_id = request.episode_id if hasattr(request, 'episode_id') else None
        
        if not episode_id:
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("episode_id is required")
            return
        
        async with self.session_factory() as session:
            updates = []
            params = {"id": episode_id}
            
            if hasattr(request, 'title') and request.title:
                updates.append("title = :title")
                params["title"] = request.title
            if hasattr(request, 'description') and request.description:
                updates.append("description = :description")
                params["description"] = request.description
            if hasattr(request, 'creator_notes') and request.creator_notes:
                updates.append("creator_notes = :creator_notes")
                params["creator_notes"] = request.creator_notes
            if hasattr(request, 'guests') and request.guests:
                updates.append("guests = :guests")
                params["guests"] = list(request.guests)
            
            if updates:
                await session.execute(
                    f"UPDATE episodes SET {', '.join(updates)} WHERE id = :id",
                    params
                )
                await session.commit()
            
            # Return updated episode
            return await self.GetEpisode(request, context)
    
    async def DeleteEpisode(self, request, context):
        """Delete an episode"""
        episode_id = request.episode_id if hasattr(request, 'episode_id') else None
        
        if not episode_id:
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("episode_id is required")
            return
        
        async with self.session_factory() as session:
            result = await session.execute(
                "DELETE FROM episodes WHERE id = :id RETURNING id",
                {"id": episode_id}
            )
            deleted = result.fetchone()
            
            if not deleted:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                context.set_details(f"Episode {episode_id} not found")
                return
            
            await session.commit()
            
            return {
                "status": "SUCCESS",
                "message": f"Episode {episode_id} deleted",
                "request_id": str(uuid.uuid4())
            }


async def serve():
    """Start the gRPC server"""
    port = os.getenv("SERVICE_PORT", "50051")
    db_url = os.getenv("DATABASE_URL", "postgresql+asyncpg://aegis:aegis_secret@localhost:5432/aegis")
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
    
    # Convert to async URL if needed
    if "postgresql://" in db_url and "+asyncpg" not in db_url:
        db_url = db_url.replace("postgresql://", "postgresql+asyncpg://")
    
    server = aio.server(futures.ThreadPoolExecutor(max_workers=10))
    
    servicer = IngestServicer(db_url, redis_url)
    
    # Note: In production, you would add the generated servicer here:
    # ingest_pb2_grpc.add_IngestServiceServicer_to_server(servicer, server)
    
    server.add_insecure_port(f"[::]:{port}")
    
    logger.info("starting_ingest_service", port=port)
    await server.start()
    
    try:
        await server.wait_for_termination()
    except KeyboardInterrupt:
        logger.info("shutting_down_ingest_service")
        await server.stop(5)


if __name__ == "__main__":
    asyncio.run(serve())

