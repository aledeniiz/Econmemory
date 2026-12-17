"""Restaurar una instalación privada C20-UAX sin alterar los archivos congelados."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / ".econmemory-local"
PREFIX = "EconMemory_C20/"
INGESTA = {"acquire.py", "add_target_sources.py", "build.py", "ingest.py", "inventory_report.py"}
RUNTIME = {"app.py", "export.py", "web_server.py"}
EXTRAS = {
    "uax.py": "scripts/runtime/uax.py",
    "localizacion_es.py": "scripts/runtime/localizacion_es.py",
    "local_server.py": "scripts/runtime/local_server.py",
    "local_launcher.py": "scripts/runtime/local_launcher.py",
    "test_uax_live.py": "tests/test_uax_live.py",
    "FREEZE.json": "FREEZE.json",
}

def sha256(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def source_path(name):
    """Traduce la presentación del repo a las rutas originales del snapshot."""
    if name in INGESTA:
        return ROOT / "scripts" / "ingesta" / name
    if name in RUNTIME or name.startswith("web/"):
        return ROOT / "scripts" / "runtime" / name
    if name == "test_web_smoke.py":
        return ROOT / "tests" / name
    return ROOT / name

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archivo", type=Path, help="Paquete privado EconMemory_C20_UAX_Entrega.zip")
    args = parser.parse_args()
    if DEST.exists():
        raise SystemExit(f"Ya existe {DEST.name}. No se ha modificado la instalación ni su historial. Si necesitas restaurarla de nuevo, renombra esa carpeta primero.")
    manifest = json.loads((ROOT / "FREEZE.json").read_text(encoding="utf-8"))["files"]
    from_repo = from_zip = 0
    # Validar todo en staging antes de publicar el árbol de ejecución.
    with zipfile.ZipFile(args.archivo) as archive, tempfile.TemporaryDirectory(prefix=".econmemory-stage-", dir=ROOT) as tmp:
        stage = Path(tmp) / "runtime"
        stage.mkdir()
        for name, digest in manifest.items():
            dest = stage / name
            if not dest.resolve().is_relative_to(stage):
                raise SystemExit("Ruta no permitida: " + name)
            dest.parent.mkdir(parents=True, exist_ok=True)
            source = source_path(name)
            if source.is_file():
                shutil.copyfile(source, dest)
                from_repo += 1
            elif name.startswith(("data/", "baseline/")):
                with archive.open(PREFIX + name) as src, dest.open("wb") as out:
                    shutil.copyfileobj(src, out)
                from_zip += 1
            else:
                raise SystemExit("Falta código del repositorio: " + name)
            if sha256(dest) != digest:
                raise SystemExit("SHA-256 incorrecto: " + name)
        for dest, source in EXTRAS.items():
            shutil.copyfile(ROOT / source, stage / dest)
        shutil.copytree(ROOT / "local_web", stage / "local_web")
        # El test HTTP escribe su sesión en una carpeta temporal; el chat conserva el historial en el runtime.
        (stage / "results" / "c20").mkdir(parents=True, exist_ok=True)
        stage.rename(DEST)
    print(f"Snapshot C20 verificado: {len(manifest)} archivos ({from_repo} del repositorio, {from_zip} privados).")
    print(f"Instalacion preparada en {DEST.name}. En Windows, abre INICIAR_C21.cmd (actual) o INICIAR_C20_RESPALDO.cmd (respaldo).")

if __name__ == "__main__":
    main()
