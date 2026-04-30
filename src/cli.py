"""journalist-toolkit CLI."""

from __future__ import annotations

import json
from pathlib import Path

import click

from .foia import draft_foia
from .redact import find_names_via_qwen, redact_text


@click.group()
def cli() -> None:
    """Investigative journalism toolkit."""


@cli.command()
@click.option("--agency", required=True)
@click.option("--jurisdiction", required=True, help="federal | california | texas | ...")
@click.option("--records", "records_description", required=True)
@click.option("--date-range", required=True, help="e.g. 'Jan 1 2024 to present'")
@click.option("--requester", required=True, help="JSON: {name, outlet, email}")
@click.option("--out", type=click.Path(path_type=Path), required=True)
def foia(agency: str, jurisdiction: str, records_description: str, date_range: str,
         requester: str, out: Path) -> None:
    """Draft a FOIA / public-records request."""
    requester_dict = json.loads(requester)
    text = draft_foia(agency=agency, jurisdiction=jurisdiction,
                      records_description=records_description, date_range=date_range,
                      requester=requester_dict)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    click.echo(f"wrote {out}")


@cli.command()
@click.argument("text_file", type=click.Path(exists=True, path_type=Path))
@click.option("--custom", help="Comma-separated terms to redact verbatim")
@click.option("--out", type=click.Path(path_type=Path), required=True)
@click.option("--use-qwen", is_flag=True, help="Also detect names via Qwen NER")
def redact(text_file: Path, custom: str | None, out: Path, use_qwen: bool) -> None:
    """Redact PII / sensitive terms from a text file."""
    text = text_file.read_text(encoding="utf-8")
    custom_terms = [t.strip() for t in (custom or "").split(",") if t.strip()]
    if use_qwen:
        names = find_names_via_qwen(text)
        custom_terms.extend(names)
        click.echo(f"  Qwen NER found names: {names}")
    redacted = redact_text(text, custom_terms=custom_terms)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(redacted, encoding="utf-8")
    click.echo(f"wrote {out}")


if __name__ == "__main__":
    cli()
