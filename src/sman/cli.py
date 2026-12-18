import argparse
import json
import sys
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
DEFAULT_SELECTOR = "@default"
DEFAULT_TITLE = "Without options"
REQUIRED_COMMAND_FIELDS = {"command", "description", "syntax", "options"}
REQUIRED_OPTION_FIELDS = {"short", "long", "meaning", "example"}


def get_data_file(command_name):
    name = Path(command_name)
    if not command_name or name.name != command_name or command_name in (".", ".."):
        raise ValueError("Use a command name, not a path.")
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
    data_file = get_data_file(command_name)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    temporary_file = data_file.with_suffix(".json.tmp")
    with temporary_file.open("w", encoding="utf-8") as file:
        json.dump(command_data, file, ensure_ascii=False, indent=4)
        file.write("\n")
    temporary_file.replace(data_file)


def normalize_option(option_name):
    return option_name.strip().lstrip("-")


def is_default(option):
    return not (option.get("short", "").strip() or option.get("long", "").strip())


def option_title(option):
    names = (option.get("short", "").strip(), option.get("long", "").strip())
    return ", ".join(name for name in names if name) or DEFAULT_TITLE


def find_option(command_data, option_name):
    search_name = normalize_option(option_name)
    if not search_name:
        return None
    for option in command_data["options"]:
        if search_name == DEFAULT_SELECTOR:
            if is_default(option):
                return option
        elif search_name in (
            normalize_option(option.get("short", "")),
            normalize_option(option.get("long", "")),
        ):
            return option
    return None


def show_option(option):
    from shutil import get_terminal_size
    from textwrap import fill

    width = max(12, min(80, get_terminal_size(fallback=(80, 24)).columns))

    def print_body(text, first="    ", rest="    "):
        for index, line in enumerate(text.splitlines() or [""]):
            print(fill(
                line.strip(), width=width,
                initial_indent=first if index == 0 else rest,
                subsequent_indent=rest,
                break_long_words=False, break_on_hyphens=False,
            ) if line.strip() else "")

    print(option_title(option))
    print("\n  Meaning")
    meaning = option["meaning"]
    for piece in meaning if isinstance(meaning, list) else [meaning]:
        print_body(piece)

    if option.get("notes"):
        print("\n  Notes")
        for note in option["notes"]:
            print_body(note, first="    - ", rest="      ")

    print("\n  Try it")
    for line in option["example"].splitlines():
        print_body(line)
    print()



def show_full_example(command_data):
    full_example = command_data.get("full_example")

    if not full_example:
        print("No full example saved.")
        print()
        return

    print("Full example")

    command = full_example.get("command", "")
    if command:
        print(f" {command}")

    breakdown = full_example.get("breakdown", [])

    if breakdown:
        print()
        print(" Breakdown")

        for line in breakdown:
            print(f" - {line}")

    print()


def show_verify(command_data):
    verify = command_data.get("verify")

    if not verify:
        print("No verification command saved.")
        print()
        return

    print("Verify")

    command = verify.get("command", "")
    meaning = (
        verify.get("meaning")
        or verify.get("simple")
        or ""
    )

    if command:
        print(f" {command}")

    if meaning:
        print()
        print(" Meaning")
        print(f" {meaning}")

    status = verify.get("status", {})

    if status:
        print()
        print(" Status")
        for key, meaning in status.items():
            print(f" {key} = {meaning}")

    print()


def show_optional_sections(command_data):
    if command_data.get("full_example"):
        show_full_example(command_data)

    if command_data.get("verify"):
        show_verify(command_data)



def show_permission(command_data):
    permission = command_data.get("permission")

    if not permission:
        print("No permission information saved.")
        print()
        return

    print("Permission")

    required = permission.get("required", "")
    simple = permission.get("simple", "")

    if required:
        print(f"  Required: {required}")

    if simple:
        print(f"  {simple}")

    print()


