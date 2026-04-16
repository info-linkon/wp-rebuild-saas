import httpx
import os
from pathlib import Path


class DeployerAgent:
    def __init__(self, project_path: str):
        self.project_path = project_path
        self.vercel_token = os.environ.get("VERCEL_TOKEN", "")

    async def deploy(self) -> str:
        if not self.vercel_token:
            return f"http://localhost:3000/preview/{Path(self.project_path).name}"

        try:
            return await self._deploy_to_vercel()
        except Exception as e:
            print(f"Vercel deploy failed: {e}")
            return f"http://localhost:3000/preview/{Path(self.project_path).name}"

    async def _deploy_to_vercel(self) -> str:
        files = self._collect_files()

        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(
                "https://api.vercel.com/v13/deployments",
                headers={
                    "Authorization": f"Bearer {self.vercel_token}",
                    "Content-Type": "application/json",
                },
                json={
                    "name": f"wp-rebuild-{Path(self.project_path).name[:8]}",
                    "files": files,
                    "projectSettings": {"framework": "nextjs"},
                },
            )

            if response.status_code in [200, 201]:
                data = response.json()
                return f"https://{data.get('url', 'preview.vercel.app')}"
            else:
                raise Exception(f"Vercel error {response.status_code}: {response.text[:200]}")

    def _collect_files(self) -> list:
        files = []
        base = Path(self.project_path)
        ignored = {".git", "node_modules", ".next", "dist", "__pycache__", ".cache"}

        for file_path in base.rglob("*"):
            if not file_path.is_file():
                continue
            if any(part in ignored for part in file_path.parts):
                continue
            try:
                relative = str(file_path.relative_to(base)).replace("\\", "/")
                content = file_path.read_text(encoding="utf-8")
                files.append({"file": relative, "data": content})
            except Exception:
                pass

        return files[:200]
