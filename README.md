# Spotify Listening Analytics Pipeline

An incremental ETL pipeline that extracts personal Spotify listening history,
processes it through a cloud data lake, and loads it into a warehouse for analysis.

**Status:** 🚧 In progress — extraction layer complete

## Architecture

Spotify Web API → AWS Lambda → S3 (raw JSON) → AWS Glue (Spark)
→ S3 (curated Parquet) → Snowflake → BI dashboard
Orchestrated with Apache Airflow on Docker.

## Why this isn't the standard version

Spotify deprecated `/audio-features`, `/recommendations`, and access to
Spotify-owned playlists in November 2024, then removed batch endpoints and the
`popularity` field in February 2026. The commonly-referenced version of this
project cannot run against the current API.

This implementation uses `/me/player/recently-played`, which requires the
Authorization Code OAuth flow and cursor-based incremental extraction — and is
a better fit, since the data is genuinely incremental rather than a static dump.

## Engineering decisions

- **At-least-once delivery** — the extraction watermark advances only after a
  durable write, so failures cause re-fetch rather than silent data loss
- **Idempotent loads** — `MERGE` on `(played_at, track_id)` absorbs the
  duplicates that at-least-once guarantees; replays and backfills are safe
- **Medallion layering** — immutable raw → curated Parquet → warehouse staging → marts
- **Star schema** — narrow fact table with conformed dimensions

## Progress

- [x] Spotify OAuth + local extraction
- [ ] Lambda extractor + EventBridge schedule
- [ ] Glue transformation to Parquet
- [ ] Snowflake ingestion via Snowpipe
- [ ] Airflow orchestration + data quality gate
- [ ] Dashboard

## Setup

Copy `.env.example` to `.env` and fill in your Spotify credentials.
Secrets are never committed.