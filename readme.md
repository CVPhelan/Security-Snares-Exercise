# Security Snares Exercise

A FastAPI-based API for ingesting and analyzing security event data, backed by ClickHouse for high-performance storage.

---

## Overview

This project simulates security event ingestion with deduplication and analytics. Events are sent to the API in batches, validated, and stored in ClickHouse for fast querying.

---

## Tech Stack

- **Backend:** Python 3.11, FastAPI  
- **Database:** ClickHouse  
- **Reasoning:** I considered both Flask as well as FastAPI. I might normally prefer Flask, it seems easier to read and the minimal framwork allows for more flexibility and control with less "magic" happening behind the scenes. However, FastAPI seemed like the right call due to built in parsing, validation, and normalization fields that would save time writing tedious validation lines. FastAPI seems to scale well for high throughput as well.

---

## Getting Started

### Prerequisites

- Docker & Docker Compose installed  
- Git installed  
- (Optional) Python 3.11+ if running outside Docker

### Installation

```bash
git clone <repo-url>
cd "Security Snares Exercise"

docker compose up --build

API will be available at: http://localhost:8000

ClickHouse can be accessed at: clickhouse://localhost:9000

--- 

### Testing
Run the following command to trigger test_ingestion.py

docker compose exec api python test_ingestion.py


### Deduplication
there were multiple avenues I could have taken for deduplication. One of the primary challenges is that clickhouse does not enforce unique/primary keys on insert.

Method 1: ReplacingMergeTree
You can define a primary key and/or unique constraint and simply dely on the DB itself to reject duplicates using ReplacingMergeTree(event_)id to keep the latest row for a given event_id. 
Pros: Automatic dupe handling, scales extremely well with high throughput. 
Cons: deduplicaiton happens AFTER insert during background merges. Duplicates exist temporarily, and could exist for several minutes depending on throughput which could lead to issues. 

Method 2: Deduplication in ingestion (API)
Keep a record of Event_IDs and org_IDs in memory or in a db and cross reference with incoming events to reject duplicates BEFORE insert.  
Pros: Prevents duplicates BEFORE writing to table, immediate feedback/visibility
Cons: potentially memory intensive and/or may slow throughput due to an additional query

Method 3: Batch pre-processing
Within an individual batch of events remove duplicates before writing to DB.
Pros: No extra DB or cache load
Cons: only deduplicates within one batch, not across batches, and clients are likely to re-submit batches.

I chose deduplication during ingestion to ensure deduplication across different batches as well as to eliminate duplicates from ever being written to the table in the first place. Un-known duplicates existing in the table for an un-known amount of time is not something I was comfortable with. I chose correcness over throughput. 

### DB Schema
I chose to create two tables, one with all the event criteria partitioned by org_ID. If we had hundreds of tenants then this could lead to performance issues, but given the low tenants and throughput in this instance partitioning by org_ID seemed the most expedient way to ensure tenant isolation. 

The second table exists as a cache for event_id ordered by org_id so we can compare incoming events against existing events before they are written and without the performance cost of having to query every single column in the main db.

### TODO
If I had another day I would:
1. ensure deduplication within individual batches
2. add additional tests to expose /health and /metrics
3. debug test_ingestion so all 5 tests showed the proper HTTP code
4. provide a way to submit your own batches and validate

But given my awareness of business' time constraints and the following instruction "We'd rather see a well-reasoned partial solution than a rushed complete one" I thought it better to show you what I was able to accomplish in the few hours I have worked on this so far. 