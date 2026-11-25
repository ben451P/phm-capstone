from dotenv import dotenv_values
import subprocess
import argparse
import sys

parser = argparse.ArgumentParser()
parser.add_argument("repo", help="owner/repo")
args = parser.parse_args()

config = dotenv_values(".env")
if not config:
    sys.exit("No .env file or it's empty")

for key, value in config.items():
    if value is None:
        print(f"Skipping {key}: no value", file=sys.stderr)
        continue
    result = subprocess.run(
        ["gh", "secret", "set", key, "--body", value, "--repo", args.repo],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(f"FAILED {key}: {result.stderr}", file=sys.stderr)
    else:
        print(f"OK {key}")