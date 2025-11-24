"""
Debug JWT token to see what's inside
"""
import urllib.request
import urllib.error
import json
from jose import jwt

# Step 1: Get token
import os
print("ENVIRONMENT VARIABLES:")
print(f"SECRET_KEY: {os.environ.get('SECRET_KEY')}")
print(f"AUTH_SECRET_KEY: {os.environ.get('AUTH_SECRET_KEY')}")

login_url = "http://localhost:8001/api/v1/auth/login"
credentials = {
    "identifier": "david.kumar@techcorp.com",
    "password": "Employee123"
}

print("=" * 70)
print("DECODING JWT TOKEN (without verification)")
print("=" * 70)

try:
    req = urllib.request.Request(
        login_url, 
        data=json.dumps(credentials).encode('utf-8'),
        headers={'Content-Type': 'application/json'}
    )
    
    with urllib.request.urlopen(req) as response:
        data = json.loads(response.read().decode('utf-8'))
        token = data['access_token']
        
        # Decode without verification to see payload
        decoded = jwt.get_unverified_claims(token)
        
        print("\nToken Payload:")
        print(json.dumps(decoded, indent=2))
        
        print("\n" + "=" * 70)
        print("CHECKING IF TOKEN CAN BE VERIFIED WITH EXPECTED SECRET")
        print("=" * 70)
        
        # Try different secret keys
        potential_secrets = [
            "your-secret-key-change-this",
            "your-super-secret-key-change-in-production-must-be-32-chars-min",
            # Add any other potential secrets here
        ]
        
        # Also try to get from env if possible (though inside container it might be different)
        import os
        env_secret = os.environ.get('SECRET_KEY')
        if env_secret:
            potential_secrets.append(env_secret)
            
        auth_secret = os.environ.get('AUTH_SECRET_KEY')
        if auth_secret:
            potential_secrets.append(auth_secret)
        
        for secret in potential_secrets:
            try:
                verified = jwt.decode(token, secret, algorithms=["HS256"])
                print(f"\n✓ Token CAN be verified with secret: {secret[:30]}...")
                print(f"  Decoded payload: {json.dumps(verified, indent=2)}")
                break
            except Exception as e:
                print(f"\n✗ Token CANNOT be verified with secret: {secret[:30]}...")
                print(f"  Error: {str(e)[:100]}")

except urllib.error.URLError as e:
    print(f"Login failed: {e}")
    if hasattr(e, 'read'):
        print(e.read().decode('utf-8'))
except Exception as e:
    print(f"An error occurred: {e}")

