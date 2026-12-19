from pydantic import BaseModel, Field


class CandidateCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    target_role: str = Field(min_length=2, max_length=120)
