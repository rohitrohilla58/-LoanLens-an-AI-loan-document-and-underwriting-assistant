from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field

class ApplicationCreate(BaseModel):
    applicant_name: str = Field(min_length=2, max_length=120)
    declared_monthly_income: float = Field(gt=0)
    loan_amount: float = Field(gt=0)
    property_value: float = Field(gt=0)
    monthly_debts: float = Field(ge=0, default=0)
    monthly_housing_payment: float = Field(gt=0)
    credit_score: int = Field(ge=300, le=850, default=700)
    monthly_reserves: float = Field(ge=0, default=0)

class DecisionCreate(BaseModel):
    decision: Literal["approve", "refer", "decline"]
    reason: str = Field(min_length=8, max_length=1000)
    decided_by: str = Field(min_length=2, max_length=120)
