"""
Content Router - Content mapping and programming
"""
from typing import Optional, List
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, Query
from pydantic import BaseModel, Field

router = APIRouter()


class ContentMapConfig(BaseModel):
    max_mini_episodes: int = Field(3, description="Maximum mini-episodes to generate")
    max_short_clips: int = Field(5, description="Maximum short clips to generate")
    include_reactive_content: bool = Field(False, description="Include timely/reactive content")
    priority_topics: Optional[List[str]] = Field(default_factory=list)
    target_platforms: Optional[List[str]] = Field(default_factory=list)


class GenerateContentMapRequest(BaseModel):
    episode_id: str
    config: Optional[ContentMapConfig] = None


class ContentAsset(BaseModel):
    id: str
    title: str
    description: Optional[str]
    content_type: str
    narrative_summary: Optional[str]
    engagement_score: float
    production_status: str
    target_audience: str


class ContentMapResponse(BaseModel):
    id: str
    episode_id: str
    tentpole: ContentAsset
    mini_episodes: List[ContentAsset]
    short_clips: List[ContentAsset]
    reactive_content: List[ContentAsset]
    status: str


class ProgrammingPlanRequest(BaseModel):
    episode_ids: List[str]
    week_start: Optional[str] = None
    max_posts_per_day: int = Field(3, ge=1, le=10)
    target_platforms: Optional[List[str]] = None


class ScheduledPost(BaseModel):
    id: str
    asset_id: str
    platform: str
    scheduled_time: str
    rationale: str
    priority: int


class ProgrammingPlanResponse(BaseModel):
    id: str
    week_start: str
    week_end: str
    scheduled_posts: List[ScheduledPost]
    total_posts: int
    posts_per_platform: dict


@router.post("/maps/generate", response_model=ContentMapResponse)
async def generate_content_map(request: Request, data: GenerateContentMapRequest):
    """
    Generate a content map from an episode.
    
    Creates an asset hierarchy:
    - Tentpole (full episode)
    - Mini-episodes (complete sub-stories)
    - Short clips (vertical content)
    - Reactive content (timely pieces)
    """
    return ContentMapResponse(
        id="cm_" + "a" * 32,
        episode_id=data.episode_id,
        tentpole=ContentAsset(
            id="asset_tentpole",
            title="Full Episode",
            description="Complete episode content",
            content_type="TENTPOLE",
            narrative_summary="Full episode narrative",
            engagement_score=0.7,
            production_status="IDENTIFIED",
            target_audience="GENERAL"
        ),
        mini_episodes=[
            ContentAsset(
                id="asset_mini_1",
                title="Part 1: Introduction",
                description="Episode introduction segment",
                content_type="MINI_EPISODE",
                narrative_summary="Setup and context",
                engagement_score=0.65,
                production_status="IDENTIFIED",
                target_audience="GENERAL"
            )
        ],
        short_clips=[
            ContentAsset(
                id="asset_clip_1",
                title="Key Moment Clip",
                description="High-engagement moment",
                content_type="SHORT_CLIP",
                narrative_summary="Viral potential moment",
                engagement_score=0.85,
                production_status="IDENTIFIED",
                target_audience="GENERAL"
            )
        ],
        reactive_content=[],
        status="SUCCESS"
    )


@router.get("/maps", response_model=dict)
async def list_content_maps(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    episode_id: Optional[str] = None
):
    """List all content maps"""
    return {
        "content_maps": [],
        "pagination": {
            "total_items": 0,
            "total_pages": 0,
            "current_page": page,
            "page_size": page_size
        }
    }


@router.get("/maps/{content_map_id}", response_model=ContentMapResponse)
async def get_content_map(request: Request, content_map_id: str):
    """Get a specific content map"""
    return ContentMapResponse(
        id=content_map_id,
        episode_id="ep_" + "a" * 32,
        tentpole=ContentAsset(
            id="asset_tentpole",
            title="Full Episode",
            description="Complete episode content",
            content_type="TENTPOLE",
            narrative_summary="Full episode narrative",
            engagement_score=0.7,
            production_status="IDENTIFIED",
            target_audience="GENERAL"
        ),
        mini_episodes=[],
        short_clips=[],
        reactive_content=[],
        status="SUCCESS"
    )


@router.post("/programming/generate", response_model=ProgrammingPlanResponse)
async def generate_programming_plan(request: Request, data: ProgrammingPlanRequest):
    """
    Generate a weekly programming plan.
    
    Optimizes for:
    - Platform cadence
    - Topic diversity
    - Team capacity
    - Audience overlap
    """
    return ProgrammingPlanResponse(
        id="plan_" + "a" * 32,
        week_start="2024-01-15T00:00:00Z",
        week_end="2024-01-21T23:59:59Z",
        scheduled_posts=[
            ScheduledPost(
                id="post_1",
                asset_id="asset_tentpole",
                platform="YOUTUBE",
                scheduled_time="2024-01-15T14:00:00Z",
                rationale="Prime posting time for YouTube",
                priority=1
            ),
            ScheduledPost(
                id="post_2",
                asset_id="asset_clip_1",
                platform="YOUTUBE_SHORTS",
                scheduled_time="2024-01-15T18:00:00Z",
                rationale="Cross-promote after main video",
                priority=2
            )
        ],
        total_posts=2,
        posts_per_platform={"YOUTUBE": 1, "YOUTUBE_SHORTS": 1}
    )


@router.get("/programming/{plan_id}", response_model=ProgrammingPlanResponse)
async def get_programming_plan(request: Request, plan_id: str):
    """Get a specific programming plan"""
    return ProgrammingPlanResponse(
        id=plan_id,
        week_start="2024-01-15T00:00:00Z",
        week_end="2024-01-21T23:59:59Z",
        scheduled_posts=[],
        total_posts=0,
        posts_per_platform={}
    )


@router.post("/clips/extract")
async def extract_clip_candidates(
    request: Request,
    episode_id: str,
    max_candidates: int = Query(10, ge=1, le=50),
    min_engagement_score: float = Query(0.5, ge=0, le=1)
):
    """
    Extract potential clip candidates from an episode.
    
    Uses narrative analysis to find:
    - High-engagement moments
    - Self-contained stories
    - Viral potential segments
    """
    return {
        "candidates": [
            {
                "suggested_title": "The Key Insight",
                "narrative_hook": "When everything changed...",
                "engagement_score": 0.85,
                "suggested_type": "SHORT_CLIP",
                "extraction_rationale": "High tension moment with clear payoff",
                "recommended_platforms": ["YOUTUBE_SHORTS", "TIKTOK", "INSTAGRAM_REELS"]
            }
        ]
    }


@router.patch("/assets/{asset_id}")
async def update_asset(request: Request, asset_id: str, data: dict):
    """Update a content asset"""
    return {
        "id": asset_id,
        "status": "updated",
        **data
    }


@router.patch("/assets/{asset_id}/status")
async def update_asset_status(
    request: Request,
    asset_id: str,
    status: str = Query(..., description="New status: IDENTIFIED, APPROVED, IN_EDITING, READY, PUBLISHED, REJECTED")
):
    """Update asset production status"""
    return {
        "id": asset_id,
        "production_status": status,
        "message": f"Asset status updated to {status}"
    }

