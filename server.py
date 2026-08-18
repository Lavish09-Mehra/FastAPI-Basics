"""
This is server side BMI calculator - Here you can enter you're detailes and check the BMI, and then store into 
database.json file 
"""
import json
from fastapi import FastAPI, HTTPException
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


# ------------------------------------------------------------------
# Helper functions - shared by ALL routes so the file I/O logic is
# written ONCE instead of copy-pasted into every endpoint.
# ------------------------------------------------------------------
def load_users() -> list:
    """
    Read all users from 'database.json'.

    Returns an empty list if the file is missing or contains no JSON,
    so the API never crashes on first launch.
    """
    try:
        with open("database.json", "r") as file:
            users = json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        # Missing file OR empty/corrupted file -> start fresh
        users = []
    return users


def save_users(users: list) -> None:
    """
    Write the full user list back to 'database.json' with pretty print.
    Every create/update/delete route ends by calling this.
    """
    with open("database.json", "w") as file:
        json.dump(users, file, indent=4)


def sync_next_id(users: list) -> None:
    """
    Make sure 'next_id' is always higher than every ID already in the file.
    This prevents duplicate IDs after the server restarts.
    """
    global next_id
    if users:
        max_existing_id = max(u["id"] for u in users)
        next_id = max(next_id, max_existing_id + 1)


def build_user_record(user: user_model) -> dict:
    """
    Convert a validated Pydantic model into the dict we store in JSON,
    including the two computed fields (BMI + verdict category).
    """
    return {
        "id": next_id,
        "name": user.name,
        "age": user.age,
        "height": user.height,
        "weight": user.weight,
        "bmi": user.calculate_bmi,
        "verdict": user.verdict_bmi
    }


# ==================================================================
# POST /bmi        -> CREATE a new user (this route already existed)
# ==================================================================
@app.post("/bmi")
def check_bmi(user: user_model):
    """
    Endpoint to receive user data, calculate BMI, save it to 'database.json',
    and return the created record.
    """
    global next_id

    # 1. Load whatever users already exist
    users = load_users()

    # 2. Avoid ID collisions after a restart
    sync_next_id(users)

    # 3. Build the new record using the shared helper
    new_user = build_user_record(user)

    # 4. Append, save, then move to the next free ID
    users.append(new_user)
    save_users(users)
    next_id += 1

<<<<<<< HEAD
    # 5. Return the created record (status code 200 by default)
    return new_user


# ==================================================================
# GET /bmi        -> READ - list ALL users
# ==================================================================
@app.get("/bmi")
def get_all_users():
    """
    Return every user stored in 'database.json'.
    """
    users = load_users()
    # A blank list is easy to read in the terminal / Swagger UI
    return users


# ==================================================================
# GET /bmi/{user_id} -> READ - fetch ONE user by its ID
# ------------------------------------------------------------------
# The {user_id} part of the URL becomes an argument with the SAME name.
# FastAPI knows it is an int from the type hint `user_id: int`.
# ==================================================================
@app.get("/bmi/{user_id}")
def get_user_by_id(user_id: int):
    """
    Find a single user. Raises 404 if no user has that ID.
    """
    users = load_users()

    # next(..., None) scans the list for the first matching ID,
    # or returns None if nothing is found.
    user = next((u for u in users if u["id"] == user_id), None)

    if user is None:
        # HTTPException -> proper 404 response with a readable detail
        raise HTTPException(status_code=404, detail=f"User with ID {user_id} not found")

    return user


# ==================================================================
# PUT /bmi/{user_id} -> UPDATE - replace an existing user
# ------------------------------------------------------------------
# PUT = "replace the whole record". We take the SAME validated model
# as POST, recompute BMI + verdict, and overwrite the stored entry.
# ==================================================================
@app.put("/bmi/{user_id}")
def update_user(user_id: int, user: user_model):
    """
    Update an existing user by ID using the new body data.
    Raises 404 if the ID does not exist.
    """
    users = load_users()

    # 1. Find the index of the user we want to replace
    index = next((i for i, u in enumerate(users) if u["id"] == user_id), None)

    if index is None:
        raise HTTPException(status_code=404, detail=f"User with ID {user_id} not found")

    # 2. Rebuild the record from the new body (ID stays the same!)
    updated_user = {
        "id": user_id,
        "name": user.name,
        "age": user.age,
        "height": user.height,
        "weight": user.weight,
        "bmi": user.calculate_bmi,
        "verdict": user.verdict_bmi
    }

    # 3. Swap the old record with the new one and save
    users[index] = updated_user
    save_users(users)

    return updated_user


# ==================================================================
# DELETE /bmi/{user_id} -> DELETE - remove one user by its ID
# ==================================================================
@app.delete("/bmi/{user_id}")
def delete_user(user_id: int):
    """
    Delete a user by ID. Raises 404 if the ID does not exist.
    """
    users = load_users()

    # 1. Keep only the users whose ID does NOT match
    remaining = [u for u in users if u["id"] != user_id]

    # 2. If nothing was removed, the ID never existed
    if len(remaining) == len(users):
        raise HTTPException(status_code=404, detail=f"User with ID {user_id} not found")

    # 3. Save the shorter list and return a confirmation message
    save_users(remaining)

    return {"message": f"User with ID {user_id} deleted successfully"}
=======
    # 7. Return the created user object as response
    return new_user
>>>>>>> 0713f0bbed41ac7a40d4656ed1a950d668fb811d
