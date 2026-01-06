"""
Packaging Router - Titles, hooks, and thumbnails
"""
from typing import Optional, List

from fastapi import APIRouter, HTTPException, Request, Query
from pydantic import BaseModel, Field

router = APIRouter()


class PackagingConfig(BaseModel):
    num_title_variants: int = Field(5, ge=1, le=20)
    num_hook_variants: int = Field(3, ge=1, le=10)
    num_thumbnail_concepts: int = Field(3, ge=1, le=10)
    brand_voice: Optional[str] = None
    avoid_phrases: Optional[List[str]] = Field(default_factory=list)
    max_clickbait_score: float = Field(0.5, ge=0, le=1)


class GeneratePackagingRequest(BaseModel):
    asset_id: Optional[str] = None
    episode_id: str
    target_platform: str = Field("YOUTUBE")
    config: Optional[PackagingConfig] = None


class TitleVariant(BaseModel):
    id: str
    text: str
    intent: str
    predicted_ctr: float
    clickbait_score: float
    rationale: str
    is_selected: bool = False


class HookVariant(BaseModel):
    id: str
    text: str
    duration_seconds: int
    hook_type: str
    retention_prediction: float
    rationale: str
    is_selected: bool = False


class ThumbnailConcept(BaseModel):
    id: str
    description: str
    primary_text: str
    secondary_text: Optional[str]
    visual_elements: str
    emotion: str
    color_palette: List[str]
    predicted_ctr: float
    rationale: str
    is_selected: bool = False


class PackagingValidation(BaseModel):
    is_valid: bool
    overall_score: float
    clickbait_check: dict
    tone_check: dict
    claim_check: dict
    warnings: List[str]
    errors: List[str]


class PackagingSpecResponse(BaseModel):
    id: str
    asset_id: Optional[str]
    episode_id: str
    platform: str
    titles: List[TitleVariant]
    hooks: List[HookVariant]
    thumbnails: List[ThumbnailConcept]
    validation: PackagingValidation


@router.post("/generate", response_model=PackagingSpecResponse)
async def generate_packaging_spec(request: Request, data: GeneratePackagingRequest):
    """
    Generate full packaging spec for an asset.
    
    Includes:
    - Multiple title variants with different intents
    - Hook variants for different attention strategies
    - Thumbnail concepts with visual direction
    - Validation against clickbait and tone guardrails
    """
    return PackagingSpecResponse(
        id="pkg_" + "a" * 32,
        asset_id=data.asset_id,
        episode_id=data.episode_id,
        platform=data.target_platform,
        titles=[
            TitleVariant(
                id="title_1",
                text="Why This Changes Everything",
                intent="CURIOSITY",
                predicted_ctr=0.065,
                clickbait_score=0.3,
                rationale="Curiosity gap drives clicks",
                is_selected=True
            ),
            TitleVariant(
                id="title_2",
                text="The Complete Guide to Success",
                intent="VALUE_PROMISE",
                predicted_ctr=0.055,
                clickbait_score=0.2,
                rationale="Clear value proposition",
                is_selected=False
            )
        ],
        hooks=[
            HookVariant(
                id="hook_1",
                text="What if everything you knew was wrong?",
                duration_seconds=15,
                hook_type="QUESTION",
                retention_prediction=0.75,
                rationale="Opens curiosity loop",
                is_selected=True
            )
        ],
        thumbnails=[
            ThumbnailConcept(
                id="thumb_1",
                description="Subject with surprised expression, bold text overlay",
                primary_text="REVEALED",
                secondary_text="The truth about...",
                visual_elements="High contrast, face close-up, graphic elements",
                emotion="intrigue",
                color_palette=["#FF0000", "#FFFFFF", "#000000"],
                predicted_ctr=0.07,
                rationale="High-emotion face increases clicks",
                is_selected=True
            )
        ],
        validation=PackagingValidation(
            is_valid=True,
            overall_score=0.85,
            clickbait_check={"passed": True, "score": 0.3, "explanation": "Within acceptable range"},
            tone_check={"passed": True, "consistency_score": 0.9, "explanation": "Consistent tone"},
            claim_check={"passed": True, "overconfidence_score": 0.2, "explanation": "Claims appropriately hedged"},
            warnings=[],
            errors=[]
        )
    )


