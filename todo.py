#!/usr/bin/env python3
import argparse
import json
import sys
from pathlib import Path

TASKS_FILE = Path(__file__).parent / "tasks.json"


def load_tasks() -> list[dict]:
    if not TASKS_FILE.exists():
        return []
    return json.loads(TASKS_FILE.read_text())


def save_tasks(tasks: list[dict]) -> None:
    TASKS_FILE.write_text(json.dumps(tasks, indent=2))


def next_id(tasks: list[dict]) -> int:
    return max((t["id"] for t in tasks), default=0) + 1


def cmd_add(args: argparse.Namespace) -> None:
    tasks = load_tasks()
    task = {"id": next_id(tasks), "title": args.title, "done": False}
    tasks.append(task)
    save_tasks(tasks)
    print(f"Added #{task['id']}: {task['title']}")


def cmd_list(args: argparse.Namespace) -> None:
    tasks = load_tasks()
    if not tasks:
        print("No tasks.")
        return

    for t in tasks:
        status = "x" if t["done"] else " "
        print(f"  [{status}] #{t['id']}  {t['title']}")


def cmd_done(args: argparse.Namespace) -> None:
    tasks = load_tasks()
    for t in tasks:
        if t["id"] == args.id:
            if t["done"]:
                print(f"#{args.id} is already done.")
            else:
                t["done"] = True
                save_tasks(tasks)
                print(f"Completed #{args.id}: {t['title']}")
            return
    print(f"No task with id {args.id}.", file=sys.stderr)
    sys.exit(1)


def cmd_delete(args: argparse.Namespace) -> None:
    tasks = load_tasks()
    remaining = [t for t in tasks if t["id"] != args.id]
    if len(remaining) == len(tasks):
        print(f"No task with id {args.id}.", file=sys.stderr)
        sys.exit(1)
    save_tasks(remaining)
    print(f"Deleted #{args.id}.")


def main() -> None:
    parser = argparse.ArgumentParser(prog="todo", description="Terminal todo app")
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")
    sub.required = True

    p_add = sub.add_parser("add", help="Add a new task")
    p_add.add_argument("title", help="Task description")
    p_add.set_defaults(func=cmd_add)

    p_list = sub.add_parser("list", help="List all tasks")
    p_list.set_defaults(func=cmd_list)

    p_done = sub.add_parser("done", help="Mark a task as complete")
    p_done.add_argument("id", type=int, metavar="ID")
    p_done.set_defaults(func=cmd_done)

    p_del = sub.add_parser("delete", help="Delete a task")
    p_del.add_argument("id", type=int, metavar="ID")
    p_del.set_defaults(func=cmd_delete)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
