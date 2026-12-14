"""Fetch the exact public dataset files used for the two experiments."""
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

FILES = {
    "cnews/cnews.train.txt": "7e8710f786b03f8e7cad7230141446a405757f335d91c2ed64187cfaf30c6330",
    "cnews/cnews.val.txt": "5fe95ea140023c6f5b729adad3e83498a3489c32e61cd7776bb15b20d443025b",
    "cnews/cnews.test.txt": "50eca8f454908c842da883d34e5953df6203685dffe1f3fbfad1d22687d2aad3",
    "cnewsum/dev.parquet": "c53c1ff543bba03c66cc6105ccdab81b9fe0493227e34383a8f71fc3e5b38052",
    "cnewsum/test.parquet": "129ed8258ec8d35d83bc579d4f6331722c370f8f9d26cfd848c6673bd052b05b",
}


def prepare(name, expected):
    path = Path("data/raw") / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".txt":
        remote = f"spiritx2023/ThuCnews/resolve/main/{path.name}"
    else:
        remote = f"ethanhao2077/cnewsum-processed/resolve/main/data/{path.stem}-00000-of-00001.parquet"
    temp = path.with_suffix(path.suffix + ".part")
    digest = sha256()
    if path.exists():
        with path.open("rb") as source:
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(chunk)
    else:
        with urlopen(f"https://huggingface.co/datasets/{remote}", timeout=90) as source, temp.open("wb") as dest:
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                dest.write(chunk)
                digest.update(chunk)
    if digest.hexdigest() != expected:
        raise ValueError(f"{path} SHA-256 不匹配，请检查数据版本")
    if not path.exists():
        temp.replace(path)
    print("OK", path)


if __name__ == "__main__":
    for name, expected in FILES.items():
        prepare(name, expected)
