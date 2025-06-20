from typing import Optional
import enum
import os

from pydantic import BaseModel

# Env vars
BASE_ROUTE = "/BillOCRFeedback/v1"
LOGGING_LEVEL = (
    os.environ.get("LOGGING_LEVEL") if os.environ.get("LOGGING_LEVEL") else "DEBUG"
)
PROJECT_ID = os.environ.get("PROJECT_ID")


class CommodityEnum(str, enum.Enum):
    DUAL = "dual"
    GAS = "gas"
    POWER = "power"


class ExtractedFields(BaseModel):
    # COMMON FIELDS
    name: str
    surname: str
    odonym_meter_address: str
    toponym_meter_address: str
    number_meter_address: str
    cap_meter_address: str
    city_meter_address: str
    province_meter_address: str
    fiscal_code: str
    commodity: CommodityEnum
    start_of_delivery: bool

    # GAS FIELDS
    pdr: Optional[str] = None
    use_type: Optional[str] = None
    gas_total_annual_consumption: Optional[float] = None

    # POWER FIELDS
    pod: Optional[str] = None
    engaged_power: Optional[float] = None
    power_total_annual_consumption: Optional[float] = None
    power_F1_annual_consumption: Optional[float] = None
    power_F2_annual_consumption: Optional[float] = None
    power_F3_annual_consumption: Optional[float] = None


class Bill(BaseModel):
    uuid: str
    extracted_fields: ExtractedFields
