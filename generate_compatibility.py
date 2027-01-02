import argparse
import html
import json
from pathlib import Path


def load_metadata(metadata_file: Path) -> list[dict[str, str]]:
    metadata = json.loads(metadata_file.read_text(encoding="utf-8"))
    if not isinstance(metadata, list):
        raise ValueError(f"{metadata_file} must contain a JSON array.")

    required_keys = {"uuid", "name", "website"}
    for entry in metadata:
        if not isinstance(entry, dict) or not required_keys.issubset(entry):
            raise ValueError(
                f"Each entry in {metadata_file} must include uuid, name, and website."
            )
        if not all(isinstance(entry[key], str) for key in required_keys):
            raise ValueError(
                f"Each entry in {metadata_file} must have string uuid, name, and website values."
            )
    return metadata


def load_metadata_for_directories(directories: list[Path]) -> list[dict[str, str]]:
    metadata_by_uuid: dict[str, dict[str, str]] = {}
    for directory in directories:
        metadata_file = directory.parent / f"{directory.name}_metadata.json"
        for entry in load_metadata(metadata_file):
            metadata_by_uuid[entry["uuid"]] = entry
    return list(metadata_by_uuid.values())


def scan_directory(directory: Path) -> set[str]:
    if not directory.is_dir():
        raise FileNotFoundError(f"Vendordep directory does not exist: {directory}")

    uuids = set()
    for vendordep_file in sorted(directory.glob("*.json")):
        vendordep = json.loads(vendordep_file.read_text(encoding="utf-8"))
        uuid = vendordep.get("uuid") if isinstance(vendordep, dict) else None
        if not isinstance(uuid, str):
            raise ValueError(f"{vendordep_file} must contain a string uuid.")
        uuids.add(uuid)
    return uuids


def render_html(
    metadata: list[dict[str, str]], directories: list[Path], compatible: list[set[str]]
) -> str:
    headers = "".join(
        f"<th scope=\"col\">{html.escape(directory.name)}</th>"
        for directory in directories
    )
    rows = []
    for entry in sorted(metadata, key=lambda item: item["name"].casefold()):
        name = html.escape(entry["name"])
        website = html.escape(entry["website"], quote=True)
        cells = []
        for uuids in compatible:
            if entry["uuid"] in uuids:
                cells.append(
                    '<td class="status compatible" aria-label="Compatible">✓</td>'
                )
            else:
                cells.append(
                    '<td class="status incompatible" aria-label="No compatible vendordep">✗</td>'
                )
        rows.append(
            f'<tr><th scope="row"><a href="{website}">{name}</a></th>{"".join(cells)}</tr>'
        )

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Vendordep Compatibility</title>
  <style>
    :root {{ color-scheme: light; font-family: system-ui, sans-serif; color: #24292f; }}
    body {{ margin: 0; padding: 1rem 1.25rem; background: #f6f8fa; }}
    main {{ width: fit-content; max-width: 100%; margin: 0 auto; }}
    h1 {{ margin: 0 0 .25rem; font-size: 1.4rem; }}
    p {{ margin: .25rem 0 .5rem; color: #57606a; font-size: .9rem; }}
    .table-wrap {{ width: fit-content; max-width: 100%; overflow-x: auto; border: 1px solid #d0d7de; border-radius: 6px; background: white; }}
    table {{ width: max-content; border-collapse: collapse; font-size: .9rem; }}
    th, td {{ padding: .35rem .65rem; border-bottom: 1px solid #d8dee4; text-align: left; }}
    thead th {{ background: #f6f8fa; white-space: nowrap; }}
    tbody th {{ font-weight: 500; }}
    tbody tr:last-child th, tbody tr:last-child td {{ border-bottom: 0; }}
    a {{ color: #0969da; text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    .status {{ width: 3.5rem; text-align: center; font-size: 1rem; font-weight: 700; }}
    .compatible {{ color: #1a7f37; }}
    .incompatible {{ color: #cf222e; }}
    .legend {{ margin-top: .5rem; }}
    @media (max-width: 600px) {{ body {{ padding: .5rem; }} th, td {{ padding: .3rem .45rem; }} }}
  </style>
</head>
<body>
  <main>
    <h1>Vendordep Compatibility by WPILib Version</h1>
    <p>Compatibility is based on whether at least one vendordep for the library is available.</p>
    <div class="table-wrap">
      <table>
        <thead><tr><th scope="col">Library</th>{headers}</tr></thead>
        <tbody>
          {"".join(rows)}
        </tbody>
      </table>
    </div>
    <p class="legend"><span class="compatible">✓</span> Compatible vendordep available
      &nbsp;&nbsp; <span class="incompatible">✗</span> No compatible vendordep</p>
  </main>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a standalone HTML vendordep compatibility matrix."
    )
    parser.add_argument(
        "--metadata",
        type=Path,
        help="Metadata JSON file that defines the library rows. Defaults to the union of metadata for the selected directories.",
    )
    parser.add_argument(
        "--directories",
        nargs="+",
        type=Path,
        required=True,
        help="Vendordep directories to compare.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("vendordep-compatibility.html"),
        help="HTML report output path.",
    )
    args = parser.parse_args()

    metadata = (
        load_metadata(args.metadata)
        if args.metadata is not None
        else load_metadata_for_directories(args.directories)
    )
    compatible = [scan_directory(directory) for directory in args.directories]
    report = render_html(metadata, args.directories, compatible)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(report, encoding="utf-8")
    print(f"Wrote compatibility report to {args.output}")


if __name__ == "__main__":
    main()
