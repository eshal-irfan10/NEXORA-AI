import json
import re
import uuid
from pathlib import Path

UPLOAD_ROOT = Path("./data/uploads")
META_FILE = "meta.json"
MAX_BYTES = 5 * 1024 * 1024


def _safe_name(name: str) -> str:
    base = Path(name).name
    return re.sub(r"[^\w.\-]", "_", base)[:80] or "dataset.csv"


def user_dir(user_id: str) -> Path:
    path = UPLOAD_ROOT / user_id
    path.mkdir(parents=True, exist_ok=True)
    return path


def _meta_path(user_id: str) -> Path:
    return user_dir(user_id) / META_FILE


def _load_meta(user_id: str) -> dict:
    path = _meta_path(user_id)
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _save_meta(user_id: str, meta: dict) -> None:
    _meta_path(user_id).write_text(json.dumps(meta, indent=2), encoding="utf-8")


def save_dataset(user_id: str, filename: str, content: bytes) -> dict:
    if len(content) > MAX_BYTES:
        raise ValueError("File too large. Maximum size is 5 MB.")
    if not filename.lower().endswith(".csv"):
        raise ValueError("Only CSV files are supported.")

    dataset_id = uuid.uuid4().hex[:12]
    stored_name = f"{dataset_id}_{_safe_name(filename)}"
    file_path = user_dir(user_id) / stored_name
    file_path.write_bytes(content)

    meta = _load_meta(user_id)
    meta[dataset_id] = {
        "id": dataset_id,
        "filename": _safe_name(filename),
        "stored_name": stored_name,
    }
    _save_meta(user_id, meta)
    return meta[dataset_id]


def get_dataset_path(user_id: str, dataset_id: str) -> Path:
    meta = _load_meta(user_id).get(dataset_id)
    if not meta:
        raise FileNotFoundError("Dataset not found.")
    path = user_dir(user_id) / meta["stored_name"]
    if not path.exists():
        raise FileNotFoundError("Dataset file missing.")
    return path


def list_datasets(user_id: str) -> list[dict]:
    meta = _load_meta(user_id)
    return list(meta.values())


def delete_dataset(user_id: str, dataset_id: str) -> None:
    meta = _load_meta(user_id)
    entry = meta.pop(dataset_id, None)
    if not entry:
        raise FileNotFoundError("Dataset not found.")
    path = user_dir(user_id) / entry["stored_name"]
    if path.exists():
        path.unlink()
    _save_meta(user_id, meta)
