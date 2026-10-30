key = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImFrY2hweWJmaW5zZHNqanFneHN3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTMyMTAxOTEsImV4cCI6MjEwODc4NjE5MX0.MFbSGRutiRTiSaSSwaGC8wa0bUIvcrJaRWLMAKCZe-c"

import requests

s = requests.get("https://akchpybfinsdsjjqgxsw.supabase.co/rest/v1/semester?select=*", headers={"apikey": key})

print(s.json())