def show_command(command_data, option_name=None):
    if option_name in ("@example", "@full-example", "@full_example"):
        print()
        show_full_example(command_data)
        return

    if option_name == "@verify":
        print()
        show_verify(command_data)
        return

    if option_name == "@permission":
        print()
        show_permission(command_data)
        return

    if option_name:
        option = find_option(command_data, option_name)

        if option is None:
            print(f"Option not found: {option_name}")
            return

        print()
        show_option(option)
        return

    print()
    print(command_data["command"])
    print(command_data["description"])
    print()
    print(f'Syntax: {command_data["syntax"]}')
    print()
    if command_data.get("permission"):
        show_permission(command_data)


    options = command_data.get("options", [])

    if not options:
        print("No options saved.")
        print()
    else:
        for option in options:
            show_option(option)

    show_optional_sections(command_data)


def command_show(args):
    command_data = load_command(args.command)
    if command_data is None:
        print(f"No notes found for command: {args.command}")
        return
    show_command(command_data, args.option)


def command_new(args):
    if get_data_file(args.command).exists():
        print(f"Command already exists: {args.command}")
        return
    print(f"Create command: {args.command}")
    print()
    description = input("Description: ").strip()
    syntax = input("Syntax: ").strip()
    if not description or not syntax:
        print("Description and syntax cannot be empty.")
        return
    save_command(args.command, {
        "command": args.command,
        "description": description,
        "syntax": syntax,
        "options": [],
    })
    print()
    print(f"Created command: {args.command}")


def read_notes():
    notes = []
    print("Enter notes one at a time.")
    print("Press Enter on an empty note to finish.")
    while True:
        note = input("Note: ").strip()
        if not note:
            return notes
        notes.append(note)


def check_names(command_data, short_name, long_name, current=None):
    names = set()
    if not short_name and not long_name:
        existing = find_option(command_data, DEFAULT_SELECTOR)
        if existing is not None and existing is not current:
            return f"A note without options already exists. Use: sman edit {command_data['command']} {DEFAULT_SELECTOR}"
    for name in (short_name, long_name):
        if not name:
            continue
        normalized = normalize_option(name)
        if not normalized:
            return "An option name cannot consist only of dashes."
        if normalized == DEFAULT_SELECTOR:
            return f"{DEFAULT_SELECTOR} is reserved for the note without options."
        existing = find_option(command_data, name)
        if normalized in names or (existing is not None and existing is not current):
            return f"Option already exists: {name}"
        names.add(normalized)
    return None


def command_add(args):
    command_data = load_command(args.command)
    if command_data is None:
        print(f"No notes found for command: {args.command}")
        print(f"Create it first with: sman new {args.command}")
        return
    print(f"Add a note or option to: {args.command}")
    print("Leave both names blank for a note about running without options.")
    short_name = input("Short option: ").strip()
    long_name = input("Long option: ").strip()
    error = check_names(command_data, short_name, long_name)
    if error:
        print(error)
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
    print()
    print(f"Saved {option_title(new_option)} to {args.command}.")


def prompt_keep(label, current_value):
    if isinstance(current_value, list):
        print(f"Current {label.lower()}:")
        for line in current_value:
            print(f"  {line}" if line else "")
        return input(f"{label} (Enter to keep): ").strip() or current_value
    return input(f"{label} [{current_value}]: ").strip() or current_value


