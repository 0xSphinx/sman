import argparse
import json
import sys
from pathlib import Path


DATA_DIR = Path(__file__).parent / "data"

REQUIRED_COMMAND_FIELDS = {
    "command",
    "description",
    "syntax",
    "options",
}

REQUIRED_OPTION_FIELDS = {
    "short",
    "long",
    "meaning",
    "example",
}


def get_data_file(command_name):
    return DATA_DIR / f"{command_name}.json"


def load_command(command_name):
    data_file = get_data_file(command_name)

    if not data_file.is_file():
        return None

    try:
        with data_file.open("r", encoding="utf-8") as file:
            return json.load(file)
    except json.JSONDecodeError as error:
        print(f"Invalid JSON in {data_file.name}: {error}")
        return None


def save_command(command_name, command_data):
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    data_file = get_data_file(command_name)
    temporary_file = data_file.with_suffix(".json.tmp")

    with temporary_file.open("w", encoding="utf-8") as file:
        json.dump(
            command_data,
            file,
            ensure_ascii=False,
            indent=4,
        )
        file.write("\n")

    temporary_file.replace(data_file)


def normalize_option(option_name):
    return option_name.lstrip("-")


def find_option(command_data, option_name):
    search_name = normalize_option(option_name)

    for option in command_data["options"]:
        short_name = normalize_option(option.get("short", ""))
        long_name = normalize_option(option.get("long", ""))

        if search_name in (short_name, long_name):
            return option

    return None


def show_option(option):
    long_name = option.get("long", "")
    option_title = option.get("short", "")

    if long_name:
        option_title += f", {long_name}"

    print(option_title)
    print(f' Meaning: {option["meaning"]}')

    notes = option.get("notes", [])

    if notes:
        print(" Notes:")
        for note in notes:
            print(f" - {note}")

    print(f' Example: {option["example"]}')
    print()


def show_command(command_data, option_name=None):
    if option_name:
        option = find_option(command_data, option_name)

        if option is None:
            print(f"Option not found: {option_name}")
            return

        print()
        show_option(option)
        return

    print()
    print(command_data["command"].upper())
    print(command_data["description"])
    print()
    print(f'Syntax: {command_data["syntax"]}')
    print()

    if not command_data["options"]:
        print("No options saved.")
        print()
        return

    for option in command_data["options"]:
        show_option(option)


def command_show(args):
    command_data = load_command(args.command)

    if command_data is None:
        print(f"No notes found for command: {args.command}")
        return

    show_command(command_data, args.option)


def command_new(args):
    command_name = args.command
    data_file = get_data_file(command_name)

    if data_file.exists():
        print(f"Command already exists: {command_name}")
        return

    print(f"Create command: {command_name}")
    print()

    description = input("Description: ").strip()
    syntax = input("Syntax: ").strip()

    if not description or not syntax:
        print("Description and syntax cannot be empty.")
        return

    command_data = {
        "command": command_name,
        "description": description,
        "syntax": syntax,
        "options": [],
    }

    save_command(command_name, command_data)

    print()
    print(f"Created command: {command_name}")


def read_notes():
    notes = []

    print("Enter notes one at a time.")
    print("Press Enter on an empty note to finish.")

    while True:
        note = input("Note: ").strip()

        if not note:
            break

        notes.append(note)

    return notes


def command_add(args):
    command_data = load_command(args.command)

    if command_data is None:
        print(f"No notes found for command: {args.command}")
        print(f"Create it first with: sman new {args.command}")
        return

    print(f"Add an option to: {args.command}")
    print()

    short_name = input("Short option: ").strip()
    long_name = input("Long option: ").strip()

    if not short_name and not long_name:
        print("At least one option name is required.")
        return

    for name in (short_name, long_name):
        if name and find_option(command_data, name):
            print(f"Option already exists: {name}")
            return

    meaning = input("Meaning: ").strip()

    if not meaning:
        print("Meaning cannot be empty.")
        return

    notes = read_notes()

    example = input("Example: ").strip()

    if not example:
        print("Example cannot be empty.")
        return

    new_option = {
        "short": short_name,
        "long": long_name,
        "meaning": meaning,
        "example": example,
    }

    if notes:
        new_option["notes"] = notes

    command_data["options"].append(new_option)

    save_command(args.command, command_data)

    saved_name = short_name or long_name

    print()
    print(f"Saved {saved_name} to {args.command}.")


