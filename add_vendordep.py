import json
import argparse
import re
from pathlib import Path
import shutil


def parse_wpilib_version(value):
    """Parse <year>.<imageBreaking>-<WPILibBreaking>[.<WPILibNonBreaking>].

    The optional nonbreaking value is ignored
    """
    if not isinstance(value, str):
        raise ValueError('expected a string')
    match = re.fullmatch(r'(\d+)\.(\d+)-(\d+)(?:\.(\d+))?', value)
    if not match:
        raise ValueError('expected <year>.<imageBreaking>-<WPILibBreaking>[.<WPILibNonBreaking>]')
    parts = [int(match.group(n)) for n in (1, 2, 3)]
    if any(part > 2147483647 for part in parts):
        raise ValueError('one or more parts are too large')
    return tuple(parts)


def get_bundle_name(vendordep_contents: dict[str, object]) -> str:
    """Determine the bundle (directory/metadata) name for a vendordep.

    Prefers the new `wpilibVersion` key, falling back to the legacy
    `wpilibYear` and `frcYear` keys.
    """
    if "wpilibVersion" in vendordep_contents:
        value = vendordep_contents["wpilibVersion"]
        try:
            year, image_breaking, wpilib_breaking = parse_wpilib_version(value)
        except ValueError as e:
            raise Exception(
                f'Invalid "wpilibVersion" "{value}": {e}'
            ) from e
        return f"{year}.{image_breaking}-{wpilib_breaking}"
    # Legacy keys: wpilibYear (2027 alpha5/alpha7) and frcYear (2027 alpha1 and earlier)
    for key in ("wpilibYear", "frcYear"):
        if key in vendordep_contents:
            return str(vendordep_contents[key])
    raise Exception(
        "Vendordep file does not contain a version. Please add a wpilibVersion, wpilibYear, or frcYear field to the vendordep file."
    )


def add_vendordep(vendordep_filename: Path) -> None:
    vendordep_contents = json.loads(vendordep_filename.read_bytes())
    bundle = get_bundle_name(vendordep_contents)

    metadata_filename = Path(f"{bundle}_metadata.json")
    metadata_contents = json.loads(metadata_filename.read_bytes())

    for metadata_lib in metadata_contents:
        if metadata_lib["uuid"] == vendordep_contents["uuid"]:
            break
    else:
        raise Exception(
            "This appears to be a new library that does not have metadata associated with it. Can not automatically update"
        )

    vendordep_destination = Path(f"{bundle}/{vendordep_filename.name}")
    shutil.copy(vendordep_filename, vendordep_destination)


def main():
    parser = argparse.ArgumentParser(
        "Generates one or more vendordep repository bundles for publication"
    )
    parser.add_argument("--vendordep_file", type=Path)
    args = parser.parse_args()

    add_vendordep(args.vendordep_file)


if __name__ == "__main__":
    main()
