#!/usr/bin/env python3
"""Validate Crux OpenAPI documents, event schemas, and declared examples."""

from __future__ import annotations

import argparse
import json
import sys
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from typing import Any

try:
    import yaml
    from jsonschema import Draft202012Validator, FormatChecker
    from openapi_spec_validator import validate_spec
    from referencing import Registry, Resource
except ImportError as exc:  # pragma: no cover - exercised only before setup
    print(
        "Missing contract validation dependencies. Install them with:\n"
        "  python -m pip install -r tests/contract/requirements.txt",
        file=sys.stderr,
    )
    raise SystemExit(2) from exc


class ContractError(RuntimeError):
    """A human-readable contract validation failure."""


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ContractError(f"Cannot parse JSON file {path}: {exc}") from exc


def load_yaml(path: Path) -> Any:
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise ContractError(f"Cannot parse YAML file {path}: {exc}") from exc


def resolve_json_pointer(document: Any, pointer: str) -> Any:
    if not pointer.startswith("#/"):
        raise ContractError(f"Only local OpenAPI references are supported: {pointer}")

    current = document
    for raw_part in pointer[2:].split("/"):
        part = raw_part.replace("~1", "/").replace("~0", "~")
        try:
            current = current[part]
        except (KeyError, TypeError) as exc:
            raise ContractError(f"Unresolved OpenAPI reference: {pointer}") from exc
    return current


def dereference_openapi_schema(
    node: Any,
    document: dict[str, Any],
    stack: tuple[str, ...] = (),
) -> Any:
    """Inline local schema references for standalone JSON Schema validation."""

    if isinstance(node, list):
        return [dereference_openapi_schema(item, document, stack) for item in node]

    if not isinstance(node, dict):
        return node

    if "$ref" in node:
        reference = node["$ref"]
        if reference in stack:
            chain = " -> ".join((*stack, reference))
            raise ContractError(
                f"Recursive OpenAPI schema reference is unsupported: {chain}"
            )
        target = deepcopy(resolve_json_pointer(document, reference))
        resolved = dereference_openapi_schema(target, document, (*stack, reference))
        siblings = {key: value for key, value in node.items() if key != "$ref"}
        if siblings:
            return {
                "allOf": [
                    resolved,
                    dereference_openapi_schema(siblings, document, stack),
                ]
            }
        return resolved

    return {
        key: dereference_openapi_schema(value, document, stack)
        for key, value in node.items()
    }


def event_registry(schema_paths: list[Path]) -> tuple[Registry, dict[Path, Any]]:
    registry = Registry()
    schemas: dict[Path, Any] = {}

    for path in schema_paths:
        schema = load_json(path)
        Draft202012Validator.check_schema(schema)
        schema_id = schema.get("$id")
        if not schema_id:
            raise ContractError(f"Event schema has no $id: {path}")
        registry = registry.with_resource(schema_id, Resource.from_contents(schema))
        schemas[path.resolve()] = schema

    return registry, schemas


def format_validation_errors(errors: list[Any]) -> str:
    rendered = []
    for error in sorted(errors, key=lambda item: list(item.absolute_path)):
        location = "/".join(str(part) for part in error.absolute_path) or "<root>"
        rendered.append(f"{location}: {error.message}")
    return "; ".join(rendered)


def parse_timestamp(value: str, label: str) -> datetime:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, ValueError) as exc:
        raise ContractError(f"{label} must be an RFC 3339 timestamp") from exc


def validate_score_semantics(instance: dict[str, Any], source: Path) -> None:
    measures = [("overall", instance["overall"])]
    measures.extend(
        (f"components/{index}/measure", component["measure"])
        for index, component in enumerate(instance["components"])
    )
    for label, measure in measures:
        if not (
            measure["lower_bound"] <= measure["value"] <= measure["upper_bound"]
        ):
            raise ContractError(
                f"{source}: {label} must satisfy lower_bound <= value <= upper_bound"
            )

    weight_total = sum(component["weight"] for component in instance["components"])
    if abs(weight_total - 1.0) > 1e-9:
        raise ContractError(f"{source}: component weights must sum to 1.0")

    computed_at = parse_timestamp(instance["computed_at"], "computed_at")
    valid_until = parse_timestamp(instance["valid_until"], "valid_until")
    if valid_until <= computed_at:
        raise ContractError(f"{source}: valid_until must be after computed_at")


def validate_computation_semantics(instance: dict[str, Any], source: Path) -> None:
    status = instance["status"]
    score_id = instance["score_id"]
    score_link = instance["links"]["score"]
    failure = instance["failure"]
    completed_at = instance["completed_at"]

    if status == "succeeded":
        if not score_id or not score_link or failure is not None or completed_at is None:
            raise ContractError(
                f"{source}: succeeded computation requires score and completion data"
            )
        if instance["progress"] != {"stage": "completed", "percent": 100}:
            raise ContractError(
                f"{source}: succeeded computation must report completed at 100 percent"
            )
    elif status == "failed":
        if failure is None or score_id is not None or score_link is not None:
            raise ContractError(
                f"{source}: failed computation requires failure and no score"
            )
    elif score_id is not None or score_link is not None or failure is not None:
        raise ContractError(
            f"{source}: non-terminal computation cannot expose score or failure data"
        )


