import httpx
import asyncio
import json

async def test():
    with open("/app/token.txt", "r") as f:
        token = f.read().strip()
    url = "http://127.0.0.1:8001/api/v1/employee/export"
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    data = {
        "report_type": "monthly_statement",
        "format": "pdf",
        "month": "2024-11"
    }
    
    print(f"Testing export to {url}...")
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(url, headers=headers, json=data)
            print(f"Status: {response.status_code}")
            print(f"Response: {response.text}")
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(test())
