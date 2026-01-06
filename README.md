# AEGIS

**AI-Enhanced Growth & Intelligence System for Multi-Platform Video Media**

AEGIS is an AI-driven framework that converts long-form video content into a scalable, repeatable, platform-native growth system. It optimizes programming, packaging, retention, analytics, and iteration across platforms.

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        FastAPI Gateway (REST)                        │
│                           Port 8000                                  │
└───────────────────────────────┬─────────────────────────────────────┘
                                │
                                │ gRPC
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      Microservices (gRPC)                            │
├──────────────┬──────────────┬──────────────┬──────────────┬─────────┤
│   Ingest     │ Intelligence │ Programming  │  Packaging   │ Distrib │
│   :50051     │   :50052     │   :50053     │   :50054     │ :50055  │
├──────────────┴──────────────┴──────────────┴──────────────┴─────────┤
│   Analytics  │  Knowledge   │                                        │
│   :50056     │   :50057     │                                        │
└──────────────┴──────────────┴───────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      Infrastructure                                  │
├─────────────────────────────┬───────────────────────────────────────┤
│  PostgreSQL + pgvector      │           Redis                        │
│       :5432                 │           :6379                        │
└─────────────────────────────┴───────────────────────────────────────┘
```

## Services

| Service | Port | Description |
|---------|------|-------------|
| **API Gateway** | 8000 | FastAPI REST API |
| **Ingest Service** | 50051 | Media ingestion and normalization |
| **Intelligence Service** | 50052 | LLM-driven content analysis |
| **Programming Service** | 50053 | Content mapping and planning |
| **Packaging Service** | 50054 | Titles, hooks, thumbnails |
| **Distribution Service** | 50055 | Multi-platform orchestration |
| **Analytics Service** | 50056 | Performance tracking |
| **Knowledge Service** | 50057 | Learning loop and memory |

## Quick Start

### Prerequisites

- Docker & Docker Compose
- (Optional) OpenAI API key for LLM features

### 1. Clone and Setup

```bash
# Clone the repository
cd AEGIS

# Copy environment file
cp .env.example .env

# Edit .env and add your OpenAI API key (optional)
```

### 2. Start Services

```bash
# Build and start all services
docker-compose up -d --build

# Check status
docker-compose ps

# View logs
docker-compose logs -f
```

### 3. Access the API

- **API Documentation**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health

## API Endpoints

### Episodes (Ingest)

```bash
# Ingest new media
POST /api/v1/episodes/ingest
{
  "title": "My Video",
  "url": "https://example.com/video.mp4",
  "transcribe": true
}

# Get episode
GET /api/v1/episodes/{episode_id}

# Get full Episode Intelligence Object
GET /api/v1/episodes/{episode_id}/full

# Trigger analysis
POST /api/v1/episodes/{episode_id}/analyze
```

### Content (Programming)

```bash
# Generate content map
POST /api/v1/content/maps/generate
{
  "episode_id": "...",
  "config": {
    "max_mini_episodes": 3,
    "max_short_clips": 5
  }
}

# Generate programming plan
POST /api/v1/content/programming/generate
{
  "episode_ids": ["..."],
  "max_posts_per_day": 3
}

# Extract clip candidates
POST /api/v1/content/clips/extract?episode_id=...
```

### Packaging

```bash
# Generate packaging spec
POST /api/v1/packaging/generate
{
  "episode_id": "...",
  "target_platform": "YOUTUBE"
}

# Generate titles only
POST /api/v1/packaging/titles/generate?episode_id=...

# Generate hooks only
POST /api/v1/packaging/hooks/generate?episode_id=...
```

### Distribution

```bash
# Create distribution plan
POST /api/v1/distribution/plans/create
{
  "asset_id": "...",
  "target_platforms": ["YOUTUBE", "TIKTOK"]
}

