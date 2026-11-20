"""
Download and prepare the EPA source data used by this project.

Run from the repository root:
    python src/download_data.py

The script downloads the original EPA ZIP archives, validates them, extracts
the complete PurpleAir archives into their expected dataset folders, extracts
the AQS monitor listing, and keeps the annual AQS daily files as ZIP archives.

Only Python's standard library is required.
"""

from pathlib import Path, PurePosixPath
from urllib.request import Request, urlopen
from zipfile import BadZipFile, ZipFile, is_zipfile
import shutil


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
DOWNLOAD_DIR = RAW_DIR / "downloads"
USER_AGENT = "low-cost-pm25-calibration/1.0"


DATASETS = {
    "24hr_collocation": {
        "url": (
            "https://pasteur.epa.gov/uploads/10.23719/"
            "1522388/Data_DevelopmentUSPAcorrection_210408.zip"
        ),
        "archive": "Data_DevelopmentUSPAcorrection_210408.zip",
        "destination": RAW_DIR / "24hr_collocation",
        "required_files": ["Full24hrdataset.csv"],
        "extract_all": True,
    },
    "hourly_smoke": {
        "url": (
            "https://pasteur.epa.gov/uploads/10.23719/"
            "1528138/Dataset_PurpleAirSmoke_Barkjohn_3_15_23.zip"
        ),
        "archive": "Dataset_PurpleAirSmoke_Barkjohn_3_15_23.zip",
        "destination": RAW_DIR / "hourly_smoke",
        "required_files": [
            "Finaldataset_correcteddatasetwholding_10_26_22.csv"
        ],
        "extract_all": True,
    },
    "aqs_monitors": {
        "url": "https://aqs.epa.gov/aqsweb/airdata/aqs_monitors.zip",
        "archive": "aqs_monitors.zip",
        "destination": RAW_DIR,
        "required_files": ["aqs_monitors.csv"],
        "extract_all": False,
    },
}


DAILY_AQS_FILES = {
    year: {
        "url": (
            "https://aqs.epa.gov/aqsweb/airdata/"
            f"daily_88101_{year}.zip"
        ),
        "archive": f"daily_88101_{year}.zip",
        "required_member": f"daily_88101_{year}.csv",
    }
    for year in (2018, 2019, 2020)
}


def is_valid_zip(path: Path) -> bool:
    """Return True when path is a readable ZIP with no corrupt members."""
    if not path.is_file() or not is_zipfile(path):
        return False

    try:
        with ZipFile(path) as archive:
            return archive.testzip() is None
    except (BadZipFile, OSError):
        return False


def download_file(url: str, destination: Path) -> None:
    """Download a ZIP safely, replacing incomplete or invalid downloads."""
    destination.parent.mkdir(parents=True, exist_ok=True)

    if destination.exists():
        if destination.stat().st_size > 0 and is_valid_zip(destination):
            print(f"Already downloaded and validated: {destination.name}")
            return

        print(f"Existing archive is invalid; downloading again: {destination.name}")
        destination.unlink(missing_ok=True)

    temporary_path = destination.with_name(destination.name + ".part")
    request = Request(url, headers={"User-Agent": USER_AGENT})

    try:
        print(f"Downloading: {destination.name}")

        with urlopen(request, timeout=180) as response:
            with temporary_path.open("wb") as output:
                shutil.copyfileobj(response, output)

        if not is_valid_zip(temporary_path):
            raise ValueError(
                f"Downloaded file is not a valid, complete ZIP archive: "
                f"{destination.name}"
            )

        temporary_path.replace(destination)
        print(f"Downloaded and validated: {destination.name}")

    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise


def common_top_level_folder(names: list[str]) -> str | None:
    """
    Return a common enclosing folder when every archive member is inside it.
    This removes the extra wrapper folder seen in the EPA collocation ZIP.
    """
    file_paths = [
        PurePosixPath(name)
        for name in names
        if name and not name.endswith("/")
    ]

    if not file_paths or any(len(path.parts) < 2 for path in file_paths):
        return None

    first_parts = {path.parts[0] for path in file_paths}
    if len(first_parts) != 1:
        return None

    candidate = next(iter(first_parts))
    if not all(path.parts[0] == candidate for path in file_paths):
        return None

    return candidate


