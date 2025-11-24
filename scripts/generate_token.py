from jose import jwt
import os
from datetime import datetime, timedelta

SECRET_KEY = os.getenv("AUTH_SECRET_KEY")
if not SECRET_KEY:
    print("Warning: AUTH_SECRET_KEY not found in env")
    SECRET_KEY = "your-super-secret-key-change-this-in-production-min-32-chars"
ALGORITHM = "HS256"

payload = {
    "sub": "EMP001",
    "email": "john.doe@techcorp.com",
    "role": "employee",
    "employee_id": "EMP001",
    "exp": datetime.utcnow() + timedelta(minutes=30),
    "aud": "billfusion-api"
}

token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
with open("/app/token.txt", "w") as f:
    f.write(token)
print("Token written to /app/token.txt")
