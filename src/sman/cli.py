import json
import sys
from importlib.resources import files


def load_command(command_name):
    data_file = files("sman").joinpath("data", f"{command_name}.json")

    if not data_file.is_file():
        return None

    with data_file.open("r", encoding="utf-8") as file:
        return json.load(file)


def show_command(command_data):
    print()
    print(command_data["command"].upper())
    print(command_data["description"])
    print()
    print(f'Syntax: {command_data["syntax"]}')
    print()

    for option in command_data["options"]:
        print(f'{option["short"]}, {option["long"]}')
        print(f'  Meaning: {option["meaning"]}')
        print(f'  Example: {option["example"]}')
        print()


def main():
    if len(sys.argv) < 2:
        print("Usage: sman COMMAND")
        return

    command_name = sys.argv[1]
    command_data = load_command(command_name)

    if command_data is None:
        print(f"No notes found for command: {command_name}")
        return

    show_command(command_data)
