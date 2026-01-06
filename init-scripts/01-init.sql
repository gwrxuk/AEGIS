-- AEGIS Database Initialization
-- Enable required extensions

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";

-- ===========================================
-- Episodes Table (Episode Intelligence Objects)
-- ===========================================
CREATE TABLE episodes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title VARCHAR(500) NOT NULL,
    description TEXT,
    duration_seconds FLOAT,
    file_path VARCHAR(1000),
    creator_notes TEXT,
    guests TEXT[],
    metadata JSONB DEFAULT '{}',
    processing_status VARCHAR(50) DEFAULT 'pending',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_episodes_status ON episodes(processing_status);
CREATE INDEX idx_episodes_created ON episodes(created_at DESC);

-- ===========================================
-- Transcripts Table
-- ===========================================
CREATE TABLE transcripts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    episode_id UUID NOT NULL REFERENCES episodes(id) ON DELETE CASCADE,
    start_time FLOAT NOT NULL,
    end_time FLOAT NOT NULL,
    speaker VARCHAR(200),
    text TEXT NOT NULL,
    confidence FLOAT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_transcripts_episode ON transcripts(episode_id);
CREATE INDEX idx_transcripts_time ON transcripts(episode_id, start_time);

-- ===========================================
-- Topics Table
-- ===========================================
CREATE TABLE topics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    episode_id UUID NOT NULL REFERENCES episodes(id) ON DELETE CASCADE,
    start_time FLOAT NOT NULL,
    end_time FLOAT NOT NULL,
    topic VARCHAR(500) NOT NULL,
    summary TEXT,
    keywords TEXT[],
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_topics_episode ON topics(episode_id);

