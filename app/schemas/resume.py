from pydantic import BaseModel, ConfigDict, Field
from typing import Any


class ExperienceItem(BaseModel):
    title: str | None = None
    organisation: str | None = None
    dates: str | None = None
    responsibilities: list[str] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)


class ProjectItem(BaseModel):
    name: str | None = None
    description: str | None = None
    technologies: list[str] = Field(default_factory=list)
    outcomes: list[str] = Field(default_factory=list)


class EducationItem(BaseModel):
    qualification: str | None = None
    institution: str | None = None
    dates: str | None = None


class ResumeProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    summary: str = ""
    skills: list[str] = Field(default_factory=list)
    experience: list[ExperienceItem] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)
    education: list[EducationItem] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    experience_level_estimate: str | None = None
    areas_to_probe: list[str] = Field(default_factory=list)
