-- ============================================================================
-- DATA VALIDATION & PROFILING LIBRARY (ANSI / Postgres / T-SQL Compatible)
-- Purpose: Pre-modeling profiling, entity deduplication, and anomaly checks
-- ============================================================================

-- 1. TABLE COMPLETENESS & NULL AUDIT
-- Checks row counts, null rates, and cardinality for key entity fields
SELECT 
    COUNT(*) AS total_rows,
    COUNT(DISTINCT entity_id) AS distinct_entities,
    SUM(CASE WHEN entity_id IS NULL THEN 1 ELSE 0 END) AS null_entity_ids,
    ROUND(100.0 * SUM(CASE WHEN phone_number IS NULL THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS pct_null_phone,
    ROUND(100.0 * SUM(CASE WHEN domain_name IS NULL THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS pct_null_domain
FROM partner_profiles;

-- 2. DUPLICATE & ENTITY COLLISION DETECTION
-- Identifies multiple accounts sharing the same phone, domain, or tax ID (common in partner fraud)
WITH entity_clusters AS (
    SELECT 
        phone_number,
        COUNT(DISTINCT entity_id) AS linked_account_count,
        STRING_AGG(CAST(entity_id AS VARCHAR), ', ') AS account_ids,
        MIN(created_at) AS first_seen,
        MAX(created_at) AS last_seen
    FROM partner_profiles
    WHERE phone_number IS NOT NULL
    GROUP BY phone_number
)
SELECT *
FROM entity_clusters
WHERE linked_account_count > 1
ORDER BY linked_account_count DESC;

-- 3. REFERENTIAL INTEGRITY & ORPHAN RECORD CHECK
-- Finds transaction/call events tied to unregistered or missing partner IDs
SELECT 
    e.partner_id,
    COUNT(*) AS orphan_event_count,
    MIN(e.event_timestamp) AS earliest_event,
    MAX(e.event_timestamp) AS latest_event
FROM telecom_events e
LEFT JOIN partner_profiles p 
    ON e.partner_id = p.entity_id
WHERE p.entity_id IS NULL
GROUP BY e.partner_id;

-- 4. TEMPORAL ANOMALY & VELOCITY SPIKE CHECK (WINDOW FUNCTIONS)
-- Flags partners whose daily traffic spikes > 3 standard deviations above their 14-day rolling baseline
WITH daily_counts AS (
    SELECT 
        partner_id,
        CAST(event_timestamp AS DATE) AS event_date,
        COUNT(*) AS daily_volume
    FROM telecom_events
    GROUP BY partner_id, CAST(event_timestamp AS DATE)
),
rolling_stats AS (
    SELECT 
        partner_id,
        event_date,
        daily_volume,
        AVG(daily_volume * 1.0) OVER (
            PARTITION BY partner_id 
            ORDER BY event_date 
            ROWS BETWEEN 14 PRECEDING AND 1 PRECEDING
        ) AS rolling_14d_avg,
        STDEV(daily_volume * 1.0) OVER (
            PARTITION BY partner_id 
            ORDER BY event_date 
            ROWS BETWEEN 14 PRECEDING AND 1 PRECEDING
        ) AS rolling_14d_std
    FROM daily_counts
)
SELECT 
    partner_id,
    event_date,
    daily_volume,
    ROUND(rolling_14d_avg, 2) AS baseline_avg,
    ROUND((daily_volume - rolling_14d_avg) / NULLIF(rolling_14d_std, 0), 2) AS z_score
FROM rolling_stats
WHERE rolling_14d_std > 0 
  AND (daily_volume - rolling_14d_avg) / rolling_14d_std > 3.0
ORDER BY z_score DESC;