def edit_text_lines(label, value, *, as_list=False):
    lines = list(value) if isinstance(value, list) else value.split("\n") if value else []
    print(f"\nCurrent {label}:")
    for number, line in enumerate(lines, 1):
        print(f" {number}. {line}")
    action = input(f"{label} [Enter=keep, a=append, i=insert, r=edit lines, d=delete line]: ").strip().lower()
    if action == "d":
        if len(lines) <= 1:
            print("Cannot delete the last line.")
            return value

        answer = input(f"Delete line [1-{len(lines)}; Enter=cancel]: ").strip()

        if not answer.isascii() or not answer.isdecimal():
            print("Canceled.")
            return value

        number = int(answer)

        if not 1 <= number <= len(lines):
            print("Invalid line number.")
            return value

        updated = lines[:number - 1] + lines[number:]

        if not any(line.strip() for line in updated):
            print("Cannot leave Meaning empty.")
            return value

        print(f"Deleted line {number}: {lines[number - 1]}")
        return updated if as_list else "\n".join(updated)
    elif action == "r":
        updated = [prompt_keep(f"{label} {n}", line) for n, line in enumerate(lines, 1)]
    elif action in ("a", "i"):
        position = len(lines)
        if action == "i":
            while True:
                answer = input(f"Insert after line [0-{len(lines)}; Enter=cancel]: ").strip()
                if not answer:
                    return value
                if answer.isascii() and answer.isdecimal() and len(answer) <= len(str(len(lines))):
                    position = int(answer)
                    if position <= len(lines):
                        break
                print("Enter a line number in the displayed range.")
        print("Enter text line by line. Blank lines are kept. Type :done to finish.")
        extra = []
        while True:
            line = input("Line: ")
            if line.strip() == ":done":
                break
            extra.append(line)
        updated = lines[:position] + extra + lines[position:]
    else:
        if action:
            print("Unknown choice. Kept current text.")
        return value
    if updated == lines or not any(line.strip() for line in updated):
        return value
    return updated if as_list else "\n".join(updated)


def command_edit(args):
    command_data = load_command(args.command)

    if command_data is None:
        print(f"No notes found for command: {args.command}")
        return

    if args.option == "@permission":
        current = command_data.get("permission", {})

        print(f"Editing Permission from {args.command}")
        print("Press Enter to keep the current value.")
        print()

        required = prompt_keep(
            "Required",
            current.get("required", ""),
        )

        simple = prompt_keep(
            "Simple",
            current.get("simple", ""),
        )

        if not required or not simple:
            print("Required and Simple cannot be empty.")
            return

        command_data["permission"] = {
            "required": required,
            "simple": simple,
        }

        save_command(args.command, command_data)

        print()
        print("Updated Permission.")
        return

    # Special section: Full example
    if args.option in ("@example", "@full-example", "@full_example"):
        current = command_data.get("full_example", {})

        print(f"Editing Full example from {args.command}")
        print("Press Enter to keep the current value.")
        print()

        command = prompt_keep(
            "Command",
            current.get("command", ""),
        )

        if not command:
            print("Command cannot be empty.")
            return

        current_breakdown = current.get("breakdown", [])

        if current_breakdown:
            print()
            print("Current breakdown:")
            for number, line in enumerate(current_breakdown, start=1):
                print(f" {number}. {line}")

        print()
        print("Breakdown action:")
        print(" k = keep current breakdown")
        print(" a = add lines")
        print(" r = replace all lines")
        print(" c = clear breakdown")

        action = input("Choose [k/a/r/c]: ").strip().lower()

        breakdown = list(current_breakdown)

        if action == "a":
            print("Enter breakdown lines one at a time.")
            print("Press Enter on an empty line to finish.")

            while True:
                line = input("Line: ").strip()
                if not line:
                    break
                breakdown.append(line)

        elif action == "r":
            breakdown = []
            print("Enter new breakdown lines one at a time.")
            print("Press Enter on an empty line to finish.")

            while True:
                line = input("Line: ").strip()
                if not line:
                    break
                breakdown.append(line)

        elif action == "c":
            breakdown = []

        elif action not in ("", "k"):
            print("Invalid choice. Breakdown was kept.")

        command_data["full_example"] = {
            "command": command,
            "breakdown": breakdown,
        }

        save_command(args.command, command_data)

        print()
        print("Updated Full example.")
        return

    # Special section: Verify
    if args.option == "@verify":
        current = command_data.get("verify", {})

        print(f"Editing Verify from {args.command}")
        print("Press Enter to keep the current value.")
        print()

        command = prompt_keep(
            "Command",
            current.get("command", ""),
        )

        meaning = prompt_keep(
            "Meaning",
            current.get("meaning", "")
            or current.get("simple", ""),
        )

        if not command:
            print("Command cannot be empty.")
            return

        if not meaning:
            print("Meaning cannot be empty.")
            return

        status = dict(current.get("status", {}))

        print()
        print("Status action:")
        print(" k = keep")
        print(" a = add or update")
        print(" c = clear")

        action = input("Choose [k/a/c]: ").strip().lower()

        if action == "a":
            print("Enter status codes and meanings.")
            print("Empty code = finish.")

            while True:
                key = input("Status code: ").strip()

                if not key:
                    break

                value = input(f"Meaning [{status.get(key, '')}]: ").strip()

                if value:
                    status[key] = value

        elif action == "c":
            status = {}

        elif action not in ("", "k"):
            print("Invalid choice. Status kept.")

        command_data["verify"] = {
            "command": command,
            "meaning": meaning,
        }

        if status:
            command_data["verify"]["status"] = status

        save_command(args.command, command_data)

        print()
        print("Updated Verify.")
        return

    # Normal option
    option = find_option(command_data, args.option)

    if option is None:
        print(f"Option not found: {args.option}")
        return

    print(f"Editing {option_title(option)} from {args.command}")
    print("Press Enter to keep the current value.")
    print()

    if not is_default(option):
        short_name = prompt_keep(
            "Short option",
            option.get("short", ""),
        )
        long_name = prompt_keep(
            "Long option",
            option.get("long", ""),
        )

        error = check_names(
            command_data,
            short_name,
            long_name,
            current=option,
        )

        if error:
            print(error)
            return

        option["short"] = short_name
        option["long"] = long_name

    option["meaning"] = edit_text_lines(
        "Meaning",
        option.get("meaning", ""),
        as_list=True,
    )

    option["example"] = edit_text_lines(
        "Example",
        option.get("example", ""),
    )

    current_notes = option.get("notes", [])

    if current_notes:
        print("\nCurrent notes:")
        for number, note in enumerate(current_notes, start=1):
            print(f" {number}. {note}")

    print("\nNotes action:")
    print(" k = keep current notes")
    print(" a = add new notes")
    print(" r = edit notes line by line (Enter to keep)")
    print(" c = clear notes")

    action = input("Choose [k/a/r/c]: ").strip().lower()

    if action == "a":
        new_notes = read_notes()

        if new_notes:
            option.setdefault("notes", []).extend(new_notes)
            print(f"Added {len(new_notes)} note(s).")
        else:
            print("No new notes added.")

    elif action == "r":
        if not current_notes:
            print("No notes to edit. Use 'a' to add notes.")
        else:
            for number, note in enumerate(current_notes, start=1):
                current_notes[number - 1] = prompt_keep(
                    f"Note {number}",
                    note,
                )

    elif action == "c":
        option.pop("notes", None)
        print("Notes cleared.")

    elif action not in ("", "k"):
        print("Invalid choice. Notes were kept.")

    save_command(args.command, command_data)

    print()
    print(f"Updated {option_title(option)}.")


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
    title = option_title(option)
    answer = input(f"Remove {title} from {args.command}? [y/N]: ").strip().lower()
    if answer != "y":
        print("Canceled.")
        return
    command_data["options"].remove(option)
    save_command(args.command, command_data)
    print(f"Removed {title} from {args.command}.")


