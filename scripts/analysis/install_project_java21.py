"""Install the Open Berlin-required Java 21 under the central project runtime."""

import argparse
import json
import shutil
import subprocess
import tarfile
import urllib.request
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime-root", type=Path, required=True)
    args = parser.parse_args()
    api = ("https://api.azul.com/metadata/v1/zulu/packages/?java_version=21&os=linux&arch=x86&hw_bitness=64"
           "&archive_type=tar.gz&java_package_type=jdk&javafx_bundled=false&release_status=ga"
           "&availability_types=CA&latest=true&page_size=100")
    request = urllib.request.Request(api, headers={"Accept": "application/json", "User-Agent": "Nature-Emissions-runtime-setup"})
    with urllib.request.urlopen(request, timeout=60) as response:
        package = next(p for p in json.load(response) if "-ca-jdk" in p["name"] and p["name"].endswith("-linux_x64.tar.gz"))
    target = args.runtime_root / "java21"
    args.runtime_root.mkdir(parents=True, exist_ok=True)
    archive = args.runtime_root / package["name"]
    if not archive.exists():
        print("Downloading", package["name"], flush=True)
        partial = archive.with_suffix(archive.suffix+".part")
        with urllib.request.urlopen(package["download_url"], timeout=120) as source, partial.open("wb") as dest:
            shutil.copyfileobj(source, dest)
        partial.rename(archive)
    target.mkdir(exist_ok=True)
    with tarfile.open(archive) as source:
        top = source.getmembers()[0].name.split("/")[0]
        source.extractall(target, filter="data")
    home = target / top
    result = subprocess.run([str(home / "bin/java"), "-version"], capture_output=True, text=True, check=True)
    record = {"release": package["name"], "source": package["download_url"], "api": api,
              "java_home": str(home), "version_output": result.stdout+result.stderr,
              "purpose": "Open Berlin pom requires maven.compiler.release=21."}
    (target / "runtime_installation.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps(record), flush=True)


if __name__ == "__main__":
    main()