-- ===========================================
-- Named Entities Table
-- ===========================================
CREATE TABLE named_entities (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    episode_id UUID NOT NULL REFERENCES episodes(id) ON DELETE CASCADE,
    name VARCHAR(500) NOT NULL,
    entity_type VARCHAR(100) NOT NULL,
    mentions JSONB DEFAULT '[]',
    confidence FLOAT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_entities_episode ON named_entities(episode_id);
CREATE INDEX idx_entities_type ON named_entities(entity_type);

-- ===========================================
-- Claims Table
-- ===========================================
CREATE TABLE claims (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    episode_id UUID NOT NULL REFERENCES episodes(id) ON DELETE CASCADE,
    text TEXT NOT NULL,
    start_time FLOAT,
    end_time FLOAT,
    certainty_score FLOAT,
    supporting_entities TEXT[],
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_claims_episode ON claims(episode_id);
CREATE INDEX idx_claims_certainty ON claims(certainty_score);

-- ===========================================
-- Narrative Graphs Table
-- ===========================================
CREATE TABLE narrative_graphs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    episode_id UUID NOT NULL REFERENCES episodes(id) ON DELETE CASCADE,
    nodes JSONB DEFAULT '[]',
    edges JSONB DEFAULT '[]',
    arcs JSONB DEFAULT '[]',
    analyzed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_narrative_episode ON narrative_graphs(episode_id);

-- ===========================================
-- Content Maps Table
-- ===========================================
CREATE TABLE content_maps (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    episode_id UUID NOT NULL REFERENCES episodes(id) ON DELETE CASCADE,
    tentpole JSONB,
    mini_episodes JSONB DEFAULT '[]',
    short_clips JSONB DEFAULT '[]',
    reactive_content JSONB DEFAULT '[]',
    platform_assignments JSONB DEFAULT '[]',
    status VARCHAR(50) DEFAULT 'draft',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_content_maps_episode ON content_maps(episode_id);

-- ===========================================
-- Content Assets Table
-- ===========================================
CREATE TABLE content_assets (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    content_map_id UUID REFERENCES content_maps(id) ON DELETE CASCADE,
    episode_id UUID NOT NULL REFERENCES episodes(id) ON DELETE CASCADE,
    title VARCHAR(500) NOT NULL,
    description TEXT,
    start_time FLOAT,
    end_time FLOAT,
    content_type VARCHAR(50) NOT NULL,
    narrative_summary TEXT,
    key_topics TEXT[],
    engagement_score FLOAT,
    production_status VARCHAR(50) DEFAULT 'identified',
    target_audience VARCHAR(50),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_assets_content_map ON content_assets(content_map_id);
CREATE INDEX idx_assets_episode ON content_assets(episode_id);
CREATE INDEX idx_assets_type ON content_assets(content_type);

-- ===========================================
-- Packaging Specs Table
-- ===========================================
CREATE TABLE packaging_specs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    asset_id UUID REFERENCES content_assets(id) ON DELETE CASCADE,
    episode_id UUID NOT NULL REFERENCES episodes(id) ON DELETE CASCADE,
    platform VARCHAR(50) NOT NULL,
    titles JSONB DEFAULT '[]',
    hooks JSONB DEFAULT '[]',
    thumbnails JSONB DEFAULT '[]',
    description TEXT,
    chapters TEXT[],
    pinned_comment TEXT,
    hashtags TEXT[],
    validation JSONB,
    selected_title_id VARCHAR(100),
    selected_hook_id VARCHAR(100),
    selected_thumbnail_id VARCHAR(100),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_packaging_asset ON packaging_specs(asset_id);
CREATE INDEX idx_packaging_episode ON packaging_specs(episode_id);
CREATE INDEX idx_packaging_platform ON packaging_specs(platform);

-- ===========================================
-- Distribution Plans Table
-- ===========================================
CREATE TABLE distribution_plans (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    asset_id UUID REFERENCES content_assets(id) ON DELETE CASCADE,
    content_map_id UUID REFERENCES content_maps(id) ON DELETE CASCADE,
    variants JSONB DEFAULT '[]',
    release_sequence JSONB,
    readiness JSONB,
    status VARCHAR(50) DEFAULT 'draft',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_distribution_asset ON distribution_plans(asset_id);
CREATE INDEX idx_distribution_content_map ON distribution_plans(content_map_id);

-- ===========================================
-- Performance Data Table
-- ===========================================
CREATE TABLE performance_data (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    asset_id UUID REFERENCES content_assets(id) ON DELETE CASCADE,
    platform VARCHAR(50) NOT NULL,
    long_form_metrics JSONB,
    short_form_metrics JSONB,
    cross_platform_metrics JSONB,
    retention_curve JSONB,
    collected_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_performance_asset ON performance_data(asset_id);
CREATE INDEX idx_performance_platform ON performance_data(platform);
CREATE INDEX idx_performance_collected ON performance_data(collected_at DESC);

-- ===========================================
-- Experiments Table
-- ===========================================
CREATE TABLE experiments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(500) NOT NULL,
    hypothesis TEXT,
    experiment_type VARCHAR(50),
    variants JSONB DEFAULT '[]',
    result JSONB,
    status VARCHAR(50) DEFAULT 'draft',
    conclusion TEXT,
    learnings TEXT[],
    should_replicate BOOLEAN DEFAULT FALSE,
    asset_id UUID REFERENCES content_assets(id) ON DELETE SET NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_experiments_status ON experiments(status);
CREATE INDEX idx_experiments_type ON experiments(experiment_type);

-- ===========================================
-- Learnings Table (Knowledge Base)
-- ===========================================
CREATE TABLE learnings (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title VARCHAR(500) NOT NULL,
    description TEXT,
    category VARCHAR(50),
    tags TEXT[],
    impact_score FLOAT,
    times_validated INTEGER DEFAULT 0,
    supporting_asset_ids UUID[],
    source_experiment_id UUID REFERENCES experiments(id) ON DELETE SET NULL,
    status VARCHAR(50) DEFAULT 'hypothesis',
    metadata JSONB DEFAULT '{}',
    embedding vector(1536),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_validated_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_learnings_category ON learnings(category);
CREATE INDEX idx_learnings_status ON learnings(status);
CREATE INDEX idx_learnings_embedding ON learnings USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- ===========================================
-- Templates Table (Knowledge Base)
-- ===========================================
CREATE TABLE templates (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(500) NOT NULL,
    template_type VARCHAR(50) NOT NULL,
    template_text TEXT NOT NULL,
    variables TEXT[],
    applicable_content_types TEXT[],
    applicable_platforms TEXT[],
    effectiveness_score FLOAT,
    times_used INTEGER DEFAULT 0,
    times_successful INTEGER DEFAULT 0,
    example_uses TEXT[],
    embedding vector(1536),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_templates_type ON templates(template_type);
CREATE INDEX idx_templates_embedding ON templates USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- ===========================================
-- Best Practices Table (Knowledge Base)
-- ===========================================
CREATE TABLE best_practices (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title VARCHAR(500) NOT NULL,
    description TEXT,
    platform VARCHAR(50),
    content_type VARCHAR(50),
    category VARCHAR(50),
    action_items TEXT[],
    avoid_items TEXT[],
    confidence FLOAT,
    times_validated INTEGER DEFAULT 0,
    sources TEXT[],
    embedding vector(1536),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_best_practices_platform ON best_practices(platform);
CREATE INDEX idx_best_practices_category ON best_practices(category);
CREATE INDEX idx_best_practices_embedding ON best_practices USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- ===========================================
-- Playbooks Table (Knowledge Base)
-- ===========================================
CREATE TABLE playbooks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(500) NOT NULL,
    description TEXT,
    applicable_platforms TEXT[],
    applicable_content_types TEXT[],
    steps JSONB DEFAULT '[]',
    learning_ids UUID[],
    template_ids UUID[],
    success_rate FLOAT,
    times_used INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_playbooks_platforms ON playbooks USING GIN(applicable_platforms);

-- ===========================================
-- Ingest Jobs Table
-- ===========================================
CREATE TABLE ingest_jobs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    episode_id UUID REFERENCES episodes(id) ON DELETE CASCADE,
    status VARCHAR(50) DEFAULT 'pending',
    progress FLOAT DEFAULT 0,
    current_step VARCHAR(200),
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_ingest_jobs_status ON ingest_jobs(status);
CREATE INDEX idx_ingest_jobs_episode ON ingest_jobs(episode_id);

-- ===========================================
-- Performance Digests Table
-- ===========================================
CREATE TABLE performance_digests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    week_start TIMESTAMP WITH TIME ZONE NOT NULL,
    week_end TIMESTAMP WITH TIME ZONE NOT NULL,
    summary JSONB,
    top_performers JSONB DEFAULT '[]',
    underperformers JSONB DEFAULT '[]',
    patterns JSONB DEFAULT '[]',
    recommendations TEXT[],
    generated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_digests_week ON performance_digests(week_start DESC);

-- ===========================================
-- Function to update updated_at timestamp
-- ===========================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Apply triggers
CREATE TRIGGER update_episodes_updated_at BEFORE UPDATE ON episodes FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_content_maps_updated_at BEFORE UPDATE ON content_maps FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_content_assets_updated_at BEFORE UPDATE ON content_assets FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_packaging_specs_updated_at BEFORE UPDATE ON packaging_specs FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_distribution_plans_updated_at BEFORE UPDATE ON distribution_plans FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_templates_updated_at BEFORE UPDATE ON templates FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_best_practices_updated_at BEFORE UPDATE ON best_practices FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_playbooks_updated_at BEFORE UPDATE ON playbooks FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_ingest_jobs_updated_at BEFORE UPDATE ON ingest_jobs FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

