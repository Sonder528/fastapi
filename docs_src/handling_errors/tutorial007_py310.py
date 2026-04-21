from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

app = FastAPI()


class Item(BaseModel):
    name: str = Field(min_length=3, description="Item name, at least 3 characters")
    price: float = Field(ge=0, description="Price must be non-negative")
    tags: list[str] | None = None


@app.post("/items/")
async def create_item(item: Item):
    return item


@app.get("/users/{user_id}")
async def get_user(user_id: int):
    return {"user_id": user_id}


@app.get("/search/")
async def search(q: str, page: int = 1):
    return {"q": q, "page": page}


client = TestClient(app)