# Check asset readiness
GET /api/v1/distribution/readiness/{asset_id}
```

### Analytics

```bash
# Import performance data
POST /api/v1/analytics/performance/import
{
  "asset_id": "...",
  "platform": "YOUTUBE",
  "long_form_metrics": {...}
}

# Generate weekly digest
POST /api/v1/analytics/digest/generate

# Create experiment
POST /api/v1/analytics/experiments/create
{
  "name": "Title Test",
  "hypothesis": "Curiosity gaps increase CTR",
  "experiment_type": "TITLE_TEST"
}

# Get recommendations
GET /api/v1/analytics/recommendations
```

### Knowledge Base

```bash
# Store learning
POST /api/v1/knowledge/learnings
{
  "title": "Curiosity gaps increase CTR",
  "description": "Titles with curiosity gaps see 15-25% higher CTR",
  "category": "TITLE_FORMULA",
  "impact_score": 0.85
}

# Search knowledge base
GET /api/v1/knowledge/search?query=increase+ctr

# Store template
POST /api/v1/knowledge/templates
{
  "name": "Curiosity Title",
  "template_type": "TITLE_TEMPLATE",
  "template_text": "Why {topic} changes everything",
  "variables": ["topic"]
}

# Get playbooks
GET /api/v1/knowledge/playbooks
```

## Core Data Objects

### Episode Intelligence Object (EIO)

The canonical representation of content:

```json
{
  "id": "...",
  "title": "Episode Title",
  "transcript": [...],
  "topics": [...],
  "entities": [...],
  "claims": [...],
  "narrative_graph": {...}
}
```

### Content Map

Asset hierarchy for derived content:

```json
{
  "tentpole": {...},
  "mini_episodes": [...],
  "short_clips": [...],
  "reactive_content": [...]
}
```

### Packaging Spec

All packaging elements:

```json
{
  "titles": [...],
  "hooks": [...],
  "thumbnails": [...],
  "validation": {...}
}
```

## Development

### Project Structure

```
AEGIS/
├── docker-compose.yml
├── protos/                 # gRPC protocol definitions
│   ├── common.proto
│   ├── ingest.proto
│   ├── intelligence.proto
│   ├── programming.proto
│   ├── packaging.proto
│   ├── distribution.proto
│   ├── analytics.proto
│   └── knowledge.proto
├── services/               # gRPC microservices
│   ├── ingest/
│   ├── intelligence/
│   ├── programming/
│   ├── packaging/
│   ├── distribution/
│   ├── analytics/
│   └── knowledge/
├── gateway/                # FastAPI REST gateway
│   ├── main.py
│   ├── routers/
│   └── services.py
├── shared/                 # Shared utilities
│   ├── config.py
│   ├── database.py
│   └── logging_config.py
└── init-scripts/           # Database initialization
    └── 01-init.sql
```

### Running Individual Services

```bash
# Start only infrastructure
docker-compose up -d postgres redis

# Run a service locally
cd services/ingest
pip install -r requirements.txt
python -m service
```

### Generating gRPC Code

```bash
python -m grpc_tools.protoc \
  -I./protos \
  --python_out=./generated \
  --grpc_python_out=./generated \
  ./protos/*.proto
```

## Configuration

Environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://aegis:aegis_secret@postgres:5432/aegis` |
| `REDIS_URL` | Redis connection string | `redis://redis:6379` |
| `OPENAI_API_KEY` | OpenAI API key for LLM | - |
| `OPENAI_MODEL` | OpenAI model to use | `gpt-4o` |
| `LOG_LEVEL` | Logging level | `INFO` |

## Roadmap

Based on the MVP roadmap:

- **Phase 1 (MVP)**: Transcript ingestion, content mapping, title/hook generation
- **Phase 2**: Narrative segmentation, retention modeling, editor briefs
- **Phase 3**: Multi-platform adaptation, variant tracking
- **Phase 4**: Analytics automation, experiment tracking
- **Phase 5**: Knowledge graph, cross-channel learning

## License

MIT

