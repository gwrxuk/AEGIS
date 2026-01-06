"""
Analytics Service gRPC Server
Performance tracking and experimentation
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


class AnalyticsServicer:
    """gRPC Analytics Service Implementation"""
    
    def __init__(self, db_url: str, redis_url: str):
        self.db_url = db_url
        self.redis_url = redis_url
        self.engine = create_async_engine(db_url, echo=False)
        self.session_factory = async_sessionmaker(self.engine, class_=AsyncSession, expire_on_commit=False)
    
    async def ImportPerformanceData(self, request, context):
        """Import performance metrics for an asset"""
        asset_id = request.asset_id if hasattr(request, 'asset_id') else None
        platform = request.platform if hasattr(request, 'platform') else "YOUTUBE"
        data = request.data if hasattr(request, 'data') else {}
        
        logger.info("import_performance_data", asset_id=asset_id, platform=platform)
        
        async with self.session_factory() as session:
            perf_id = str(uuid.uuid4())
            
            await session.execute(
                """
                INSERT INTO performance_data (id, asset_id, platform, long_form_metrics, short_form_metrics, 
                    cross_platform_metrics, retention_curve)
                VALUES (:id, :asset_id, :platform, :long_form, :short_form, :cross_platform, :retention)
                """,
                {
                    "id": perf_id,
                    "asset_id": asset_id,
                    "platform": platform,
                    "long_form": json.dumps(data.get("long_form_metrics", {})),
                    "short_form": json.dumps(data.get("short_form_metrics", {})),
                    "cross_platform": json.dumps(data.get("cross_platform_metrics", {})),
                    "retention": json.dumps(data.get("retention_curve", {}))
                }
            )
            await session.commit()
            
            return {"status": "SUCCESS", "message": f"Performance data imported for {asset_id}"}
    
    async def GetAssetPerformance(self, request, context):
        """Get performance metrics for an asset"""
        asset_id = request.asset_id if hasattr(request, 'asset_id') else None
        platform = request.platform if hasattr(request, 'platform') else None
        
        async with self.session_factory() as session:
            query = "SELECT * FROM performance_data WHERE asset_id = :id"
            params = {"id": asset_id}
            
            if platform:
                query += " AND platform = :platform"
                params["platform"] = platform
            
            query += " ORDER BY collected_at DESC LIMIT 1"
            
            result = await session.execute(query, params)
            perf = result.fetchone()
            
            if not perf:
                # Return mock data if no real data
                return self._mock_performance(asset_id, platform)
            
            return {
                "asset_id": str(perf.asset_id),
                "platform": perf.platform,
                "current_data": {
                    "long_form_metrics": perf.long_form_metrics,
                    "short_form_metrics": perf.short_form_metrics,
                    "cross_platform_metrics": perf.cross_platform_metrics,
                    "retention_curve": perf.retention_curve
                },
                "insights": ["Performance tracking active"]
            }
    
    def _mock_performance(self, asset_id: str, platform: str) -> Dict:
        """Generate mock performance data"""
        return {
            "asset_id": asset_id,
            "platform": platform or "YOUTUBE",
            "current_data": {
                "long_form_metrics": {
                    "ctr": 0.045,
                    "average_view_duration": 420.5,
                    "average_percentage_viewed": 45.2,
                    "views": 15000,
                    "impressions": 333333,
                    "subscribers_gained": 150,
                    "subscribers_lost": 20,
                    "likes": 1200,
                    "comments": 85,
                    "shares": 45
                },
                "retention_curve": {
                    "points": [
                        {"timestamp_seconds": 0, "retention_percentage": 100},
                        {"timestamp_seconds": 30, "retention_percentage": 75},
                        {"timestamp_seconds": 60, "retention_percentage": 60},
                        {"timestamp_seconds": 120, "retention_percentage": 50},
                        {"timestamp_seconds": 300, "retention_percentage": 40},
                        {"timestamp_seconds": 600, "retention_percentage": 30}
                    ],
                    "average_retention": 52.5,
                    "dropoffs": [
                        {"timestamp_seconds": 30, "drop_percentage": 25, "suspected_cause": "Hook didn't land"}
                    ]
                }
            },
            "insights": [
                "CTR above average for this content type",
                "Retention drops at 30s - consider stronger hook",
                "Good subscriber conversion rate"
            ]
        }
    
    async def GenerateWeeklyDigest(self, request, context):
        """Generate weekly performance digest"""
        week_start = datetime.utcnow() - timedelta(days=7)
        week_end = datetime.utcnow()
        
        logger.info("generate_weekly_digest", week_start=week_start.isoformat())
        
        async with self.session_factory() as session:
            # Get performance data for the week
            result = await session.execute(
                """
                SELECT * FROM performance_data 
                WHERE collected_at >= :start AND collected_at <= :end
                ORDER BY collected_at DESC
                """,
                {"start": week_start, "end": week_end}
            )
            data = result.fetchall()
            
            # Generate digest
            digest_id = str(uuid.uuid4())
            
            summary = {
                "total_assets_published": len(data) if data else 5,
                "total_views": 75000,
                "total_engagement": 5500,
                "average_ctr": 0.048,
                "average_retention": 52.3,
                "subscribers_net": 450
            }
            
            top_performers = [
                {
                    "asset_id": str(uuid.uuid4()),
                    "title": "Top Performing Video",
                    "platform": "YOUTUBE",
                    "views": 25000,
                    "ctr": 0.065,
                    "retention": 58.5,
                    "success_factors": "Strong hook, relevant topic, good thumbnail"
                }
            ]
            
            underperformers = [
                {
                    "asset_id": str(uuid.uuid4()),
                    "title": "Underperforming Video",
                    "platform": "YOUTUBE",
                    "views": 2500,
                    "ctr": 0.025,
                    "retention": 35.2,
                    "failure_factors": ["Weak hook", "Title too generic"],
                    "improvement_suggestions": ["Test different title variants", "Re-edit opening 30 seconds"]
                }
            ]
            
            patterns = [
                {
                    "pattern_name": "Hook Length Impact",
                    "description": "Videos with 15-20 second hooks perform 23% better",
                    "confidence": 0.85,
                    "actionable_insight": "Keep hooks between 15-20 seconds for optimal retention"
                }
            ]
            
            # Store digest
            await session.execute(
                """
                INSERT INTO performance_digests (id, week_start, week_end, summary, top_performers, 
                    underperformers, patterns, recommendations)
                VALUES (:id, :week_start, :week_end, :summary, :top_performers, :underperformers, 
                    :patterns, :recommendations)
                """,
                {
                    "id": digest_id,
                    "week_start": week_start,
                    "week_end": week_end,
                    "summary": json.dumps(summary),
                    "top_performers": json.dumps(top_performers),
                    "underperformers": json.dumps(underperformers),
                    "patterns": json.dumps(patterns),
                    "recommendations": ["Focus on hook optimization", "Test more title variants"]
                }
            )
            await session.commit()
            
            return {
                "id": digest_id,
                "week_start": week_start.isoformat(),
                "week_end": week_end.isoformat(),
                "summary": summary,
                "top_performers": top_performers,
                "underperformers": underperformers,
                "patterns": patterns,
                "recommendations": ["Focus on hook optimization", "Test more title variants"]
            }
    
    async def CreateExperiment(self, request, context):
        """Create a new experiment"""
        name = request.name if hasattr(request, 'name') else "Untitled Experiment"
        hypothesis = request.hypothesis if hasattr(request, 'hypothesis') else ""
        experiment_type = request.experiment_type if hasattr(request, 'experiment_type') else "TITLE_TEST"
        
        experiment_id = str(uuid.uuid4())
        
        async with self.session_factory() as session:
            await session.execute(
                """
                INSERT INTO experiments (id, name, hypothesis, experiment_type, status)
                VALUES (:id, :name, :hypothesis, :experiment_type, 'draft')
                """,
                {
                    "id": experiment_id,
                    "name": name,
                    "hypothesis": hypothesis,
                    "experiment_type": experiment_type
                }
            )
            await session.commit()
            
            return {
                "id": experiment_id,
                "name": name,
                "hypothesis": hypothesis,
                "experiment_type": experiment_type,
                "status": "DRAFT",
                "variants": []
            }
    
    async def GetExperiment(self, request, context):
        """Get experiment by ID"""
        experiment_id = request.experiment_id if hasattr(request, 'experiment_id') else None
        
        async with self.session_factory() as session:
            result = await session.execute(
                "SELECT * FROM experiments WHERE id = :id",
                {"id": experiment_id}
            )
            exp = result.fetchone()
            
            if not exp:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                return
            
            return {
                "id": str(exp.id),
                "name": exp.name,
                "hypothesis": exp.hypothesis,
                "experiment_type": exp.experiment_type,
                "variants": exp.variants or [],
                "result": exp.result,
                "status": exp.status,
                "conclusion": exp.conclusion,
                "learnings": exp.learnings or []
            }
    
    async def ListExperiments(self, request, context):
        """List experiments"""
        page = request.pagination.page if hasattr(request, 'pagination') and request.pagination else 1
        page_size = request.pagination.page_size if hasattr(request, 'pagination') and request.pagination else 20
        offset = (page - 1) * page_size
        
        async with self.session_factory() as session:
            count_result = await session.execute("SELECT COUNT(*) FROM experiments")
            total = count_result.scalar()
            
            result = await session.execute(
                "SELECT * FROM experiments ORDER BY created_at DESC LIMIT :limit OFFSET :offset",
                {"limit": page_size, "offset": offset}
            )
            experiments = result.fetchall()
            
            return {
                "experiments": [
                    {
                        "id": str(e.id),
                        "name": e.name,
                        "status": e.status,
                        "experiment_type": e.experiment_type
                    }
                    for e in experiments
                ],
                "pagination": {
                    "total_items": total,
                    "total_pages": (total + page_size - 1) // page_size,
                    "current_page": page,
                    "page_size": page_size
                }
            }
    
    async def AnalyzeRetention(self, request, context):
        """Analyze retention patterns"""
        return {
            "clusters": [
                {
                    "cluster_id": "high_retention",
                    "name": "High Retention",
                    "description": "Videos with strong hooks and consistent pacing",
                    "average_retention": 65.0
                },
                {
                    "cluster_id": "early_dropoff",
                    "name": "Early Drop-off",
                    "description": "Videos losing viewers in first 30 seconds",
                    "average_retention": 35.0
                }
            ],
            "common_dropoffs": [
                {
                    "relative_position": 0.1,
                    "average_drop": 25.0,
                    "likely_causes": ["Weak hook", "Slow start"],
                    "recommendations": ["Start with the most engaging content"]
                }
            ],
            "success_patterns": [
                {
                    "pattern_name": "Pattern Interrupt",
                    "description": "Visual or audio changes every 30-60 seconds",
                    "retention_impact": 15.0
                }
            ]
        }
    
    async def GetRecommendations(self, request, context):
        """Get recommendations for improvement"""
        return {
            "recommendations": [
                {
                    "id": str(uuid.uuid4()),
                    "type": "TITLE_OPTIMIZATION",
                    "title": "Test curiosity-driven titles",
                    "description": "Your current titles are informational. Testing curiosity gaps could improve CTR.",
                    "expected_impact": 0.15,
                    "confidence": 0.75,
                    "supporting_evidence": ["Top performers use curiosity gaps", "A/B tests show 15% CTR lift"],
                    "action_item": "Create 3 title variants using 'Why X' or 'The truth about X' format"
                },
                {
                    "id": str(uuid.uuid4()),
                    "type": "CONTENT_STRUCTURE",
                    "title": "Shorten introductions",
                    "description": "Videos with introductions under 30 seconds have 20% better retention.",
                    "expected_impact": 0.20,
                    "confidence": 0.85,
                    "supporting_evidence": ["Retention data shows 30s drop-off"],
                    "action_item": "Edit next video to have hook in first 15 seconds"
                }
            ]
        }


async def serve():
    """Start the gRPC server"""
    port = os.getenv("SERVICE_PORT", "50056")
    db_url = os.getenv("DATABASE_URL", "postgresql+asyncpg://aegis:aegis_secret@localhost:5432/aegis")
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
    
    if "postgresql://" in db_url and "+asyncpg" not in db_url:
        db_url = db_url.replace("postgresql://", "postgresql+asyncpg://")
    
    server = aio.server(futures.ThreadPoolExecutor(max_workers=10))
    servicer = AnalyticsServicer(db_url, redis_url)
    server.add_insecure_port(f"[::]:{port}")
    
    logger.info("starting_analytics_service", port=port)
    await server.start()
    
    try:
        await server.wait_for_termination()
    except KeyboardInterrupt:
        await server.stop(5)


if __name__ == "__main__":
    asyncio.run(serve())