def command_list(_args):
    data_files = sorted(DATA_DIR.glob("*.json"))
    if not data_files:
        print("No commands saved.")
        return
    print("Saved commands:\n")
    for data_file in data_files:
        command_data = load_command(data_file.stem)
        if validate_command_data(command_data):
            print(f" {data_file.stem}: invalid data")
            continue
        options = command_data["options"]
        option_count = sum(not is_default(option) for option in options)
        suffix = " + note without options" if any(map(is_default, options)) else ""
        word = "option" if option_count == 1 else "options"
        print(f" {command_data['command']}: {option_count} {word}{suffix}")


def validate_option(option, option_number):
    label = f"option {option_number}"
    if not isinstance(option, dict):
        return [f"{label} is not an object"]
    errors = [f"{label} is missing '{field}'" for field in sorted(REQUIRED_OPTION_FIELDS - option.keys())]
    for field in ("short", "long", "example"):
        if field in option and not isinstance(option[field], str):
            errors.append(f"{label}: '{field}' must be text")
    for field in ("short", "long"):
        value = option.get(field)
        if isinstance(value, str) and value.strip():
            name = normalize_option(value)
            if not name or name == DEFAULT_SELECTOR:
                errors.append(f"{label}: invalid or reserved '{field}'")
    if "meaning" in option:
        meaning = option["meaning"]
        if not isinstance(meaning, str) and not is_text_list(meaning):
            errors.append(f"{label}: 'meaning' must be text or a list of text lines")
    if "notes" in option and not is_text_list(option["notes"]):
        errors.append(f"{label}: 'notes' must be a list of text lines")
    return errors


