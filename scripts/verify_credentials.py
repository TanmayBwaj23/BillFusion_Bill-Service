import httpx
import asyncio

async def verify_login():
    url = "http://localhost:8001/api/v1/auth/login"
    username = "david.kumar@techcorp.com"
    password = "Employee123"
    
    print(f"Attempting login to {url} with {username}...")
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                url, 
                json={"identifier": username, "password": password},
                headers={"Content-Type": "application/json"}
            )
            
            print(f"Status Code: {response.status_code}")
            if response.status_code == 200:
                print("Login SUCCESS!")
                print(f"Token received: {response.json().get('access_token')[:20]}...")
            else:
                print("Login FAILED!")
                print(f"Response: {response.text}")
                
        except Exception as e:
            print(f"Connection Error: {e}")

if __name__ == "__main__":
    asyncio.run(verify_login())
