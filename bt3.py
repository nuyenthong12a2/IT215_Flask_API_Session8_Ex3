from fastapi import FastAPI, HTTPException, status, Query
from pydantic import BaseModel, Field
from datetime import date
from typing import Optional, Literal

app = FastAPI(title="API Hệ thống đặt chỗ không gian làm việc (Co-working Space)")


desks = [
    {"id": 1, "desk_number": "DSK-A-01", "zone": "Zone A - Quiet Space", "price_per_day": 150000.0, "status": "AVAILABLE"},
    {"id": 2, "desk_number": "DSK-B-02", "zone": "Zone B - Creative", "price_per_day": 200000.0, "status": "AVAILABLE"},
    {"id": 3, "desk_number": "DSK-C-03", "zone": "Zone C - Panoramic", "price_per_day": 250000.0, "status": "MAINTENANCE"}
]

bookings = [
    {
        "id": 1,
        "desk_id": 1,
        "customer_name": "Nguyen Van A",
        "booking_date": "2026-07-01",
        "payment_status": "PAID"
    }
]



class DeskModel(BaseModel):
    desk_number: str
    zone: str
    price_per_day: float = Field(..., gt=0, description="Giá thuê phải lớn hơn 0")
    status: Literal["AVAILABLE", "UNAVAILABLE", "MAINTENANCE"]

class BookingModel(BaseModel):
    desk_id: int
    customer_name: str
    booking_date: date
    payment_status: Literal["PENDING", "PAID", "CANCELLED"]



@app.post("/desks", tags=["Desks"], status_code=status.HTTP_201_CREATED)
def create_desk(desk: DeskModel):
   
    if any(d["desk_number"] == desk.desk_number for d in desks):
        raise HTTPException(status_code=400, detail="Desk number already exists")
        
    new_id = max([d["id"] for d in desks]) + 1 if desks else 1
    desk_dict = desk.model_dump()
    desk_dict["id"] = new_id
    desks.append(desk_dict)
    return desk_dict

@app.get("/desks", tags=["Desks"], status_code=status.HTTP_200_OK)
def get_all_desks(
    zone_keyword: Optional[str] = Query(None, description="Tìm kiếm từ khóa trong zone"),
    max_price: Optional[float] = Query(None, description="Lọc giá cao nhất"),
    status: Optional[str] = Query(None, description="Lọc chính xác theo trạng thái bàn")
):
    filtered_desks = desks.copy()
    
    if zone_keyword:
        filtered_desks = [d for d in filtered_desks if zone_keyword.lower() in d["zone"].lower()]
        
    if max_price is not None:
        filtered_desks = [d for d in filtered_desks if d["price_per_day"] <= max_price]
        
    if status:
        filtered_desks = [d for d in filtered_desks if d["status"] == status.upper()]
        
    return filtered_desks

@app.get("/desks/{desk_id}", tags=["Desks"])
def get_desk(desk_id: int):
    for d in desks:
        if d["id"] == desk_id:
            return d
    raise HTTPException(status_code=404, detail="Desk not found")

@app.put("/desks/{desk_id}", tags=["Desks"], status_code=status.HTTP_200_OK)
def update_desk(desk_id: int, desk_update: DeskModel):
    for d in desks:
        if d["id"] == desk_id:
           
            if any(other["desk_number"] == desk_update.desk_number and other["id"] != desk_id for other in desks):
                raise HTTPException(status_code=400, detail="Desk number already exists")
                
            d.update(desk_update.model_dump())
            d["id"] = desk_id  
            return d
    raise HTTPException(status_code=404, detail="Desk not found")
    
@app.delete("/desks/{desk_id}", tags=["Desks"], status_code=status.HTTP_204_NO_CONTENT)
def delete_desk(desk_id: int):
    for i, d in enumerate(desks):
        if d["id"] == desk_id:
            desks.pop(i)
         
    raise HTTPException(status_code=404, detail="Desk not found")

@app.post("/bookings", tags=["Bookings"], status_code=status.HTTP_201_CREATED)
def create_booking(booking_in: BookingModel):
    booking_dict = booking_in.model_dump()
    
   
    for d in desks:
        if d["id"] == booking_dict["desk_id"]:
            target_desk = d
            break
            
    if not target_desk:
        raise HTTPException(status_code=400, detail="Desk does not exist")
        
    
    if target_desk["status"] != "AVAILABLE":
        raise HTTPException(status_code=400, detail="Desk is not available for booking (e.g., MAINTENANCE/UNAVAILABLE)")
        
   
    date_str = str(booking_dict["booking_date"])
    
   
    is_overbooked = any(
        b["desk_id"] == booking_dict["desk_id"] and b["booking_date"] == date_str 
        for b in bookings
    )
    if is_overbooked:
        raise HTTPException(status_code=400, detail="This desk has already been booked for the selected date")
    
    new_id = max([b["id"] for b in bookings]) + 1 if bookings else 1
    
    booking_dict["id"] = new_id
    booking_dict["booking_date"] = date_str  # Lưu trữ dưới dạng string cho đồng bộ với dữ liệu mẫu
    
    bookings.append(booking_dict)
    return booking_dict

@app.get("/bookings", tags=["Bookings"], status_code=status.HTTP_200_OK)
def get_all_bookings():
    return bookings