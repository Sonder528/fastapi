from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field


class NestedItem(BaseModel):
    sku: str = Field(min_length=3)
    quantity: int = Field(ge=1)


class Item(BaseModel):
    name: str = Field(min_length=3)
    price: float = Field(ge=0)
    tags: list[str] | None = None
    nested: NestedItem | None = None


app = FastAPI()


@app.post("/items/")
async def create_item(item: Item):
    return item


@app.get("/users/{user_id}")
async def get_user(user_id: int):
    return {"user_id": user_id}


@app.get("/search/")
async def search(q: str, page: int = 1):
    return {"q": q, "page": page}


@app.post("/multi/")
async def create_multi(
    a: int = Field(ge=0),
    b: int = Field(ge=0),
    c: int = Field(ge=0),
    d: int = Field(ge=0),
    e: int = Field(ge=0),
):
    return {"a": a, "b": b, "c": c, "d": d, "e": e}


client = TestClient(app)


def test_single_field_validation_error():
    response = client.post(
        "/items/",
        json={"name": "ab", "price": 10.0}
    )
    assert response.status_code == 422
    data = response.json()
    
    assert "detail" in data
    assert "errors" in data
    assert "message" in data
    
    assert isinstance(data["errors"], dict)
    assert "name" in data["errors"]
    assert isinstance(data["message"], str)
    assert "name" in data["message"]


def test_multiple_fields_validation_error():
    response = client.post(
        "/items/",
        json={"name": "ab", "price": -10.0}
    )
    assert response.status_code == 422
    data = response.json()
    
    assert "detail" in data
    assert "errors" in data
    assert "message" in data
    
    assert isinstance(data["errors"], dict)
    assert "name" in data["errors"]
    assert "price" in data["errors"]
    assert "Validation failed for" in data["message"]


def test_many_fields_validation_error():
    response = client.post(
        "/multi/",
        json={"a": -1, "b": -1, "c": -1, "d": -1, "e": -1}
    )
    assert response.status_code == 422
    data = response.json()
    
    assert "detail" in data
    assert "errors" in data
    assert "message" in data
    assert "fields failed validation" in data["message"]


def test_nested_field_validation_error():
    response = client.post(
        "/items/",
        json={"name": "abc", "price": 10.0, "nested": {"sku": "ab", "quantity": 0}}
    )
    assert response.status_code == 422
    data = response.json()
    
    assert "detail" in data
    assert "errors" in data
    assert "message" in data
    
    assert "nested.sku" in data["errors"]
    assert "nested.quantity" in data["errors"]


def test_path_param_validation_error():
    response = client.get("/users/not-an-int")
    assert response.status_code == 422
    data = response.json()
    
    assert "detail" in data
    assert "errors" in data
    assert "message" in data
    
    assert "user_id" in data["errors"]


def test_query_param_validation_error():
    response = client.get("/search/")
    assert response.status_code == 422
    data = response.json()
    
    assert "detail" in data
    assert "errors" in data
    assert "message" in data
    
    assert "q" in data["errors"]


def test_errors_structure():
    response = client.post(
        "/items/",
        json={"name": "ab", "price": -10.0}
    )
    data = response.json()
    
    assert isinstance(data["errors"], dict)
    for field, messages in data["errors"].items():
        assert isinstance(field, str)
        assert isinstance(messages, list)
        for msg in messages:
            assert isinstance(msg, str)


def test_message_structure():
    response = client.post(
        "/items/",
        json={"name": "ab", "price": 10.0}
    )
    data = response.json()
    
    assert isinstance(data["message"], str)
    assert len(data["message"]) > 0


def test_openapi_schema_includes_new_fields():
    response = client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    
    http_validation_error = schema["components"]["schemas"]["HTTPValidationError"]
    assert "properties" in http_validation_error
    assert "detail" in http_validation_error["properties"]
    assert "errors" in http_validation_error["properties"]
    assert "message" in http_validation_error["properties"]
    
    errors_prop = http_validation_error["properties"]["errors"]
    assert errors_prop["type"] == "object"
    assert "description" in errors_prop
    
    message_prop = http_validation_error["properties"]["message"]
    assert message_prop["type"] == "string"
    assert "description" in message_prop