def safe_extract_all_flattened(
    archive_path: Path,
    destination_dir: Path,
) -> None:
    """
    Extract all archive files, stripping one common outer folder if present.
    Any folders inside that outer folder are preserved.
    """
    destination_dir.mkdir(parents=True, exist_ok=True)
    destination_root = destination_dir.resolve()

    with ZipFile(archive_path) as archive:
        bad_member = archive.testzip()
        if bad_member is not None:
            raise ValueError(
                f"Corrupt member in {archive_path.name}: {bad_member}"
            )

        strip_root = common_top_level_folder(archive.namelist())
        if strip_root:
            print(f"Removing enclosing ZIP folder during extraction: {strip_root}/")

        for member in archive.infolist():
            original = PurePosixPath(member.filename)

            if strip_root:
                if not original.parts or original.parts[0] != strip_root:
                    relative = original
                else:
                    remaining = original.parts[1:]
                    if not remaining:
                        continue
                    relative = PurePosixPath(*remaining)
            else:
                relative = original

            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError(
                    f"Unsafe path in {archive_path.name}: {member.filename}"
                )

            target_path = (destination_dir / Path(*relative.parts)).resolve()

            if (
                target_path != destination_root
                and destination_root not in target_path.parents
            ):
                raise ValueError(
                    f"Unsafe extraction path in {archive_path.name}: "
                    f"{member.filename}"
                )

            if member.is_dir() or member.filename.endswith("/"):
                target_path.mkdir(parents=True, exist_ok=True)
                continue

            target_path.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(member) as source, target_path.open("wb") as output:
                shutil.copyfileobj(source, output)


def extract_named_csv(
    archive_path: Path,
    destination_dir: Path,
    expected_filename: str,
) -> Path:
    """Extract one named CSV from an archive directly into destination_dir."""
    destination_dir.mkdir(parents=True, exist_ok=True)
    destination_path = destination_dir / expected_filename

    with ZipFile(archive_path) as archive:
        bad_member = archive.testzip()
        if bad_member is not None:
            raise ValueError(
                f"Corrupt member in {archive_path.name}: {bad_member}"
            )

        matches = [
            name for name in archive.namelist()
            if PurePosixPath(name).name == expected_filename
            and not name.endswith("/")
        ]

        if len(matches) != 1:
            raise FileNotFoundError(
                f"Expected exactly one {expected_filename} in "
                f"{archive_path.name}; found {len(matches)} matches."
            )

        with archive.open(matches[0]) as source:
            with destination_path.open("wb") as output:
                shutil.copyfileobj(source, output)

    if not destination_path.is_file() or destination_path.stat().st_size == 0:
        raise ValueError(f"Extraction failed: {destination_path}")

    return destination_path


def prepare_archive_dataset(name: str, config: dict) -> None:
    """Download and prepare one source dataset archive."""
    archive_path = DOWNLOAD_DIR / config["archive"]
    destination_dir = config["destination"]
    required_paths = [
        destination_dir / filename
        for filename in config["required_files"]
    ]

    download_file(config["url"], archive_path)

    if all(path.is_file() and path.stat().st_size > 0 for path in required_paths):
        print(f"Already prepared: {name}")
        return

    if config["extract_all"]:
        print(f"Extracting all archive contents into: {destination_dir}")
        safe_extract_all_flattened(archive_path, destination_dir)

        # Ensure the notebook's main CSV is at the documented dataset-folder
        # level, even if the source archive has an additional internal folder.
        for filename, required_path in zip(config["required_files"], required_paths):
            if required_path.is_file() and required_path.stat().st_size > 0:
                continue

            matches = [
                path for path in destination_dir.rglob(filename)
                if path.is_file() and path.stat().st_size > 0
            ]
            if len(matches) == 1:
                required_path.parent.mkdir(parents=True, exist_ok=True)
                if matches[0] != required_path:
                    shutil.copy2(matches[0], required_path)

    else:
        for filename in config["required_files"]:
            print(f"Extracting required file: {filename}")
            extract_named_csv(archive_path, destination_dir, filename)

    missing = [
        path for path in required_paths
        if not path.is_file() or path.stat().st_size == 0
    ]

    if missing:
        missing_names = ", ".join(str(path) for path in missing)
        raise FileNotFoundError(
            f"Required extracted file(s) are missing or empty: {missing_names}"
        )

    print(f"Prepared: {name}")


def prepare_daily_aqs_archives() -> None:
    """Download and validate annual AQS daily PM2.5 ZIP files."""
    for year, config in DAILY_AQS_FILES.items():
        archive_path = RAW_DIR / config["archive"]
        download_file(config["url"], archive_path)

        with ZipFile(archive_path) as archive:
            members = [
                name for name in archive.namelist()
                if PurePosixPath(name).name == config["required_member"]
            ]

        if len(members) != 1:
            raise FileNotFoundError(
                f"Expected {config['required_member']} inside "
                f"{archive_path.name}; found {len(members)} matches."
            )

        print(f"Validated AQS daily archive: {archive_path.name}")


def main() -> None:
    print("Preparing EPA datasets for the PM2.5 calibration project.\n")
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

    for name, config in DATASETS.items():
        prepare_archive_dataset(name, config)
        print()

    prepare_daily_aqs_archives()

    print("\nAll required source datasets are available.")
    print(f"Raw data directory: {RAW_DIR}")
    print(f"Downloaded source archives: {DOWNLOAD_DIR}")


if __name__ == "__main__":
    main()