def is_text_list(value):
    return isinstance(value, list) and all(isinstance(line, str) for line in value)


def validate_command_data(command_data):
    if not isinstance(command_data, dict):
        return ["top-level data must be an object"]
    errors = [f"missing field '{field}'" for field in sorted(REQUIRED_COMMAND_FIELDS - command_data.keys())]
    for field in ("command", "description", "syntax"):
        if field in command_data and not isinstance(command_data[field], str):
            errors.append(f"'{field}' must be text")
    if "options" not in command_data:
        return errors
    options = command_data["options"]
    if not isinstance(options, list):
        return errors + ["'options' must be a list"]
    seen_names = set()
    seen_default = False
    for number, option in enumerate(options, start=1):
        option_errors = validate_option(option, number)
        if option_errors:
            errors.extend(option_errors)
            continue
        if is_default(option):
            if seen_default:
                errors.append(f"option {number}: duplicate note without options")
            seen_default = True
            continue
        for field in ("short", "long"):
            name = normalize_option(option[field])
            if not name:
                continue
            if name in seen_names:
                errors.append(f"option {number}: duplicate name '{name}'")
            seen_names.add(name)
    return errors


def command_validate(_args):
    data_files = sorted(DATA_DIR.glob("*.json"))
    if not data_files:
        print("No data files found.")
        return 0
    total_errors = 0
    for data_file in data_files:
        try:
            with data_file.open("r", encoding="utf-8") as file:
                errors = validate_command_data(json.load(file))
        except (json.JSONDecodeError, UnicodeError, OSError) as error:
            errors = [str(error)]
        if errors:
            print(f"ERROR {data_file.name}")
            for error in errors:
                print(f" {error}")
            total_errors += len(errors)
        else:
            print(f"OK {data_file.name}")
    print()
    if total_errors:
        print(f"Validation failed with {total_errors} error(s).")
        return 1
    print("All data files are valid.")
    return 0


def build_parser():
    parser = argparse.ArgumentParser(prog="sman", description="My personal Linux command manual.")
    parser.add_argument("--version", action="version", version="sman 1.0.0")
    subparsers = parser.add_subparsers(dest="action", required=True)
    actions = (
        ("show", command_show, "Show a command or option."),
        ("new", command_new, "Create a new command."),
        ("add", command_add, "Add an option or a note without options."),
        ("edit", command_edit, "Edit an option or a note without options."),
        ("remove", command_remove, "Remove an option or a note without options."),
        ("list", command_list, "List saved commands."),
        ("validate", command_validate, "Validate all JSON data files."),
    )
    for name, handler, help_text in actions:
        action = subparsers.add_parser(name, help=help_text)
        action.set_defaults(function=handler)
        if name not in ("list", "validate"):
            action.add_argument("command")
        if name in ("show", "edit", "remove"):
            selector_help = "Option name without leading dashes (e.g. n), or @default."
            if name == "show":
                action.add_argument("option", nargs="?", help=selector_help)
            else:
                action.add_argument("option", help=selector_help)
    return parser


def main():
    arguments = sys.argv[1:]
    known_actions = {"show", "new", "add", "edit", "remove", "list", "validate", "-h", "--help", "--version"}
    if arguments and arguments[0] not in known_actions:
        arguments.insert(0, "show")
    # Treat a short flag after the command name as a lookup selector.
    if len(arguments) == 3 and arguments[0] == "show":
        selector = arguments[2]
        if len(selector) == 2 and selector[0] == "-" and selector[1].isalpha():
            arguments.insert(2, "--")
    parser = build_parser()
    args = parser.parse_args(arguments)
    try:
        return args.function(args)
    except (ValueError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\nCanceled.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
