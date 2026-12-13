"""One command for the whole flow: `uv run dic <command>`.

Commands:
    run              Profile and certify every workbook in data/raw/ (automated part).
    profile          Only the profiling reports.
    certify          Only the certification.
    catalog-draft    Ask Gemini for field descriptions (needs GEMINI_API_KEY).
    catalog-publish  Publish the data dictionary once a human approved every field.

The catalog is kept out of `run` on purpose: it needs a human review between
the draft and the publication.
"""

import argparse

from data_ingestion_certification import catalog, certify, profiling


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="dic", description="Data Ingestion Certification & Catalog"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("run", help="profile and certify every workbook in data/raw/")
    commands.add_parser("profile", help="write profiling reports")
    commands.add_parser("certify", help="certify every workbook in data/raw/")
    commands.add_parser("catalog-draft", help="ask Gemini for field descriptions")
    commands.add_parser("catalog-publish", help="publish the human-approved dictionary")
    args = parser.parse_args(argv)

    if args.command in ("run", "profile"):
        print("== Profiling")
        profiling.main([])
    if args.command in ("run", "certify"):
        print("== Certification")
        return certify.main([])
    if args.command == "catalog-draft":
        print(f"Written: {catalog.draft()}")
    if args.command == "catalog-publish":
        print(f"Written: {catalog.publish()}")
    return 0
