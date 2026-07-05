from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Literal

app = FastAPI()

# ==========================
# DỮ LIỆU MẪU
# ==========================

carriers = [
    {
        "id": 1,
        "code": "GHN",
        "name": "Giao Hang Nhanh",
        "max_weight_capacity": 5000,
        "status": "ACTIVE",
    },
    {
        "id": 2,
        "code": "GHTK",
        "name": "Giao Hang Tiet Kiem",
        "max_weight_capacity": 3000,
        "status": "ACTIVE",
    },
    {
        "id": 3,
        "code": "VTP",
        "name": "Viettel Post",
        "max_weight_capacity": 10000,
        "status": "SUSPENDED",
    },
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING",
    }
]

# DTO


class CarrierCreate(BaseModel):
    code: str
    name: str = Field(min_length=3)
    max_weight_capacity: int = Field(gt=0)
    status: Literal["ACTIVE", "INACTIVE", "SUSPENDED"]


class CarrierUpdate(BaseModel):
    code: str
    name: str = Field(min_length=3)
    max_weight_capacity: int = Field(gt=0)
    status: Literal["ACTIVE", "INACTIVE", "SUSPENDED"]


class ShipmentCreate(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int = Field(gt=0)
    dispatch_date: str
    shift: Literal["MORNING", "AFTERNOON", "NIGHT"]


# HÀM HỖ TRỢ


def get_carrier_by_id(carrier_id):
    for carrier in carriers:
        if carrier["id"] == carrier_id:
            return carrier
    return None


def is_duplicate_code(code, ignore_id=None):
    for carrier in carriers:
        if carrier["code"].lower() == code.lower():
            if ignore_id is None or carrier["id"] != ignore_id:
                return True
    return False


# CRUD CARRIERS


@app.post("/carriers")
def create_carrier(carrier: CarrierCreate):
    if is_duplicate_code(carrier.code):
        raise HTTPException(status_code=400, detail="Carrier code already exists")

    new_carrier = carrier.model_dump()
    new_carrier["id"] = len(carriers) + 1

    carriers.append(new_carrier)

    return new_carrier


@app.get("/carriers")
def get_carriers(
    keyword: str | None = Query(default=None),
    status: str | None = Query(default=None),
    min_weight: int | None = Query(default=None),
):
    result = carriers

    if keyword:
        keyword = keyword.lower()
        result = [
            c
            for c in result
            if keyword in c["code"].lower() or keyword in c["name"].lower()
        ]

    if status:
        result = [c for c in result if c["status"] == status]

    if min_weight is not None:
        result = [c for c in result if c["max_weight_capacity"] >= min_weight]

    return result


@app.get("/carriers/{carrier_id}")
def get_carrier(carrier_id: int):
    carrier = get_carrier_by_id(carrier_id)

    if carrier is None:
        raise HTTPException(status_code=404, detail="Carrier not found")

    return carrier


@app.put("/carriers/{carrier_id}")
def update_carrier(carrier_id: int, carrier_update: CarrierUpdate):
    carrier = get_carrier_by_id(carrier_id)

    if carrier is None:
        raise HTTPException(status_code=404, detail="Carrier not found")

    if is_duplicate_code(carrier_update.code, carrier_id):
        raise HTTPException(status_code=400, detail="Carrier code already exists")

    carrier.update(carrier_update.model_dump())

    return carrier


@app.delete("/carriers/{carrier_id}")
def delete_carrier(carrier_id: int):
    carrier = get_carrier_by_id(carrier_id)

    if carrier is None:
        raise HTTPException(status_code=404, detail="Carrier not found")

    carriers.remove(carrier)

    return {"message": "Carrier deleted successfully"}


# CRUD SHIPMENTS


@app.post("/shipments")
def create_shipment(shipment: ShipmentCreate):

    carrier = get_carrier_by_id(shipment.carrier_id)

    # Carrier tồn tại
    if carrier is None:
        raise HTTPException(status_code=404, detail="Carrier not found")

    # Carrier phải ACTIVE
    if carrier["status"] != "ACTIVE":
        raise HTTPException(status_code=400, detail="Carrier is not active")

    # Không vượt tải trọng
    if shipment.total_weight > carrier["max_weight_capacity"]:
        raise HTTPException(status_code=400, detail="Shipment exceeds carrier capacity")

    # Không được trùng ca cùng ngày
    for s in shipments:
        if (
            s["carrier_id"] == shipment.carrier_id
            and s["dispatch_date"] == shipment.dispatch_date
            and s["shift"] == shipment.shift
        ):
            raise HTTPException(
                status_code=400, detail="Carrier already has a shipment in this shift"
            )

    new_shipment = shipment.model_dump()
    new_shipment["id"] = len(shipments) + 1

    shipments.append(new_shipment)

    return new_shipment


@app.get("/shipments")
def get_shipments():
    return shipments
