import os
import getpass
import httpx
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_PUBLISHABLE_KEY"]

email = input("Email: ")
password = getpass.getpass("Password: ")

response = httpx.post(
    f"{SUPABASE_URL}/auth/v1/token",
    params={"grant_type": "password"},
    headers={
        "apikey": SUPABASE_KEY,
        "Content-Type": "application/json"
    },
    json={
        "email": email,
        "password": password
    },
    timeout=20
)

if response.status_code == 200:
    print("\nLogin successful!")
    print("\nAccess token:")
    print(response.json()["access_token"])
else:
    print("\nLogin failed:")
    print(response.status_code)
    print(response.text)
