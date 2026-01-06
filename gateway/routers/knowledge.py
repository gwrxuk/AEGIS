"""
Knowledge Router - Knowledge base and learning loop
"""
from typing import Optional, List

from fastapi import APIRouter, HTTPException, Request, Query
from pydantic import BaseModel, Field

router = APIRouter()


class StoreLearningRequest(BaseModel):
    title: str
    description: str
    category: str = Field(..., description="TITLE_FORMULA, HOOK_PATTERN, RETENTION_STRUCTURE, THUMBNAIL_STYLE, TIMING_INSIGHT, PLATFORM_BEHAVIOR, AUDIENCE_PREFERENCE, FAILURE_MODE")
    tags: Optional[List[str]] = Field(default_factory=list)
    impact_score: float = Field(0.5, ge=0, le=1)
    supporting_asset_ids: Optional[List[str]] = None
    source_experiment_id: Optional[str] = None


class LearningResponse(BaseModel):
    id: str
    title: str
    description: str
    category: str
    tags: List[str]
    impact_score: float
    times_validated: int
    status: str


class StoreTemplateRequest(BaseModel):
    name: str
    template_type: str = Field(..., description="TITLE_TEMPLATE, HOOK_TEMPLATE, DESCRIPTION_TEMPLATE, CTA_TEMPLATE, THUMBNAIL_CONCEPT")
    template_text: str
    variables: List[str] = Field(default_factory=list, description="Placeholders in template like {topic}, {emotion}")
    applicable_content_types: Optional[List[str]] = None
    applicable_platforms: Optional[List[str]] = None


class TemplateResponse(BaseModel):
    id: str
    name: str
    template_type: str
    template_text: str
    variables: List[str]
    effectiveness_score: float
    times_used: int


class StoreBestPracticeRequest(BaseModel):
    title: str
    description: str
    platform: str
    content_type: Optional[str] = None
    category: str = Field(..., description="POSTING_STRATEGY, FORMAT_SPECS, ENGAGEMENT_TACTICS, ALGORITHM_BEHAVIOR, AUDIENCE_BUILDING, CONTENT_STRATEGY")
    action_items: List[str]
    avoid_items: Optional[List[str]] = Field(default_factory=list)


class BestPracticeResponse(BaseModel):
    id: str
    title: str
    description: str
    platform: str
    category: str
    action_items: List[str]
    avoid_items: List[str]
    confidence: float


class CreatePlaybookRequest(BaseModel):
    name: str
    description: str
    applicable_platforms: List[str]
    applicable_content_types: Optional[List[str]] = None
    steps: List[dict]


class PlaybookResponse(BaseModel):
    id: str
    name: str
    description: str
    applicable_platforms: List[str]
    steps: List[dict]
    success_rate: float
    times_used: int


class KnowledgeSearchResult(BaseModel):
    type: str
    id: str
    title: str
    summary: str
    relevance_score: float


@router.post("/learnings", response_model=LearningResponse)
async def store_learning(request: Request, data: StoreLearningRequest):
    """
    Store a new learning/insight in the knowledge base.
    
    Categories:
    - TITLE_FORMULA: Winning title structures
    - HOOK_PATTERN: Effective hook techniques
    - RETENTION_STRUCTURE: Patterns that improve watch time
    - THUMBNAIL_STYLE: Visual approaches that work
    - TIMING_INSIGHT: Optimal posting times
    - PLATFORM_BEHAVIOR: Platform-specific quirks
    - AUDIENCE_PREFERENCE: What your audience responds to
    - FAILURE_MODE: What doesn't work (equally valuable!)
    """
    return LearningResponse(
        id="learn_" + "a" * 32,
        title=data.title,
        description=data.description,
        category=data.category,
        tags=data.tags or [],
        impact_score=data.impact_score,
        times_validated=0,
        status="HYPOTHESIS"
    )


