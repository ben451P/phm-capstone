from dotenv import dotenv_values
import subprocess
import argparse

parser = argparse.ArgumentParser(description="Process a file with optional flags.")

parser.add_argument("repo", help="Positional argument (required)")

args = parser.parse_args()

config = dotenv_values(".env")  # loads as dict

for key, value in config.items():
    command = f'''
    gh secret set {key} --body "{value}" --repo {args.repo}
    '''
    key
    subprocess.run(command.strip().split())
