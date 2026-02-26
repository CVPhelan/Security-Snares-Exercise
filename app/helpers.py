from fastapi import Depends, APIRouter, HTTPException
from models import Batch, Event
from typing import List
from pydantic import ValidationError
from clickhouse_driver import Client 

client = Client(
    host="clickhouse",
    user="default",
    password="mypassword"
)

#hardcode auth tokens
#use a dict so you can easily associate and validate org IDs to tokens
VALID_TOKEN_MAP = {
    "3waI6imDPcmHUfvlSPTeEUcA": "Bob's Burgers",
    "bKWe9vLGKQkoXpk0gODutwUu": "Allison Transmission",
    "c6ExkKF9laEaXrpUawF7bQrC": "GameStop",
}

# validate batch contains 1 - 500 events 
# authenticate token 
def verify_batch(batch: Batch):
    if batch.token not in VALID_TOKEN_MAP:
        raise HTTPException(status_code=401, detail="Invalid token")
    if len(batch.events) > 500:
        raise HTTPException(status_code=413, detail="Max batch size is 500 events")
    token_org = VALID_TOKEN_MAP[batch.token]
    return batch, token_org


def dedup_events(validated_events: list):
    
    unique_events = []

    keys_to_check = [(event.org_id, event.event_id) for event in validated_events]

    query = """
        SELECT org_id, event_id
        FROM existing_IDs
        WHERE (org_id, event_id) IN %(keys)s
    """

    existing_rows = set(client.execute(query, {"keys": keys_to_check}))

    for event in validated_events:
        key = (event.org_id, event.event_id)
        if key not in existing_rows:
            unique_events.append(event)

    return unique_events
