"""
Intelligence Service gRPC Server
LLM-driven content analysis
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

# Configure logging
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ]
)
logger = structlog.get_logger()


class LLMClient:
    """OpenAI LLM Client for content analysis"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = os.getenv("OPENAI_MODEL", "gpt-4o")
        self._client = None
    
    @property
    def client(self):
        if self._client is None and self.api_key:
            from openai import AsyncOpenAI
            self._client = AsyncOpenAI(api_key=self.api_key)
        return self._client
    
    async def analyze_narrative(self, transcript: str, title: str) -> Dict[str, Any]:
        """Analyze narrative structure using LLM"""
        if not self.client:
            logger.warning("openai_not_configured")
            return self._mock_narrative_analysis()
        
        prompt = f"""Analyze the following video transcript and identify the narrative structure.

Title: {title}

Transcript:
{transcript[:10000]}  # Limit to avoid token limits

Please identify:
1. Main narrative arcs (setup → tension → insight → payoff)
2. Key segments (explanation, opinion, conflict, evidence, conclusion)
3. Important claims and their certainty level
4. Audience intent (beginner/general/advanced, entertainment/educational)

Return as JSON with structure:
{{
    "arcs": [
        {{
            "title": "arc title",
            "setup": {{"summary": "...", "time_hint": "early"}},
            "tension": {{"summary": "...", "time_hint": "middle"}},
            "insight": {{"summary": "...", "time_hint": "middle-late"}},
            "payoff": {{"summary": "...", "time_hint": "late"}},
            "completeness_score": 0.8,
            "engagement_potential": 0.7
        }}
    ],
    "segments": [
        {{"type": "explanation|opinion|conflict|evidence|conclusion", "summary": "...", "importance": 0.8}}
    ],
    "claims": [
        {{"text": "...", "certainty": 0.9}}
    ],
    "audience_intent": {{
        "primary": "general",
        "scores": {{"beginner": 0.2, "general": 0.6, "advanced": 0.2}},
        "type": "educational"
    }}
}}
"""
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=0.3,
            )
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            logger.error("llm_analysis_error", error=str(e))
            return self._mock_narrative_analysis()
    
    def _mock_narrative_analysis(self) -> Dict[str, Any]:
        """Return mock analysis when LLM is unavailable"""
        return {
            "arcs": [
                {
                    "title": "Main Story Arc",
                    "setup": {"summary": "Introduction and context setting", "time_hint": "early"},
                    "tension": {"summary": "Main conflict or question raised", "time_hint": "middle"},
                    "insight": {"summary": "Key revelation or turning point", "time_hint": "middle-late"},
                    "payoff": {"summary": "Resolution and takeaways", "time_hint": "late"},
                    "completeness_score": 0.75,
                    "engagement_potential": 0.7
                }
            ],
            "segments": [
                {"type": "explanation", "summary": "Background context", "importance": 0.6},
                {"type": "evidence", "summary": "Supporting data", "importance": 0.8},
                {"type": "conclusion", "summary": "Final thoughts", "importance": 0.7}
            ],
            "claims": [
                {"text": "Primary assertion from content", "certainty": 0.7}
            ],
            "audience_intent": {
                "primary": "general",
                "scores": {"beginner": 0.3, "general": 0.5, "advanced": 0.2},
                "type": "educational"
            }
        }


