"""Project only the approved columns of a verified UCI archive in memory."""

import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

from study import COLUMNS, DATA, validate

# Cortez (2008) · UCI dataset 320 · https://doi.org/10.24432/C5TG7T · CC BY 4.0.
OUTER = "82ae9d66437b9808df42e8c89d2bb179c46e9cfbcf06f38abc1d20b3b747e177"
INNER = "4f671ae4598c20bb4e64de0f65931c98a609a52e383604e2601bd8f7e3822427"
ORIGINAL = "a7594a11d7771c0efe1a740824e0e833da9c4cad07c39a9766a874575563fb3f"
PROJECTED = "1e4fea6efb7589b589c36b6cdfcf9a25f8d1da64a2ae8a16815b04759904da8a"


def verified(payload, digest):
    if sha256(payload).hexdigest() != digest:
        raise ValueError("Source digest changed. Review the new source before using it.")
    return payload


def project(archive_path):
    payload = verified(Path(archive_path).read_bytes(), OUTER)
    with ZipFile(BytesIO(payload)) as outer:
        inner_bytes = verified(outer.read("student.zip"), INNER)
    with ZipFile(BytesIO(inner_bytes)) as inner:
        raw = verified(inner.read("student-por.csv"), ORIGINAL)
    frame = pd.read_csv(BytesIO(raw), sep=";", usecols=COLUMNS)
    chosen = validate(frame[COLUMNS])
    return verified(chosen.to_csv(index=False, lineterminator="\n").encode("utf-8"), PROJECTED)


def extract(archive_path, destination=DATA):
    data = project(archive_path)
    target = Path(destination)
    if target.exists():
        if target.read_bytes() != data:
            raise FileExistsError("Destination differs. Choose a new output path.")
        return
    with target.open("xb") as f:
        f.write(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", help="Outer archive downloaded from UCI dataset 320")
    parser.add_argument("--out", type=Path, default=DATA)
    args = parser.parse_args()
    extract(args.archive, args.out)
    print(f"Verified {args.out.name} against the UCI archive.")
