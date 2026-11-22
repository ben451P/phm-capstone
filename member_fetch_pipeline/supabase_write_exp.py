import os
from dotenv import load_dotenv
from supabase import create_client, Client

from datetime import datetime

load_dotenv()

url: str = os.environ.get("SUPABASE_ENDPOINT")
key: str = os.environ.get("SUPABASE_PUBLIC_KEY")
print(url, key)
supabase: Client = create_client(url, key)

# read starts here
try:
    response = supabase.table("semester").select("*").execute()
    print("Data read successfully:", response.data)
except Exception as e:
    print("Read error:", e)

# write starts here
try:
    auth_response = supabase.auth.sign_in_with_password({
        "email": os.environ.get("SUPABASE_EMAIL"),
        "password": os.environ.get("SUPABASE_PASSWORD")
    })
    print("Signed in as:", auth_response.user.email)

    insert_response = supabase.table("semester").insert({
        "unique_id": "Fall 2026",
        "year": 2035,
        "season": "stix",
        "start_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "end_date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }).execute()
    print("Insert successful:", insert_response.data)

except Exception as e:
    print("Write error:", e)