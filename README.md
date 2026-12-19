# sman

**Linux commands, explained like a friend would.**

`sman` is a small, just-for-fun learning project that makes Linux commands a little less intimidating. It keeps short explanations, practical examples, and personal notes in your terminal, inspired by the idea of learning by explaining things simply.

This is **not a replacement for `man`**, official documentation, or hands-on practice. It is a friendly companion for beginners, built and updated as I learn Linux myself. Some notes may be incomplete or imperfect.

## What can it do?

- Look up a saved command and its options.
- Read plain-English meanings and examples.
- See extra notes about permissions, full examples, and ways to verify results when available.
- Add or edit your own notes using the CLI.

## Requirements

- Linux with Python 3 installed
- Git, if you want to clone the repository

## Quick start (no installation required)

Clone the project:

```bash
git clone https://github.com/0xSphinX/sman.git
cd sman
```

Run it directly from the project folder:

```bash
python3 src/sman/cli.py list
python3 src/sman/cli.py who
python3 src/sman/cli.py useradd @default
python3 src/sman/cli.py useradd @verify
python3 src/sman/cli.py validate
```

These commands use the files in the cloned repository. You do not need to install a Python package just to try them.

## Optional: use `sman` from any directory

If you use Bash, add a shortcut pointing to the cloned copy. From inside the `sman` project folder:

```bash
printf '\nalias sman=%q\n' "python3 \"$PWD/src/sman/cli.py\"" >> "$HOME/.bashrc"
```

Open a new terminal, or run `source ~/.bashrc`, then try:

```bash
sman list
sman who
sman useradd @permission
```

The `@permission` section appears only for commands that have permission notes saved. If you move or rename the cloned folder, update the alias.

## Learning and editing

Some examples of the CLI's note-taking workflow:

```bash
sman new examplecmd
sman add examplecmd
sman edit useradd @default
sman edit useradd @permission
sman validate
```

`new`, `add`, and `edit` change local JSON data. Make a backup or commit your changes before experimenting. Run `sman` without arguments to see its built-in usage information. Not every Linux command or option is covered yet.

## A note about examples

Examples are for learning. Read a command before executing it, especially when it uses `sudo`, modifies users, or changes files. `sman` explains commands; it does not guarantee that an example is safe for every machine.

## Why I made this

I wanted a place to save what I learn about Linux in words I actually understand. Instead of memorizing flags, I try to explain *what a command does*, *why it matters*, and *how to check the result*. If it helps another beginner smile while learning, that's a bonus.

## Feedback

This is a personal learning experiment, not a polished product. Suggestions and corrections are welcome through GitHub Issues. Thanks for checking it out!