class IntelligenceServicer:
    """gRPC Intelligence Service Implementation"""
    
    def __init__(self, db_url: str, redis_url: str):
        self.db_url = db_url
        self.redis_url = redis_url
        self.engine = create_async_engine(db_url, echo=False)
        self.session_factory = async_sessionmaker(self.engine, class_=AsyncSession, expire_on_commit=False)
        self.llm = LLMClient()
    
    async def AnalyzeEpisode(self, request, context):
        """Analyze episode content using LLM"""
        episode_id = request.episode_id if hasattr(request, 'episode_id') else None
        
        if not episode_id:
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("episode_id is required")
            return
        
        logger.info("analyze_episode_request", episode_id=episode_id)
        
        async with self.session_factory() as session:
            # Get episode and transcript
            episode_result = await session.execute(
                "SELECT * FROM episodes WHERE id = :id",
                {"id": episode_id}
            )
            episode = episode_result.fetchone()
            
            if not episode:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                context.set_details(f"Episode {episode_id} not found")
                return
            
            # Get transcript text
            transcript_result = await session.execute(
                "SELECT text FROM transcripts WHERE episode_id = :id ORDER BY start_time",
                {"id": episode_id}
            )
            transcripts = transcript_result.fetchall()
            full_transcript = " ".join([t.text for t in transcripts])
            
            # Analyze with LLM
            analysis = await self.llm.analyze_narrative(full_transcript, episode.title)
            
            # Create/update narrative graph
            graph_id = str(uuid.uuid4())
            
            # Convert analysis to graph format
            nodes = []
            edges = []
            arcs = []
            
            for i, arc in enumerate(analysis.get("arcs", [])):
                arc_id = f"arc_{i}"
                arcs.append({
                    "id": arc_id,
                    "title": arc.get("title", f"Arc {i+1}"),
                    "setup": {"content_summary": arc.get("setup", {}).get("summary", "")},
                    "tension": {"content_summary": arc.get("tension", {}).get("summary", "")},
                    "insight": {"content_summary": arc.get("insight", {}).get("summary", "")},
                    "payoff": {"content_summary": arc.get("payoff", {}).get("summary", "")},
                    "completeness_score": arc.get("completeness_score", 0.5),
                    "engagement_potential": arc.get("engagement_potential", 0.5)
                })
            
            for i, segment in enumerate(analysis.get("segments", [])):
                nodes.append({
                    "id": f"node_{i}",
                    "segment_type": segment.get("type", "explanation").upper(),
                    "content_summary": segment.get("summary", ""),
                    "importance_score": segment.get("importance", 0.5)
                })
            
            # Store narrative graph
            await session.execute(
                """
                INSERT INTO narrative_graphs (id, episode_id, nodes, edges, arcs)
                VALUES (:id, :episode_id, :nodes, :edges, :arcs)
                ON CONFLICT (episode_id) DO UPDATE SET
                    nodes = :nodes,
                    edges = :edges,
                    arcs = :arcs,
                    analyzed_at = NOW()
                """,
                {
                    "id": graph_id,
                    "episode_id": episode_id,
                    "nodes": json.dumps(nodes),
                    "edges": json.dumps(edges),
                    "arcs": json.dumps(arcs)
                }
            )
            
            # Store claims
            for claim in analysis.get("claims", []):
                await session.execute(
                    """
                    INSERT INTO claims (episode_id, text, certainty_score)
                    VALUES (:episode_id, :text, :certainty)
                    """,
                    {
                        "episode_id": episode_id,
                        "text": claim.get("text", ""),
                        "certainty": claim.get("certainty", 0.5)
                    }
                )
            
            await session.commit()
            
            logger.info("analyze_episode_complete", episode_id=episode_id)
            
            return {
                "episode_id": episode_id,
                "job_id": graph_id,
                "status": "SUCCESS",
                "narrative_graph": {
                    "episode_id": episode_id,
                    "nodes": nodes,
                    "edges": edges,
                    "arcs": arcs
                }
            }
    
    async def GetNarrativeGraph(self, request, context):
        """Get narrative graph for episode"""
        episode_id = request.episode_id if hasattr(request, 'episode_id') else None
        
        if not episode_id:
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("episode_id is required")
            return
        
        async with self.session_factory() as session:
            result = await session.execute(
                "SELECT * FROM narrative_graphs WHERE episode_id = :id",
                {"id": episode_id}
            )
            graph = result.fetchone()
            
            if not graph:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                context.set_details(f"Narrative graph for episode {episode_id} not found")
                return
            
            return {
                "episode_id": str(graph.episode_id),
                "nodes": graph.nodes or [],
                "edges": graph.edges or [],
                "arcs": graph.arcs or []
            }
    
    async def ClassifySegments(self, request, context):
        """Classify segments in episode"""
        episode_id = request.episode_id if hasattr(request, 'episode_id') else None
        
        async with self.session_factory() as session:
            # Get existing analysis
            result = await session.execute(
                "SELECT nodes FROM narrative_graphs WHERE episode_id = :id",
                {"id": episode_id}
            )
            graph = result.fetchone()
            
            if graph and graph.nodes:
                segments = [
                    {
                        "primary_type": node.get("segment_type", "EXPLANATION"),
                        "summary": node.get("content_summary", ""),
                        "type_scores": [
                            {"segment_type": node.get("segment_type", "EXPLANATION"), "score": node.get("importance_score", 0.5)}
                        ]
                    }
                    for node in graph.nodes
                ]
                return {"segments": segments}
            
            return {"segments": []}
    
    async def DetectNarrativeArcs(self, request, context):
        """Detect narrative arcs in episode"""
        episode_id = request.episode_id if hasattr(request, 'episode_id') else None
        
        async with self.session_factory() as session:
            result = await session.execute(
                "SELECT arcs FROM narrative_graphs WHERE episode_id = :id",
                {"id": episode_id}
            )
            graph = result.fetchone()
            
            if graph and graph.arcs:
                return {
                    "arcs": graph.arcs,
                    "total_arcs_found": len(graph.arcs)
                }
            
            return {"arcs": [], "total_arcs_found": 0}
    
    async def ExtractClaims(self, request, context):
        """Extract claims from episode"""
        episode_id = request.episode_id if hasattr(request, 'episode_id') else None
        
        async with self.session_factory() as session:
            result = await session.execute(
                "SELECT * FROM claims WHERE episode_id = :id",
                {"id": episode_id}
            )
            claims = result.fetchall()
            
            claims_list = [
                {
                    "text": c.text,
                    "certainty_score": c.certainty_score or 0.5
                }
                for c in claims
            ]
            
            avg_certainty = sum(c.get("certainty_score", 0.5) for c in claims_list) / len(claims_list) if claims_list else 0
            
            return {
                "claims": claims_list,
                "total_claims": len(claims_list),
                "average_certainty": avg_certainty
            }
    
    async def IdentifyAudienceIntent(self, request, context):
        """Identify audience intent for episode"""
        # This would use LLM analysis - return mock for now
        return {
            "intents": [
                {"intent": "GENERAL", "score": 0.6},
                {"intent": "EDUCATIONAL", "score": 0.7},
                {"intent": "BEGINNER", "score": 0.3}
            ],
            "primary_intent": "EDUCATIONAL",
            "reasoning": "Content focuses on explanations and learning outcomes"
        }


async def serve():
    """Start the gRPC server"""
    port = os.getenv("SERVICE_PORT", "50052")
    db_url = os.getenv("DATABASE_URL", "postgresql+asyncpg://aegis:aegis_secret@localhost:5432/aegis")
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
    
    if "postgresql://" in db_url and "+asyncpg" not in db_url:
        db_url = db_url.replace("postgresql://", "postgresql+asyncpg://")
    
    server = aio.server(futures.ThreadPoolExecutor(max_workers=10))
    
    servicer = IntelligenceServicer(db_url, redis_url)
    
    server.add_insecure_port(f"[::]:{port}")
    
    logger.info("starting_intelligence_service", port=port)
    await server.start()
    
    try:
        await server.wait_for_termination()
    except KeyboardInterrupt:
        logger.info("shutting_down_intelligence_service")
        await server.stop(5)


if __name__ == "__main__":
    asyncio.run(serve())

