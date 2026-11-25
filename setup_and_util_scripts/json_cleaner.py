import json

with open("secrets/token.json", "r+") as file:
    x = json.loads(file.read())
    file.seek(0)
    file.write(json.dumps(x, indent=2))