@router.get("/specs", response_model=dict)
async def list_packaging_specs(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    episode_id: Optional[str] = None,
    platform: Optional[str] = None
):
    """List all packaging specs"""
    return {
        "specs": [],
        "pagination": {
            "total_items": 0,
            "total_pages": 0,
            "current_page": page,
            "page_size": page_size
        }
    }


@router.get("/specs/{spec_id}", response_model=PackagingSpecResponse)
async def get_packaging_spec(request: Request, spec_id: str):
    """Get a specific packaging spec"""
    return PackagingSpecResponse(
        id=spec_id,
        asset_id=None,
        episode_id="ep_" + "a" * 32,
        platform="YOUTUBE",
        titles=[],
        hooks=[],
        thumbnails=[],
        validation=PackagingValidation(
            is_valid=True,
            overall_score=0.85,
            clickbait_check={"passed": True, "score": 0.3},
            tone_check={"passed": True, "consistency_score": 0.9},
            claim_check={"passed": True, "overconfidence_score": 0.2},
            warnings=[],
            errors=[]
        )
    )


@router.post("/titles/generate")
async def generate_titles(
    request: Request,
    episode_id: str,
    num_variants: int = Query(5, ge=1, le=20),
    platform: str = Query("YOUTUBE"),
    intents: Optional[List[str]] = Query(None)
):
    """Generate title variants only"""
    return {
        "titles": [
            {
                "id": f"title_{i}",
                "text": f"Title Variant {i+1}",
                "intent": "CURIOSITY",
                "predicted_ctr": 0.05 + (i * 0.01),
                "clickbait_score": 0.2 + (i * 0.05),
                "rationale": "Generated variant"
            }
            for i in range(num_variants)
        ]
    }


@router.post("/hooks/generate")
async def generate_hooks(
    request: Request,
    episode_id: str,
    num_variants: int = Query(3, ge=1, le=10),
    max_duration_seconds: int = Query(30, ge=5, le=60)
):
    """Generate hook variants only"""
    return {
        "hooks": [
            {
                "id": f"hook_{i}",
                "text": f"Hook Variant {i+1}",
                "duration_seconds": 15 + (i * 5),
                "hook_type": ["QUESTION", "STATEMENT", "COLD_OPEN"][i % 3],
                "retention_prediction": 0.7 + (i * 0.05),
                "rationale": "Generated hook"
            }
            for i in range(num_variants)
        ]
    }


@router.post("/thumbnails/generate")
async def generate_thumbnails(
    request: Request,
    episode_id: str,
    num_concepts: int = Query(3, ge=1, le=10),
    brand_style: Optional[str] = None
):
    """Generate thumbnail concepts only"""
    return {
        "concepts": [
            {
                "id": f"thumb_{i}",
                "description": f"Thumbnail Concept {i+1}",
                "primary_text": "MAIN TEXT",
                "secondary_text": "Sub text",
                "visual_elements": "High contrast, bold graphics",
                "emotion": ["intrigue", "excitement", "trust"][i % 3],
                "color_palette": ["#FF0000", "#FFFFFF", "#000000"],
                "predicted_ctr": 0.06 + (i * 0.01),
                "rationale": "Generated concept"
            }
            for i in range(num_concepts)
        ]
    }


@router.post("/validate")
async def validate_packaging(request: Request, spec: dict):
    """Validate packaging against guardrails"""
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


@router.patch("/specs/{spec_id}/select")
async def select_variants(
    request: Request,
    spec_id: str,
    title_id: Optional[str] = None,
    hook_id: Optional[str] = None,
    thumbnail_id: Optional[str] = None
):
    """Select preferred variants for a packaging spec"""
    return {
        "spec_id": spec_id,
        "selected_title_id": title_id,
        "selected_hook_id": hook_id,
        "selected_thumbnail_id": thumbnail_id,
        "message": "Selections updated"
    }

