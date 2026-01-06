"""
Episodes Router - Ingest and Episode Intelligence Object management
"""
from typing import Optional, List
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, UploadFile, File, Form, Query
from pydantic import BaseModel, Field

router = APIRouter()


# Pydantic models
class IngestMediaRequest(BaseModel):
    title: str = Field(..., description="Title of the episode")
    description: Optional[str] = Field(None, description="Episode description")
    url: Optional[str] = Field(None, description="URL to media file")
    creator_notes: Optional[str] = Field(None, description="Creator notes")
    guest_names: Optional[List[str]] = Field(default_factory=list, description="Guest names")
    transcribe: bool = Field(True, description="Auto-transcribe the media")
    metadata: Optional[dict] = Field(default_factory=dict, description="Custom metadata")


class IngestResponse(BaseModel):
    episode_id: str
    job_id: str
    status: str
    message: str


class EpisodeResponse(BaseModel):
    id: str
    title: str
    description: Optional[str]
    duration_seconds: Optional[float]
    processing_status: str
    guests: Optional[List[str]]
    creator_notes: Optional[str]


class EpisodeListResponse(BaseModel):
    episodes: List[EpisodeResponse]
    pagination: dict


class UpdateEpisodeRequest(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    creator_notes: Optional[str] = None
    guests: Optional[List[str]] = None


@router.post("/ingest", response_model=IngestResponse)
async def ingest_media(request: Request, data: IngestMediaRequest):
    """
    Ingest new media content.
    
    Starts the ingestion pipeline which includes:
    - Media download/upload
    - Transcription (if enabled)
    - Topic segmentation
    - Entity extraction
    - Creating the Episode Intelligence Object
    """
    # In production, this would call the gRPC service
    # For now, return mock response
    return IngestResponse(
        episode_id="ep_" + "a" * 32,
        job_id="job_" + "b" * 32,
        status="PENDING",
        message="Media ingestion queued successfully"
    )


@router.post("/upload", response_model=IngestResponse)
async def upload_media(
    request: Request,
    file: UploadFile = File(...),
    title: str = Form(...),
    description: Optional[str] = Form(None),
    creator_notes: Optional[str] = Form(None),
    transcribe: bool = Form(True)
):
    """
    Upload media file directly.
    
    Accepts video files and starts the ingestion pipeline.
    """
    # Validate file type
    allowed_types = ["video/mp4", "video/webm", "video/quicktime", "audio/mpeg", "audio/wav"]
    if file.content_type not in allowed_types:
        raise HTTPException(400, f"File type {file.content_type} not supported")
    
    return IngestResponse(
        episode_id="ep_" + "c" * 32,
        job_id="job_" + "d" * 32,
        status="PENDING",
        message=f"File '{file.filename}' uploaded and queued for processing"
    )


@router.get("/jobs/{job_id}")
async def get_ingest_status(request: Request, job_id: str):
    """Get the status of an ingestion job"""
    return {
        "job_id": job_id,
        "episode_id": "ep_" + "a" * 32,
        "status": "IN_PROGRESS",
        "progress": 45.5,
        "current_step": "Transcribing audio",
        "error_message": None
    }


@router.get("/", response_model=EpisodeListResponse)
async def list_episodes(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None
):
    """List all episodes with pagination"""
    return EpisodeListResponse(
        episodes=[
            EpisodeResponse(
                id="ep_" + "a" * 32,
                title="Sample Episode",
                description="A sample episode for testing",
                duration_seconds=1800.0,
                processing_status="COMPLETED",
                guests=["Guest 1", "Guest 2"],
                creator_notes="Test notes"
            )
        ],
        pagination={
            "total_items": 1,
            "total_pages": 1,
            "current_page": page,
            "page_size": page_size
        }
    )


@router.get("/{episode_id}", response_model=EpisodeResponse)
async def get_episode(request: Request, episode_id: str):
    """Get episode by ID (Episode Intelligence Object)"""
    return EpisodeResponse(
        id=episode_id,
        title="Sample Episode",
        description="A sample episode",
        duration_seconds=1800.0,
        processing_status="COMPLETED",
        guests=["Guest 1"],
        creator_notes="Notes"
    )


@router.get("/{episode_id}/full")
async def get_full_episode(request: Request, episode_id: str):
    """Get full Episode Intelligence Object with all data"""
    return {
        "id": episode_id,
        "title": "Sample Episode",
        "description": "A sample episode for testing",
        "duration_seconds": 1800.0,
        "transcript": [
            {
                "time_range": {"start_seconds": 0, "end_seconds": 30},
                "speaker": "Host",
                "text": "Welcome to the show...",
                "confidence": 0.95
            }
        ],
        "topics": [
            {
                "time_range": {"start_seconds": 0, "end_seconds": 300},
                "topic": "Introduction",
                "summary": "Episode introduction and overview",
                "keywords": ["welcome", "overview", "introduction"]
            }
        ],
        "entities": [
            {
                "name": "Guest Name",
                "entity_type": "PERSON",
                "confidence": 0.9
            }
        ],
        "claims": [
            {
                "text": "Key claim from the episode",
                "certainty_score": 0.8
            }
        ],
        "processing_status": "COMPLETED"
    }


@router.patch("/{episode_id}", response_model=EpisodeResponse)
async def update_episode(request: Request, episode_id: str, data: UpdateEpisodeRequest):
    """Update episode metadata"""
    return EpisodeResponse(
        id=episode_id,
        title=data.title or "Updated Episode",
        description=data.description,
        duration_seconds=1800.0,
        processing_status="COMPLETED",
        guests=data.guests,
        creator_notes=data.creator_notes
    )


@router.delete("/{episode_id}")
async def delete_episode(request: Request, episode_id: str):
    """Delete an episode"""
    return {
        "status": "SUCCESS",
        "message": f"Episode {episode_id} deleted"
    }


@router.post("/{episode_id}/analyze")
async def analyze_episode(request: Request, episode_id: str):
    """
    Trigger content intelligence analysis on an episode.
    
    Runs:
    - Narrative arc detection
    - Segment classification
    - Claim extraction
    - Audience intent identification
    """
    return {
        "episode_id": episode_id,
        "job_id": "analysis_" + "e" * 32,
        "status": "PENDING",
        "message": "Analysis job queued"
    }


@router.get("/{episode_id}/narrative")
async def get_narrative_graph(request: Request, episode_id: str):
    """Get narrative graph for an episode"""
    return {
        "episode_id": episode_id,
        "nodes": [
            {
                "id": "node_1",
                "segment_type": "EXPLANATION",
                "content_summary": "Introduction and context",
                "importance_score": 0.7
            }
        ],
        "edges": [],
        "arcs": [
            {
                "id": "arc_1",
                "title": "Main Story Arc",
                "setup": {"content_summary": "Problem introduction"},
                "tension": {"content_summary": "Challenge presented"},
                "insight": {"content_summary": "Key realization"},
                "payoff": {"content_summary": "Resolution"},
                "completeness_score": 0.85,
                "engagement_potential": 0.75
            }
        ]
    }