@router.get("/learnings", response_model=dict)
async def search_learnings(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category: Optional[str] = None,
    tags: Optional[List[str]] = Query(None),
    min_impact_score: Optional[float] = None
):
    """Search and list learnings"""
    return {
        "learnings": [
            LearningResponse(
                id="learn_1",
                title="Curiosity gaps increase CTR",
                description="Titles with curiosity gaps see 15-25% higher CTR",
                category="TITLE_FORMULA",
                tags=["titles", "ctr", "curiosity"],
                impact_score=0.85,
                times_validated=12,
                status="VALIDATED"
            ).model_dump()
        ],
        "pagination": {
            "total_items": 1,
            "total_pages": 1,
            "current_page": page,
            "page_size": page_size
        }
    }


@router.get("/learnings/{learning_id}", response_model=LearningResponse)
async def get_learning(request: Request, learning_id: str):
    """Get a specific learning"""
    return LearningResponse(
        id=learning_id,
        title="Sample Learning",
        description="Learning description",
        category="TITLE_FORMULA",
        tags=[],
        impact_score=0.5,
        times_validated=0,
        status="HYPOTHESIS"
    )


@router.patch("/learnings/{learning_id}/validate")
async def validate_learning(request: Request, learning_id: str, success: bool = True):
    """Mark a learning as validated (or not)"""
    return {
        "id": learning_id,
        "status": "VALIDATED" if success else "DEPRECATED",
        "times_validated": 1,
        "message": "Learning validation recorded"
    }


@router.post("/templates", response_model=TemplateResponse)
async def store_template(request: Request, data: StoreTemplateRequest):
    """
    Store a reusable content template.
    
    Template types:
    - TITLE_TEMPLATE: "Why {topic} is {emotion}"
    - HOOK_TEMPLATE: "What if I told you {revelation}..."
    - DESCRIPTION_TEMPLATE: Chapter-based descriptions
    - CTA_TEMPLATE: Call-to-action patterns
    - THUMBNAIL_CONCEPT: Visual direction templates
    """
    return TemplateResponse(
        id="tmpl_" + "a" * 32,
        name=data.name,
        template_type=data.template_type,
        template_text=data.template_text,
        variables=data.variables,
        effectiveness_score=0.0,
        times_used=0
    )


@router.get("/templates", response_model=dict)
async def get_templates(
    request: Request,
    template_type: Optional[str] = None,
    content_type: Optional[str] = None,
    platform: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100)
):
    """Get templates by type and filters"""
    return {
        "templates": [
            TemplateResponse(
                id="tmpl_1",
                name="Curiosity Gap Title",
                template_type="TITLE_TEMPLATE",
                template_text="Why {topic} {action} (and what it means for {audience})",
                variables=["topic", "action", "audience"],
                effectiveness_score=0.78,
                times_used=45
            ).model_dump()
        ],
        "pagination": {
            "total_items": 1,
            "total_pages": 1,
            "current_page": page,
            "page_size": page_size
        }
    }


@router.post("/best-practices", response_model=BestPracticeResponse)
async def store_best_practice(request: Request, data: StoreBestPracticeRequest):
    """
    Store a platform best practice.
    
    Categories:
    - POSTING_STRATEGY: When and how often to post
    - FORMAT_SPECS: Technical requirements
    - ENGAGEMENT_TACTICS: How to drive interaction
    - ALGORITHM_BEHAVIOR: Platform algorithm insights
    - AUDIENCE_BUILDING: Growing your following
    - CONTENT_STRATEGY: What content works
    """
    return BestPracticeResponse(
        id="bp_" + "a" * 32,
        title=data.title,
        description=data.description,
        platform=data.platform,
        category=data.category,
        action_items=data.action_items,
        avoid_items=data.avoid_items or [],
        confidence=0.5
    )


