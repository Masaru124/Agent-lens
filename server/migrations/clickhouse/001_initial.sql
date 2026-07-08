-- ClickHouse Initial Schema Migration

CREATE TABLE IF NOT EXISTS traces (
    trace_id          String,
    project_id        String,
    start_time        DateTime64(3),
    end_time          DateTime64(3),
    duration_ms       Float64,
    name              String,
    status            Enum8('OK' = 0, 'ERROR' = 1, 'UNSET' = 2),
    status_message    String,
    user_id           String,
    session_id        String,
    metadata          String,
    tags              Array(String),
    total_tokens      UInt64,
    prompt_tokens     UInt64,
    completion_tokens UInt64,
    total_cost_usd    Float64,
    span_count        UInt32,
    user_feedback_score  Nullable(Int8),
    user_feedback_text   Nullable(String),
    created_at        DateTime64(3) DEFAULT now64(3),
    schema_version    UInt8 DEFAULT 1
)
ENGINE = MergeTree()
PARTITION BY toYYYYMM(start_time)
ORDER BY (project_id, start_time, trace_id)
TTL toDateTime(start_time) + INTERVAL 90 DAY;

CREATE TABLE IF NOT EXISTS spans (
    span_id           String,
    trace_id          String,
    parent_span_id    Nullable(String),
    project_id        String,
    start_time        DateTime64(3),
    end_time          DateTime64(3),
    duration_ms       Float64,
    name              String,
    span_kind         Enum8(
        'AGENT'      = 0,
        'LLM'        = 1,
        'TOOL'       = 2,
        'RETRIEVER'  = 3,
        'CHAIN'      = 4,
        'EMBEDDING'  = 5,
        'RERANK'     = 6,
        'GUARDRAIL'  = 7,
        'CUSTOM'     = 8
    ),
    status            Enum8('OK' = 0, 'ERROR' = 1, 'UNSET' = 2),
    status_message    String,
    model             String,
    provider          String,
    prompt_tokens     UInt64,
    completion_tokens UInt64,
    total_tokens      UInt64,
    cost_usd          Float64,
    temperature       Nullable(Float32),
    input_preview     String,
    output_preview    String,
    input_ref         Nullable(String),
    output_ref        Nullable(String),
    tool_name         Nullable(String),
    tool_args         Nullable(String),
    metadata          String,
    eval_scores       String,
    created_at        DateTime64(3) DEFAULT now64(3),
    schema_version    UInt8 DEFAULT 1
)
ENGINE = MergeTree()
PARTITION BY toYYYYMM(start_time)
ORDER BY (project_id, trace_id, start_time, span_id);

CREATE TABLE IF NOT EXISTS evaluations (
    eval_id           String,
    trace_id          String,
    span_id           Nullable(String),
    project_id        String,
    evaluator_type    Enum8('HUMAN' = 0, 'LLM_JUDGE' = 1, 'CODE' = 2),
    evaluator_name    String,
    score             Float64,
    label             Nullable(String),
    comment           Nullable(String),
    metadata          String,
    created_at        DateTime64(3) DEFAULT now64(3)
)
ENGINE = MergeTree()
ORDER BY (project_id, trace_id, created_at);
