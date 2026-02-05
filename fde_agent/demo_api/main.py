from fastapi import FastAPI, HTTPException
from typing import List
from models import User

app = FastAPI()

users = [
    User(id=1, name="John Doe", email="john@example.com"),
    User(id=2, name="Jane Doe", email="jane@example.com")
]

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/users", response_model=List[User])
def get_users():
    return users

@app.post("/users", response_model=User)
def create_user(user: User):
    users.append(user)
    return user

@app.get("/users/{id}", response_model=User)
def get_user(id: int):
    for user in users:
        if user.id == id:
            return user
    raise HTTPException(status_code=404, detail="User not found")