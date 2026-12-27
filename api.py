"""RenoSense JSON API for comparing itemized Vietnamese renovation costs."""

from typing import Literal, Annotated
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictFloat, field_validator
from catalog import MARKETS, LABELS
from pricing import estimate, unit_prices, SOURCES, DESIGN, RATES

app = FastAPI(title="RenoSense", version="1.0", docs_url=None, redoc_url=None)
Area = Annotated[StrictInt | StrictFloat, Field(gt=0, le=10000, allow_inf_nan=False)]
Market = Literal["HN", "HCM"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Fee(Input):
    source_id: str = Field(pattern=r"^VN[0-9]{2}$")
    service: Literal["architecture", "interior"]
    variant: str = Field(min_length=1, max_length=90)
    area_m2: Area


class Work(Input):
    item: str = Field(min_length=1, max_length=40)
    area_m2: Area

    @field_validator("item")
    @classmethod
    def validate_item(cls, v):
        if v not in LABELS:
            raise ValueError("Unsupported item. See GET /catalog")
        return v


class Request(Input):
    market: Market
    method: Literal["local_median", "ridge"] = "local_median"
    work: list[Work] = Field(min_length=1, max_length=len(LABELS))
    design: Fee | None = None

    @field_validator("work")
    @classmethod
    def unique_items(cls, items):
        if len({x.item for x in items}) != len(items):
            raise ValueError("Combine areas for each work item")
        return items


@app.get("/health")
def health():
    return {"status": "ok", "markets": MARKETS, "rates": len(RATES), "design_fees": len(DESIGN)}


@app.get("/catalog")
def catalog(market: Market):
    return {
        item: dict(en=label[0], vi=label[1], unit_vnd_m2=unit_prices(market, item))
        for item, label in LABELS.items()
    }


@app.get("/sources")
def sources():
    return SOURCES


@app.get("/design")
def fees():
    return DESIGN


@app.post("/estimate")
def quote(request: Request):
    try:
        return estimate(
            request.market,
            {w.item: w.area_m2 for w in request.work},
            request.method,
            request.design.model_dump() if request.design else None,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
