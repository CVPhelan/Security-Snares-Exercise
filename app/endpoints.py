from fastapi import Depends, APIRouter, HTTPException
from models import Batch, Event
from typing import List
from pydantic import ValidationError
from clickhouse_driver import Client 
from helpers import verify_batch, dedup_events
from metrics import METRICS

router = APIRouter()
client = Client(
    host="clickhouse",
    user="default",
    password="mypassword"
)

# POST
# ingest json of events batch
@router.post("/v1/events/batch")
def ingest_batch(data: tuple = Depends(verify_batch)):
    batch, token_org = data

    accepted = 0
    rejected = 0
    errors = []
    validated_events = []
   

    # validate and normalize events - handled by pydantic model
    for index, raw_event in enumerate(batch.events):
        try:
            # ** is "dictionary unpacking" to turn keywords into arguments
            # you're creating a new object so you can validate each event inside this loop neatly
            event = Event(**raw_event.dict())

            # reject events with org_IDs that don't match auth token
            if event.org_id != token_org:
                raise ValueError(
                    "event does not belong to org_id that provided batch authorization"
                )
            accepted += 1
            validated_events.append(event)

        # add rejected events to errors list
        except ValidationError as ve:
            rejected += 1
            for err in ve.errors():
                errors.append({
                    "index": index,
                    "event_id": getattr(raw_event, "event_id", None),
                    "error": f"{err['loc'][0]}: {err['msg']}"
                })

        except ValueError as ve:
            rejected += 1
            errors.append({
                "index": index,
                "event_id": getattr(raw_event, "event_id", None),
                "error": str(ve)
            })

    # run validated events against dedup 
    unique_events = dedup_events(validated_events)

    # batch insert validated+deduped events
    if unique_events:
        insert_data = [
            (
                event.org_id, event.event_id, event.agent_id, event.time_created,
                event.computer, event.process_name, event.image, event.command_line,
                event.subject_user_name, event.parent_process_name, event.parent_image,
                event.process_id, event.parent_process_id, event.hashes
            )
            for event in unique_events
        ]

        client.execute(
            """
            INSERT INTO events (
                org_id, event_id, agent_id, time_created,
                computer, process_name, image, command_line,
                subject_user_name, parent_process_name, parent_image,
                process_id, parent_process_id, hashes
            )  VALUES
            """,
            insert_data
        )

        dedup_data = [(event.org_id, event.event_id) for event in unique_events]
        client.execute(
            "INSERT INTO existing_IDs (org_id, event_id) VALUES",
            dedup_data
        )

    tenant_metrics = METRICS.setdefault(token_org, {"events_accepted": 0, "events_rejected": 0, "events_deduplicated": 0})
    tenant_metrics["events_accepted"] += len(unique_events)
    tenant_metrics["events_rejected"] += rejected
    tenant_metrics["events_deduplicated"] += len(validated_events) - len(unique_events)

    # response (accepted, rejected, errors)
    return {
        "accepted": len(unique_events),
        "rejected": rejected,
        "errors": errors
    }

