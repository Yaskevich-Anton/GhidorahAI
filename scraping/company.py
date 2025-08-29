from datetime import datetime
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel

class FeedbackStatus(str, Enum):
    pending = "pending"
    received = "received"
    ignored = "ignored"

class Company(BaseModel):
    name: str
    location: Optional[str] = None
    employees: Optional[int] = None
    min_budget: Optional[int] = None
    avg_hourly_rate: Optional[int] = None
    services: Optional[list[str]] = []

    feedback_status: FeedbackStatus = FeedbackStatus.pending
    feedback_message: Optional[str] = None
    form_sent_at: Optional[datetime] = None

class CompanyList(BaseModel):
    companies: list[Company]

    def get_names(self) -> list[str]:
        return [company.name for company in self.companies]
    
    def get_locations(self) -> list[str]:
        return [company.location for company in self.companies]
    
    def get_employees(self) -> list[int]:
        return [company.employees for company in self.companies]


    
class CompanyShape(BaseModel):
    name: str
    location: str
    employees: int
    min_budget: int
    avg_hourly_rate: int
    services: list[str]

class CompanyShapeList(BaseModel):
    companies: list[CompanyShape]

    def get_names(self) -> list[str]:
        return [company.name for company in self.companies]
    