"""Run with WSL Python beside the original TLUSTY solar synthesis."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory


ROOT = Path.home() / "tlusty"
OUT = Path(__file__).resolve().parent / "data/LAMOST_cache/joint-stress"
NODES = [(16000, 300), (18000, 250), (20000, 275), (22000, 300),
         (24000, 275), (26000, 300), (28000, 300), (30000, 350)]
ELEMENTS = {"He": [2], "metals": list(range(3, 31))}


def synthesize(task):
    (t, g), group, factor = task
    name = f"BG{t}g{g}v2"
    original = ROOT / "original-linelist-validation" / name
    with TemporaryDirectory() as temporary:
        work = Path(temporary)
        for item in ("atom_BS06", "atom_OS02", "data", "fort.19", "fort.8", "superlevels", f"{name}.nst"):
            (work / item).symlink_to(original / item)
        lines = (original / "fort.55").read_text().splitlines()
        if group != "solar":
            lines[1] = "1 0 0 1"
            elements = ELEMENTS[group]
            changes = "".join(f"{z} {-factor}\n" for z in elements)
            (work / "fort.56").write_text(f"{len(elements)}\n{changes}")
        (work / "fort.55").write_text("\n".join(lines) + "\n")
        with (original / f"{name}.5").open() as control:
            subprocess.run([ROOT / "tl208-s54/synspec/synspec.exe"], cwd=work, stdin=control,
                           stdout=subprocess.DEVNULL, check=True)
        output = work / "fort.7"
        same = output.read_bytes() == (original / f"{name}.spec").read_bytes()
        if same != (group == "solar"):
            raise ValueError(f"Unexpected comparison with archived solar output for {task}")
        shutil.copyfile(output, OUT / f"{t}_{g}_{group}_{factor}.spec")
        print(task, flush=True)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    variants = [("solar", 1), ("He", 0.5), ("He", 2), ("metals", 0.5), ("metals", 2)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(synthesize, [(node, group, factor) for node in NODES for group, factor in variants]))
