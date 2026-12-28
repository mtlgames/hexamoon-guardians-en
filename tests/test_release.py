"""Disc order, player instructions and the QA scope check, without the dumps."""
from pathlib import Path
import subprocess
import sys
import zipfile

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import release


def test_release_has_only_patches_and_a_filled_guide(tmp_path, monkeypatch):
    guide = (release.ROOT / release.ZIP_README).read_text(encoding="utf-8")
    monkeypatch.setattr(release, "ROOT", tmp_path)
    path = tmp_path / release.ZIP_README
    path.parent.mkdir(parents=True)
    path.write_text(guide, encoding="utf-8")
    patches = []
    for n, (base, built) in enumerate(release.images(), 1):
        for name in (base, built):
            (tmp_path / name).parent.mkdir(exist_ok=True)
            (tmp_path / name).write_bytes(name.encode())
        patch = tmp_path / f"{release.GAME}_v1.2_Disc{n}.xdelta"
        patch.write_bytes(bytes([n]))
        patches.append(patch)
    out = tmp_path / "example.zip"
    release.make_zip(patches, out, "1.2")
    with zipfile.ZipFile(out) as archive:
        assert archive.namelist() == [p.name for p in patches] + ["README.md"]
        text = archive.read("README.md").decode()
        assert "{" not in text
        for n, (base, built) in enumerate(release.images(), 1):
            assert f'-s "{Path(base).name}" {patches[n-1].name} {Path(built).name}' in text
            assert f'FILE "{Path(built).name}" BINARY' in text
            for file in (base, built):
                _, crc, sha, md5 = release.sums(file)
                assert f"CRC32 {crc}, SHA-1 {sha}, MD5 {md5}" in text


@pytest.mark.parametrize("status, scenes", [(0, b"2000\ttext changed\n"), (1, b"")])
def test_release_stops_on_stale_scenes_or_scope_error(monkeypatch, status, scenes):
    def scope(cmd, **options):
        assert "scope" in cmd
        return subprocess.CompletedProcess(cmd, status, stdout=scenes)

    monkeypatch.setattr(subprocess, "run", scope)
    assert "re-tour" in release.tour("scripts")
