"""Run the docket HTTP server."""

from __future__ import annotations

import os
from pathlib import Path

from app import server, store

REPO_ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    port = int(os.environ.get("PORT", "7413"))
    host = os.environ.get("HOST", "0.0.0.0")
    db_path = Path(os.environ.get("DOCKET_DB", REPO_ROOT / "data" / "docket.db")).expanduser()
    dev_root = Path(os.environ.get("DOCKET_DEV_ROOT", "~/dev")).expanduser()
    static_dir = Path(__file__).resolve().parent / "static"

    store.init_db(db_path)
    srv = server.make_server(
        host,
        port,
        db_path=db_path,
        dev_root=dev_root,
        static_dir=static_dir,
    )
    print(
        f"docket listening on http://{host}:{srv.server_address[1]}"
        f" db={db_path} dev_root={dev_root}",
        flush=True,
    )
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
