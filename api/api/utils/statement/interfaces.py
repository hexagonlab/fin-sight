from abc import ABC, abstractmethod
from typing import Dict, Any
import pandas as pd
from pydantic import BaseModel


class StatementMetaData(BaseModel):
    bank: str
    file_type: str
    filename: str
    start_date: str
    end_date: str
    username: str | None
    pages: int = 0
    account_number: str | None = None


class StatementValidationResponse(BaseModel):
    valid: bool
    message: str
    data: StatementMetaData


class StatementConverter(ABC):
    """Base interface for bank statement converters"""

    @abstractmethod
    def convert(self, file_path: str) -> pd.DataFrame:
        """Convert bank statement to standardized DataFrame"""
        pass


class StatementIdentifier(ABC):
    """Base interface for identifying bank statement types"""

    @abstractmethod
    def identify(self, file_path: str) -> str:
        """Identify bank statement type"""
        pass


class StatementValidator(ABC):
    """Base interface for validating bank statements"""

    @abstractmethod
    def validate(self, file_path: str) -> Dict[str, Any]:
        """Validate bank statement and return metadata"""
        pass