def validate_semantics(schema_name: str, instance: Any, source: Path) -> None:
    if schema_name == "FinancialHealthScore":
        validate_score_semantics(instance, source)
    elif schema_name == "ScoreComputation":
        validate_computation_semantics(instance, source)


def validate_contracts(root: Path, verbose: bool = False) -> tuple[int, int, int]:
    contracts = root / "contracts"
    examples_root = contracts / "examples"
    manifest_path = examples_root / "manifest.yaml"

    openapi_paths = sorted((contracts / "openapi").glob("*.yaml"))
    event_paths = sorted((contracts / "events").glob("*.schema.json"))
    if not openapi_paths:
        raise ContractError("No OpenAPI documents found")
    if not event_paths:
        raise ContractError("No event schemas found")

    openapi_documents: dict[Path, dict[str, Any]] = {}
    for path in openapi_paths:
        document = load_yaml(path)
        validate_spec(document)
        openapi_documents[path.resolve()] = document
        if verbose:
            print(f"PASS OpenAPI: {path.relative_to(root)}")

    registry, event_schemas = event_registry(event_paths)
    if verbose:
        for path in event_paths:
            print(f"PASS JSON Schema: {path.relative_to(root)}")

    manifest = load_yaml(manifest_path)
    if not isinstance(manifest, dict) or manifest.get("version") != 1:
        raise ContractError("Example manifest must be an object with version: 1")
    entries = manifest.get("examples")
    if not isinstance(entries, list) or not entries:
        raise ContractError("Example manifest must declare at least one example")

    declared_files: set[Path] = set()
    valid_count = 0
    invalid_count = 0

    for entry in entries:
        if not isinstance(entry, dict):
            raise ContractError("Every example manifest entry must be an object")
        try:
            relative_file = Path(entry["file"])
            relative_document = Path(entry["document"])
            source_type = entry["source"]
            expected_valid = entry["valid"]
        except KeyError as exc:
            raise ContractError(f"Incomplete example manifest entry: {entry}") from exc

        if expected_valid not in (True, False):
            raise ContractError(f"Example valid flag must be boolean: {relative_file}")

        example_path = (examples_root / relative_file).resolve()
        document_path = (examples_root / relative_document).resolve()
        if not example_path.is_relative_to(examples_root.resolve()):
            raise ContractError(f"Example escapes examples directory: {relative_file}")
        if not document_path.is_relative_to(contracts.resolve()):
            raise ContractError(
                f"Schema escapes contracts directory: {relative_document}"
            )
        if example_path in declared_files:
            raise ContractError(f"Example is declared more than once: {relative_file}")
        declared_files.add(example_path)

        instance = load_json(example_path)
        schema_name = entry.get("schema", "")
        if source_type == "openapi":
            document = openapi_documents.get(document_path)
            if document is None:
                raise ContractError(f"Unknown OpenAPI document: {relative_document}")
            schemas = document.get("components", {}).get("schemas", {})
            if schema_name not in schemas:
                raise ContractError(
                    f"Unknown OpenAPI schema {schema_name!r} in {relative_document}"
                )
            schema = dereference_openapi_schema(schemas[schema_name], document)
            Draft202012Validator.check_schema(schema)
            validator = Draft202012Validator(
                schema,
                format_checker=FormatChecker(),
            )
        elif source_type == "json-schema":
            schema = event_schemas.get(document_path)
            if schema is None:
                raise ContractError(f"Unknown event schema: {relative_document}")
            validator = Draft202012Validator(
                schema,
                registry=registry,
                format_checker=FormatChecker(),
            )
        else:
            raise ContractError(f"Unsupported example source {source_type!r}")

        errors = list(validator.iter_errors(instance))
        actual_valid = not errors
        if actual_valid != expected_valid:
            expectation = "pass" if expected_valid else "fail"
            details = (
                format_validation_errors(errors) if errors else "no validation errors"
            )
            raise ContractError(
                f"{relative_file} should {expectation} validation, but got: {details}"
            )

        if expected_valid:
            validate_semantics(schema_name, instance, example_path)
            valid_count += 1
        else:
            invalid_count += 1
        if verbose:
            label = "valid" if expected_valid else "invalid as expected"
            print(f"PASS example ({label}): {relative_file}")

    discovered_files = {path.resolve() for path in examples_root.rglob("*.json")}
    undeclared = discovered_files - declared_files
    missing = declared_files - discovered_files
    if undeclared:
        names = ", ".join(str(path.relative_to(examples_root)) for path in undeclared)
        raise ContractError(f"JSON examples missing from manifest: {names}")
    if missing:
        names = ", ".join(str(path.relative_to(examples_root)) for path in missing)
        raise ContractError(f"Manifest examples do not exist: {names}")

    return len(openapi_paths), len(event_paths), valid_count + invalid_count


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate Crux OpenAPI, event schemas, and synthetic examples."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="Repository root (defaults to the parent of scripts/).",
    )
    parser.add_argument("--verbose", action="store_true", help="List every check.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        openapi_count, event_count, example_count = validate_contracts(
            args.root.resolve(),
            args.verbose,
        )
    except ContractError as exc:
        print(f"Contract validation failed: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # validation libraries expose several error classes
        print(f"Contract validation failed: {exc}", file=sys.stderr)
        return 1

    print(
        "Contract validation passed: "
        f"{openapi_count} OpenAPI document(s), "
        f"{event_count} event schema(s), "
        f"{example_count} example(s)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