def prompt_keep(label, current_value):
    new_value = input(f"{label} [{current_value}]: ").strip()

    if new_value:
        return new_value

    return current_value


def command_edit(args):
    command_data = load_command(args.command)

    if command_data is None:
        print(f"No notes found for command: {args.command}")
        return

    option = find_option(command_data, args.option)

    if option is None:
        print(f"Option not found: {args.option}")
        return

    print(f"Editing {args.option} from {args.command}")
    print("Press Enter to keep the current value.")
    print()

    option["short"] = prompt_keep(
        "Short option",
        option.get("short", ""),
    )

    option["long"] = prompt_keep(
        "Long option",
        option.get("long", ""),
    )

    option["meaning"] = prompt_keep(
        "Meaning",
        option.get("meaning", ""),
    )

    option["example"] = prompt_keep(
        "Example",
        option.get("example", ""),
    )

    current_notes = option.get("notes", [])

    if current_notes:
        print()
        print("Current notes:")

        for number, note in enumerate(current_notes, start=1):
            print(f" {number}. {note}")

    print()
    print("Notes action:")
    print(" k = keep current notes")
    print(" a = add new notes")
    print(" r = replace notes")
    print(" c = clear notes")

    notes_action = input(
        "Choose [k/a/r/c]: "
    ).strip().lower()

    if notes_action == "a":
        print()
        print("Add new notes:")
        new_notes = read_notes()

        if new_notes:
            option.setdefault("notes", []).extend(new_notes)
            print(f"Added {len(new_notes)} note(s).")
        else:
            print("No new notes added.")

    elif notes_action == "r":
        print()
        print("Replace current notes:")
        new_notes = read_notes()

        if new_notes:
            option["notes"] = new_notes
        else:
            option.pop("notes", None)

    elif notes_action == "c":
        option.pop("notes", None)
        print("Notes cleared.")

    elif notes_action not in ("", "k"):
        print("Invalid choice. Notes were kept.")

    save_command(args.command, command_data)

    print()
    print(
        f"Updated {option.get('short') or option.get('long')}."
    )


def command_remove(args):
    command_data = load_command(args.command)

    if command_data is None:
        print(f"No notes found for command: {args.command}")
        return

    option = find_option(command_data, args.option)

    if option is None:
        print(f"Option not found: {args.option}")
        return

    show_option(option)

    answer = input(
        f"Remove {args.option} from {args.command}? [y/N]: "
    ).strip().lower()

    if answer != "y":
        print("Canceled.")
        return

    command_data["options"].remove(option)
    save_command(args.command, command_data)

    print(f"Removed {args.option} from {args.command}.")


def command_list(_args):
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    data_files = sorted(DATA_DIR.glob("*.json"))

    if not data_files:
        print("No commands saved.")
        return

    print("Saved commands:")
    print()

    for data_file in data_files:
        command_data = load_command(data_file.stem)

        if command_data is None:
            print(f" {data_file.stem}: invalid data")
            continue

        option_count = len(command_data.get("options", []))
        word = "option" if option_count == 1 else "options"

        print(
            f" {command_data['command']}: "
            f"{option_count} {word}"
        )


def validate_option(option, option_number):
    errors = []

    if not isinstance(option, dict):
        return [
            f"option {option_number} is not an object"
        ]

    missing_fields = REQUIRED_OPTION_FIELDS - option.keys()

    for field in sorted(missing_fields):
        errors.append(
            f"option {option_number} is missing '{field}'"
        )

    if "notes" in option and not isinstance(
        option["notes"],
        list,
    ):
        errors.append(
            f"option {option_number}: 'notes' must be a list"
        )

    return errors


