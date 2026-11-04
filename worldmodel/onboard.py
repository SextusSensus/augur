"""Public guided onboarding CLI for supported WorldModel training templates."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.contracts import ContractValidationError
from src.onboarding import catalog, create_project, inspect_project, train_project, validate_project


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description="Create and train a supported structured WorldModel without editing code or configuration.")
    commands = result.add_subparsers(dest="command", required=True)
    commands.add_parser("catalog", help="List supported training templates and limitations.")
    create = commands.add_parser("create", help="Generate a complete project from a supported template.")
    create.add_argument("--template", required=True)
    create.add_argument("--name", required=True)
    create.add_argument("--owner", required=True)
    create.add_argument("--project-dir", required=True, type=Path)
    for name in ("validate", "train", "inspect"):
        command = commands.add_parser(name)
        command.add_argument("--project", required=True, type=Path)
    return result


def main() -> int:
    args = parser().parse_args()
    try:
        if args.command == "catalog":
            output = catalog()
        elif args.command == "create":
            output = create_project(args.project_dir, name=args.name, owner=args.owner, template=args.template)
        elif args.command == "validate":
            output = validate_project(args.project)
        elif args.command == "train":
            output = train_project(args.project)
        else:
            output = inspect_project(args.project)
    except ContractValidationError as exc:
        print(json.dumps({"status": "refused", "error": str(exc)}, sort_keys=True))
        return 2
    print(json.dumps(output, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
