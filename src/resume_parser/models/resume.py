from pydantic import BaseModel, Field


class PersonalInformation(BaseModel):
    name: str | None = None
    email: str | None = None
    address: str | None = None
    phone: list[str] = Field(default_factory=list)


class ProfessionalLinks(BaseModel):
    github: list[str] = Field(default_factory=list)
    linkedin: list[str] = Field(default_factory=list)


class ExperienceEntry(BaseModel):
    company_name: str | None = None
    job_title: str | None = None
    employment_dates: str | None = None
    description: str | None = None
    additional_details: str | None = None


class ResumeResult(BaseModel):
    source_file: str
    personal_information: PersonalInformation
    professional_links: ProfessionalLinks
    education: list[str] = Field(default_factory=list)
    skills: str = ""
    experience: list[ExperienceEntry] = Field(default_factory=list)
    sections: dict[str, str] = Field(default_factory=dict)