def validate_command_data(command_data):
    errors = []

    if not isinstance(command_data, dict):
        return ["top-level data must be an object"]

    missing_fields = (
        REQUIRED_COMMAND_FIELDS - command_data.keys()
    )

    for field in sorted(missing_fields):
        errors.append(f"missing field '{field}'")

    if "options" not in command_data:
        return errors

    if not isinstance(command_data["options"], list):
        errors.append("'options' must be a list")
        return errors

    seen_names = set()

    for number, option in enumerate(
        command_data["options"],
        start=1,
    ):
        errors.extend(
            validate_option(option, number)
        )

        if not isinstance(option, dict):
            continue

        for field in ("short", "long"):
            name = normalize_option(
                option.get(field, "")
            )

            if not name:
                continue

            if name in seen_names:
                errors.append(
                    f"option {number}: "
                    f"duplicate name '{name}'"
                )
            else:
                seen_names.add(name)

    return errors


def command_validate(_args):
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    data_files = sorted(DATA_DIR.glob("*.json"))

    if not data_files:
        print("No data files found.")
        return

    total_errors = 0

    for data_file in data_files:
        try:
            with data_file.open(
                "r",
                encoding="utf-8",
            ) as file:
                command_data = json.load(file)

        except json.JSONDecodeError as error:
            print(f"ERROR {data_file.name}")
            print(f" Invalid JSON: {error}")
            total_errors += 1
            continue

        errors = validate_command_data(command_data)

        if errors:
            print(f"ERROR {data_file.name}")

            for error in errors:
                print(f" {error}")

            total_errors += len(errors)

        else:
            print(f"OK {data_file.name}")

    print()

    if total_errors:
        print(
            f"Validation failed with "
            f"{total_errors} error(s)."
        )
    else:
        print("All data files are valid.")


def build_parser():
    parser = argparse.ArgumentParser(
        prog="sman",
        description="My personal Linux command manual.",
    )

    parser.add_argument(
        "--version",
        action="version",
        version="sman 1.0.0",
    )

    subparsers = parser.add_subparsers(
        dest="action",
        required=True,
    )

    show_parser = subparsers.add_parser(
        "show",
        help="Show a command or option.",
    )

    show_parser.add_argument("command")

    show_parser.add_argument(
        "option",
        nargs="?",
        help="Option name without leading dashes, such as n.",
    )

    show_parser.set_defaults(
        function=command_show
    )

    new_parser = subparsers.add_parser(
        "new",
        help="Create a new command.",
    )

    new_parser.add_argument("command")

    new_parser.set_defaults(
        function=command_new
    )

    add_parser = subparsers.add_parser(
        "add",
        help="Add an option to a command.",
    )

    add_parser.add_argument("command")

    add_parser.set_defaults(
        function=command_add
    )

    edit_parser = subparsers.add_parser(
        "edit",
        help="Edit an existing option.",
    )

    edit_parser.add_argument("command")

    edit_parser.add_argument(
        "option",
        help="Option name without leading dashes, such as n.",
    )

    edit_parser.set_defaults(
        function=command_edit
    )

    remove_parser = subparsers.add_parser(
        "remove",
        help="Remove an option.",
    )

    remove_parser.add_argument("command")

    remove_parser.add_argument(
        "option",
        help="Option name without leading dashes, such as n.",
    )

    remove_parser.set_defaults(
        function=command_remove
    )

    list_parser = subparsers.add_parser(
        "list",
        help="List saved commands.",
    )

    list_parser.set_defaults(
        function=command_list
    )

    validate_parser = subparsers.add_parser(
        "validate",
        help="Validate all JSON data files.",
    )

    validate_parser.set_defaults(
        function=command_validate
    )

    return parser


def main():
    arguments = sys.argv[1:]

    known_actions = {
        "show",
        "new",
        "add",
        "edit",
        "remove",
        "list",
        "validate",
        "-h",
        "--help",
        "--version",
    }

    if arguments and arguments[0] not in known_actions:
        arguments.insert(0, "show")

    parser = build_parser()
    args = parser.parse_args(arguments)

    args.function(args)
