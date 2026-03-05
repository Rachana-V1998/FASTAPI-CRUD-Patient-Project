from fastapi import FastAPI, Path, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, computed_field, ValidationError
import json
from typing import Annotated, Literal, Optional

app = FastAPI()


class Patient(BaseModel):
    patient_id: Annotated[str, Field(...)]
    name: Annotated[str, Field(...)]
    age: Annotated[int, Field(..., gt=0)]
    gender: Annotated[Literal['male', 'female', 'other'], Field(...)]
    height_cm: Annotated[float, Field(..., gt=0)]
    weight_kg: Annotated[float, Field(..., gt=0)]

    @computed_field
    @property
    def bmi(self) -> float:
        height_m = self.height_cm / 100
        return round(self.weight_kg / (height_m ** 2), 2)


class PatientUpdate(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = Field(default=None, gt=0)
    gender: Optional[Literal['male', 'female', 'other']] = None
    height_cm: Optional[float] = Field(default=None, gt=0)
    weight_kg: Optional[float] = Field(default=None, gt=0)


def load_data():
    try:
        with open("patient.json", "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def save_data(data):
    with open("patient.json", "w") as f:
        json.dump(data, f, indent=4)


@app.get("/")
def hello():
    return {"hello": "hi"}


@app.get("/view")
def view():
    return load_data()


@app.get("/patient/{patient_id}")
def view_patient(patient_id: str = Path(...)):
    data = load_data()
    if patient_id in data:
        return data[patient_id]
    raise HTTPException(status_code=404, detail="Patient not found")


@app.post("/create")
def create_patient(patient: Patient):
    data = load_data()

    if patient.patient_id in data:
        raise HTTPException(status_code=400, detail="Patient already exists")

    data[patient.patient_id] = patient.model_dump(exclude=['patient_id'])
    save_data(data)

    return JSONResponse(status_code=201, content={"message": "Patient created"})


@app.put("/edit/{patient_id}")
def update_patient(patient_id: str, patient_update: PatientUpdate):
    data = load_data()

    if patient_id not in data:
        raise HTTPException(status_code=404, detail="Patient not found")

    existing_patient = data[patient_id]
    update_data = patient_update.model_dump(exclude_unset=True)

    # Update fields
    for key, value in update_data.items():
        existing_patient[key] = value

    # Validate safely
    try:
        validated_patient = Patient(patient_id=patient_id, **existing_patient)
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=e.errors())

    data[patient_id] = validated_patient.model_dump(exclude=['patient_id'])
    save_data(data)

    return {"message": "Patient updated"}

@app.delete("/delete/{patient_id}")
def delete_patient(patient_id: str):
    data = load_data()

    if patient_id not in data:
        raise HTTPException(status_code=404, detail="Patient not found")

    del data[patient_id]

    save_data(data)   # ← pass data here

    return JSONResponse(
        status_code=200,
        content={"message": "Patient deleted"}
    )