from fastapi import Depends, APIRouter, HTTPException
from models import Batch, Event
from typing import List
from pydantic import ValidationError
from clickhouse_driver import Client 
from helpers import verify_batch, dedup_events

router = APIRouter()
client = Client(host="clickhouse")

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
                e.org_id, e.event_id, e.agent_id, e.time_created,
                e.computer, e.process_name, e.image, e.command_line,
                e.subject_user_name, e.parent_process_name, e.parent_image,
                e.process_id, e.parent_process_id, e.hashes
            )
            for e in unique_events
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
            "INSERT INTO dedup_table (org_id, event_id) VALUES",
            dedup_data
        )

    # response (accepted, rejected, errors)
    return {
        "accepted": accepted,
        "rejected": rejected,
        "errors": errors
    }
    





