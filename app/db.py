from clickhouse_driver import Client

client = Client(host="clickhouse")

def create_events_table():
    client.execute("""
    CREATE TABLE IF NOT EXISTS events
    (
        org_id String,
        event_id String,
        agent_id String,
        time_created DateTime64(3),
        computer String,
        process_name String,
        image String,
        command_line String,
        subject_user_name Nullable(String),
        parent_process_name Nullable(String),
        parent_image Nullable(String),
        process_id Nullable(UInt32),
        parent_process_id Nullable(UInt32),
        hashes Nullable(Array(String))
    )
    ENGINE = MergeTree()
    ORDER BY (org_id, time_created, event_id)
    PARTITION BY org_id;
    """)

def create_dedup_table():
    client.execute("""
    CREATE TABLE IF NOT EXISTS existing_IDs
    (
        org_id String,
        event_id String
    )
    ENGINE = MergeTree()
    ORDER BY (org_id, event_id);
    """)

create_events_table()
create_dedup_table()
print("Tables created (or already existed)")