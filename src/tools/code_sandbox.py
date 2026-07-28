import docker
from src.config import get_settings


def run_code(code: str, timeout: int | None = None) -> dict:
    s = get_settings()
    timeout = timeout or s.sandbox_timeout
    client = docker.from_env()
    try:
        container = client.containers.run(
            "chatbot-sandbox:latest",
            [code],
            network_mode="none",
            mem_limit=s.sandbox_memory,
            detach=True,
        )
        try:
            container.wait(timeout=timeout)
            logs = container.logs(stdout=True, stderr=True).decode()
            return {"ok": True, "output": logs, "error": ""}
        except Exception:
            container.kill()
            return {"ok": False, "output": "", "error": "timeout"}
        finally:
            container.remove(force=True)
    except Exception as e:
        return {"ok": False, "output": "", "error": f"docker error: {e}"}
