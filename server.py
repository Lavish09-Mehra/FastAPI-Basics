"""
This is server side BMI calculator - Here you can enter you're detailes and check the BMI, and then store into 
database.json file 
"""
import json
from fastapi import FastAPI
from typing import Annotated
from pydantic import BaseModel, Field, computed_field

# Initialize the FastAPI application
app = FastAPI()

# Global variable to keep track of the next unique ID
next_id = 1


class user_model(BaseModel):
    # 'Annotated' lets us attach validation metadata using Pydantic's 'Field'
    name: Annotated[str, Field(..., max_length=20, description="User's name (max 20 chars)")]
    age: Annotated[int, Field(..., strict=True, gt=0, lt=100, description="Age between 1 and 99")]
    height: Annotated[float, Field(..., gt=0, description="Height in centimeters")]
    weight: Annotated[float, Field(..., gt=0, description="Weight in kilograms")]

    @computed_field
    @property
    def calculate_bmi(self) -> float:
        """
        Computes the Body Mass Index (BMI) dynamically.
        Formula: weight (kg) / [height (m)]^2
        """
        # Convert height from centimeters to meters before squaring
        bmi = round(self.weight / ((self.height / 100) ** 2), 2)
        return bmi

    @computed_field
    @property
    def verdict_bmi(self) -> str:
        """
        Determines the health category based on the calculated BMI.
        """
        bmi = self.calculate_bmi
        if bmi < 18.5:
            return "Under-Weight"
        elif 18.5 <= bmi < 25.0:
            return "Normal"
        elif 25.0 <= bmi < 30.0:
            return "Over-Weight"
        else:
            return "Obese"


@app.post("/bmi")
def check_bmi(user: user_model):
    """
    Endpoint to receive user data, calculate BMI, save it to 'database.json',
    and return the saved record.
    """
    global next_id

    # 1. Try reading existing data from 'database.json'
    try:
        with open("database.json", "r") as file:
            users = json.load(file)
    except FileNotFoundError:
        # If the file doesn't exist yet, initialize an empty list
        users = []
    except json.JSONDecodeError:
        # If the file exists but is empty or corrupted, fallback to an empty list
        users = []

    # 2. Synchronize 'next_id' based on existing records in the file 
    # (prevents duplicate IDs if the app restarts)
    if users:
        max_existing_id = max(u["id"] for u in users)
        next_id = max(next_id, max_existing_id + 1)

    # 3. Construct the new user dictionary including computed Pydantic fields
    new_user = {
        "id": next_id,
        "name": user.name,
        "age": user.age,
        "height": user.height,
        "weight": user.weight,
        "bmi": user.calculate_bmi,
        "verdict": user.verdict_bmi
    }

    # 4. Append the new user to our list
    users.append(new_user)

    # 5. Save the updated list back to 'database.json' with pretty formatting
    with open("database.json", "w") as file:
        json.dump(users, file, indent=4)

    # 6. Increment ID for the next request
    next_id += 1

    # 7. Return the created user object as response
    return new_user
