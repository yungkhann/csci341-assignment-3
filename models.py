from datetime import date, time
from typing import Literal, Annotated
from pydantic import BaseModel, ConfigDict, Field, StrictInt, AwareDatetime, field_validator

PositiveInt = Annotated[StrictInt, Field(gt=0)]
Label = Annotated[str, Field(min_length=1)]

class InputModel(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)

class AuthorProfile(InputModel):
    orcid: str | None = None
    research_areas: list[Label] = Field(min_length=1)

class ReviewerProfile(InputModel):
    years_experience: Annotated[StrictInt, Field(ge=0)]
    expertise: list[Label] = Field(min_length=1)

class UserInput(InputModel):
    given_name: Label
    surname: Label
    email: str = Field(pattern=r'^[^\s@]+@[^\s@]+\.[^\s@]+$')
    affiliation: Label
    country: Label
    phone_number: Label
    author: AuthorProfile | None = None
    reviewer: ReviewerProfile | None = None

    @field_validator('email')
    @classmethod
    def normalize_email(cls, value):
        return value.lower()

class Authorship(InputModel):
    author_id: PositiveInt
    author_position: PositiveInt
    is_corresponding: bool

class Version(InputModel):
    version_no: PositiveInt
    file_location: Label
    uploaded_at: AwareDatetime
    change_note: str | None = None

class PaperInput(InputModel):
    track_id: PositiveInt
    title: Label
    abstract: Label
    submission_date: date
    status: Literal['submitted','under review','accepted','rejected','withdrawn']
    session_id: PositiveInt | None = None
    authors: list[Authorship] = Field(min_length=1)
    keywords: list[Label] = Field(min_length=1)
    versions: list[Version] = Field(min_length=1)

class ReviewInput(InputModel):
    paper_id: PositiveInt
    reviewer_id: PositiveInt
    overall_score: Annotated[StrictInt, Field(ge=1, le=5)]
    recommendation: Literal['accept','reject']
    comments_for_authors: Label
    confidential_comments: str | None = None
    review_submission_date: date

class SessionInput(InputModel):
    conference_id: PositiveInt
    title: Label
    session_date: date
    start_time: time
    end_time: time
    room_label: Label
    chair_id: PositiveInt
