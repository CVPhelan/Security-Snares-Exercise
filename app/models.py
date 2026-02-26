from pydantic import BaseModel, field_validator, Field
from typing import Optional, List
from datetime import datetime, timezone

#this class will automatically throw errors for any missing required fields or type mismatches
class Event(BaseModel):
    org_id: str
    event_id: str
    agent_id: str
    time_created: datetime
    computer: str
    process_name: str
    image: str
    command_line: str
    subject_user_name: Optional[str] = None
    parent_process_name: Optional[str] = None
    parent_image: Optional[str] = None
    process_id: Optional[int] = None
    parent_process_id: Optional[int] = None
    hashes: Optional[List[str]] = None

    #converts date to UTC
    @field_validator("time_created")
    @classmethod
    def normalize_time(cls, value: datetime):
        return value.astimezone(timezone.utc)
    
    #normalize computer to lowercase
    @field_validator("computer")
    @classmethod
    def lower_computer(cls, value = str):
        return value.lower()
    
    #normalize subject user name to lowercase
    @field_validator("subject_user_name")
    @classmethod
    def lower_subject_user(cls, value = str):
        return value.lower()
    
    
#this class helps with json parsing and gives us a batch object
class Batch(BaseModel):
    token: str
    events: List[Event] = Field(min_length=1)