@router.get("/best-practices", response_model=dict)
async def get_best_practices(
    request: Request,
    platform: Optional[str] = None,
    content_type: Optional[str] = None,
    category: Optional[str] = None
):
    """Get best practices by platform and category"""
    return {
        "best_practices": [
            BestPracticeResponse(
                id="bp_1",
                title="YouTube Shorts Posting Strategy",
                description="Optimal posting cadence for Shorts",
                platform="YOUTUBE_SHORTS",
                category="POSTING_STRATEGY",
                action_items=[
                    "Post 1-3 Shorts daily",
                    "Space posts at least 4 hours apart",
                    "Use trending sounds within 48 hours of trend"
                ],
                avoid_items=[
                    "Posting more than 5 per day",
                    "Reposting same content twice"
                ],
                confidence=0.85
            ).model_dump()
        ]
    }


@router.get("/search")
async def query_knowledge(
    request: Request,
    query: str = Query(..., description="Natural language search query"),
    max_results: int = Query(10, ge=1, le=50),
    knowledge_types: Optional[List[str]] = Query(None)
):
    """
    Semantic search across the entire knowledge base.
    
    Uses vector similarity to find relevant:
    - Learnings
    - Templates
    - Best Practices
    - Playbooks
    """
    return {
        "results": [
            KnowledgeSearchResult(
                type="KNOWLEDGE_LEARNING",
                id="learn_1",
                title="Curiosity gaps increase CTR",
                summary="Titles with curiosity gaps see 15-25% higher CTR",
                relevance_score=0.92
            ).model_dump(),
            KnowledgeSearchResult(
                type="KNOWLEDGE_TEMPLATE",
                id="tmpl_1",
                title="Curiosity Gap Title Template",
                summary="Why {topic} {action}...",
                relevance_score=0.87
            ).model_dump()
        ]
    }


@router.post("/playbooks", response_model=PlaybookResponse)
async def create_playbook(request: Request, data: CreatePlaybookRequest):
    """
    Create a reusable playbook combining learnings and templates.
    
    Playbooks encode your best workflows:
    - Launch sequence for new videos
    - Repurposing workflow
    - A/B testing process
    """
    return PlaybookResponse(
        id="play_" + "a" * 32,
        name=data.name,
        description=data.description,
        applicable_platforms=data.applicable_platforms,
        steps=data.steps,
        success_rate=0.0,
        times_used=0
    )


@router.get("/playbooks", response_model=dict)
async def get_playbooks(
    request: Request,
    platform: Optional[str] = None,
    content_type: Optional[str] = None
):
    """Get playbooks by platform"""
    return {
        "playbooks": [
            PlaybookResponse(
                id="play_1",
                name="Video Launch Sequence",
                description="Standard workflow for launching new videos",
                applicable_platforms=["YOUTUBE"],
                steps=[
                    {"order": 1, "title": "Finalize title", "action_type": "packaging"},
                    {"order": 2, "title": "Create thumbnail", "action_type": "packaging"},
                    {"order": 3, "title": "Schedule premiere", "action_type": "distribution"},
                    {"order": 4, "title": "Prepare community post", "action_type": "distribution"},
                    {"order": 5, "title": "Post Shorts teaser", "action_type": "distribution"}
                ],
                success_rate=0.82,
                times_used=34
            ).model_dump()
        ]
    }


@router.get("/playbooks/{playbook_id}", response_model=PlaybookResponse)
async def get_playbook(request: Request, playbook_id: str):
    """Get a specific playbook"""
    return PlaybookResponse(
        id=playbook_id,
        name="Sample Playbook",
        description="A sample playbook",
        applicable_platforms=[],
        steps=[],
        success_rate=0.0,
        times_used=0
    )


@router.patch("/playbooks/{playbook_id}/use")
async def record_playbook_use(request: Request, playbook_id: str, success: bool = True):
    """Record usage of a playbook and its success"""
    return {
        "id": playbook_id,
        "times_used": 1,
        "success_rate": 1.0 if success else 0.0,
        "message": "Playbook usage recorded"
    }

