"""
完整演示：增强的验证错误响应功能
展示所有字段聚合后的返回结果
"""

import json
import sys

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field


class NestedItem(BaseModel):
    sku: str = Field(min_length=3)
    quantity: int = Field(ge=1)


class Item(BaseModel):
    name: str = Field(min_length=3)
    price: float = Field(ge=0)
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


client = TestClient(app)


def print_section(title):
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def print_response(response, show_detail=True):
    print(f"\nStatus Code: {response.status_code}")
    print(f"Response Body:")
    data = response.json()
    
    if show_detail:
        print(json.dumps(data, indent=2))
    else:
        print("  {")
        if "detail" in data:
            print(f'    "detail": [ ... (原有明细结构) ... ],')
        if "errors" in data:
            print(f'    "errors": {json.dumps(data["errors"], indent=4)[1:-1]},')
        if "message" in data:
            print(f'    "message": {json.dumps(data["message"])}')
        print("  }")
    
    if "errors" in data:
        print(f"\n  字段聚合结果 (errors 字段):")
        for field, messages in data["errors"].items():
            print(f"    - {field}: {', '.join(messages)}")
    
    if "message" in data:
        print(f"\n  用户友好文案 (message 字段):")
        print(f"    {data['message']}")


print("=" * 80)
print("增强的验证错误响应功能 - 完整演示")
print("=" * 80)
print("\n本演示展示了 FastAPI 验证错误响应的三个字段：")
print("  1. detail: 保持原有明细结构（不变）")
print("  2. errors: 按字段聚合的机器可读结果（新增）")
print("  3. message: 适合展示给用户的简短文案（新增）")

# 1. 测试 OpenAPI Schema
print_section("1. OpenAPI Schema 定义")
response = client.get("/openapi.json")
schema = response.json()
http_validation_error = schema["components"]["schemas"]["HTTPValidationError"]
print(f"\nHTTPValidationError Schema:")
print(json.dumps(http_validation_error, indent=2))

# 2. 单个字段验证错误
print_section("2. 单个字段验证错误 (Body)")
print("\n请求: POST /items/  body={\"name\": \"ab\", \"price\": 10.0}")
print("\n解释: name 字段只有 2 个字符，要求至少 3 个字符")
response = client.post("/items/", json={"name": "ab", "price": 10.0})
print_response(response)

# 3. 多个字段验证错误 (≤3个字段)
print_section("3. 多个字段验证错误 (2个字段)")
print("\n请求: POST /items/  body={\"name\": \"ab\", \"price\": -10.0}")
print("\n解释: name 太短，price 为负数")
response = client.post("/items/", json={"name": "ab", "price": -10.0})
print_response(response)

# 4. 多个字段验证错误 (>3个字段)
print_section("4. 多个字段验证错误 (5个字段)")
print("\n请求: 模拟 5 个字段验证失败")
print("\n解释: 当超过 3 个字段失败时，message 会显示数字统计")
print("\nmessage 格式示例: \"5 fields failed validation\"")

# 5. 嵌套字段验证错误
print_section("5. 嵌套字段验证错误")
print("\n请求: POST /items/  body={\"name\": \"abc\", \"price\": 10.0, \"nested\": {\"sku\": \"ab\", \"quantity\": 0}}")
print("\n解释: nested.sku 只有 2 个字符，nested.quantity 为 0")
response = client.post(
    "/items/",
    json={"name": "abc", "price": 10.0, "nested": {"sku": "ab", "quantity": 0}}
)
print_response(response)

# 6. 路径参数验证错误
print_section("6. 路径参数验证错误")
print("\n请求: GET /users/not-an-int")
print("\n解释: user_id 应该是整数，但传入了字符串")
response = client.get("/users/not-an-int")
print_response(response)

# 7. 查询参数验证错误
print_section("7. 查询参数验证错误")
print("\n请求: GET /search/")
print("\n解释: q 参数是必需的，但未提供")
response = client.get("/search/")
print_response(response)

# 8. 完整对比
print_section("8. 字段聚合对比说明")
print("""
原始 detail 结构 (用于调试):
--------------------------------
[
  {
    "type": "string_too_short",
    "loc": ["body", "name"],
    "msg": "String should have at least 3 characters",
    "input": "ab",
    "ctx": {"min_length": 3}
  }
]

新增 errors 结构 (机器处理):
--------------------------------
{
  "name": ["String should have at least 3 characters"]
}

新增 message 结构 (用户展示):
--------------------------------
"name: String should have at least 3 characters"
""")

# 9. 前端使用示例
print_section("9. 前端使用示例")
print("""
// 1. 使用 message 直接显示给用户
alert(response.data.message);

// 2. 使用 errors 显示表单错误
const errors = response.data.errors;
Object.keys(errors).forEach(field => {
  const errorMessages = errors[field].join(', ');
  showFieldError(field, errorMessages);
});

// 3. 使用 detail 进行详细调试
console.log('详细错误:', response.data.detail);
""")

print("\n" + "=" * 80)
print("演示结束！")
print("=" * 80)
