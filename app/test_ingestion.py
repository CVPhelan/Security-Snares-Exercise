# test_ingestion.py
import random
import string
from datetime import datetime, timezone
import requests

API_URL = "http://localhost:8000/v1/events/batch"

# Hardcoded tokens matching VALID_TOKEN_MAP in your API
TOKENS = {
    "Bob's Burgers": "3waI6imDPcmHUfvlSPTeEUcA",
    "Allison Transmission": "bKWe9vLGKQkoXpk0gODutwUu",
    "GameStop": "c6ExkKF9laEaXrpUawF7bQrC",
}

def random_string(n=8):
    return "".join(random.choices(string.ascii_letters + string.digits, k=n))

def generate_event(org_id):
    """Generate a single random valid event"""
    return {
        "org_id": org_id,
        "event_id": random_string(12),
        "agent_id": random_string(6),
        "time_created": datetime.now(timezone.utc).isoformat(),
        "computer": random_string(6),
        "process_name": "example.exe",
        "image": "/usr/bin/example",
        "command_line": "--test",
        "subject_user_name": random_string(5),
        "parent_process_name": "parent.exe",
        "parent_image": "/usr/bin/parent",
        "process_id": random.randint(1000, 9999),
        "parent_process_id": random.randint(1000, 9999),
        "hashes": [random_string(16)],
    }

def generate_batch(org_name, token, n_events=200, include_invalid=False, include_mismatched=False):
    events = []
    for i in range(n_events):
        event = generate_event(org_name)
        if include_invalid and i % 10 == 0:  # every 10th event is invalid
            event.pop("command_line")  # remove a required field
        if include_mismatched and i % 15 == 0:
            event["org_id"] = "InvalidOrg"  # mismatch token's org
        events.append(event)

    return {
        "token": token,
        "events": events
    }

def post_batch(batch):
    response = requests.post(
        API_URL,
        json=batch,
        headers={"Authorization": f"Bearer {batch['token']}"}
    )
    print(f"Status code: {response.status_code}")
    try:
        print(response.json())
    except Exception:
        print("Response content (not JSON):", response.text)
    return response

if __name__ == "__main__":
    # 1. Happy path
    print("\n--- Happy path ---")
    batch = generate_batch("Bob's Burgers", TOKENS["Bob's Burgers"], n_events=50)
    post_batch(batch)

    # 2. Partial failure
    print("\n--- Partial failure ---")
    batch = generate_batch("Allison Transmission", TOKENS["Allison Transmission"], n_events=50, include_invalid=True)
    post_batch(batch)

    # 3. Auth failure
    print("\n--- Auth failure ---")
    batch = generate_batch("GameStop", "invalid_token", n_events=50)
    post_batch(batch)

    # 4. Tenant mismatch
    print("\n--- Tenant mismatch ---")
    batch = generate_batch("GameStop", TOKENS["GameStop"], n_events=50, include_mismatched=True)
    post_batch(batch)

    # 5. Idempotency: same batch twice
    print("\n--- Idempotency: first submission ---")
    batch = generate_batch("Bob's Burgers", TOKENS["Bob's Burgers"], n_events=20)
    post_batch(batch)

    print("\n--- Idempotency: second submission (should dedupe) ---")
    post_batch(batch)