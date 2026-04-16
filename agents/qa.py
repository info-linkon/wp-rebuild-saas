import json
from pathlib import Path


class QAAgent:
    def __init__(self, project_path: str):
        self.project_path = Path(project_path)

    async def check(self) -> dict:
        all_issues = []

        checks = [
            self._check_package_json(),
            self._check_required_files(),
            self._check_no_placeholder_content(),
            self._check_responsive_classes(),
            self._check_seo_tags(),
        ]

        for check_name, issues in checks:
            all_issues.extend([f"[{check_name}] {i}" for i in issues])

        passed = len(all_issues) == 0
        score = max(0, 100 - len(all_issues) * 10)

        return {
            "passed": passed,
            "issues": all_issues,
            "score": score,
            "checks": {
                "structure": self._status(all_issues, "structure"),
                "content": self._status(all_issues, "content"),
                "seo": self._status(all_issues, "seo"),
                "responsive": self._status(all_issues, "responsive"),
            },
        }

    def _status(self, issues: list, tag: str) -> str:
        return "fail" if any(f"[{tag}]" in i for i in issues) else "pass"

    def _check_package_json(self) -> tuple[str, list]:
        path = self.project_path / "package.json"
        issues = []
        if not path.exists():
            issues.append("package.json is missing")
        else:
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                if "build" not in data.get("scripts", {}):
                    issues.append("No build script in package.json")
                if not data.get("dependencies"):
                    issues.append("No dependencies in package.json")
            except json.JSONDecodeError:
                issues.append("package.json is not valid JSON")
        return "structure", issues

    def _check_required_files(self) -> tuple[str, list]:
        issues = []
        # Check for at least some page/component files
        tsx_files = list(self.project_path.rglob("*.tsx"))
        ts_files = list(self.project_path.rglob("*.ts"))
        jsx_files = list(self.project_path.rglob("*.jsx"))
        js_files = list(self.project_path.rglob("*.js"))

        total = len(tsx_files) + len(ts_files) + len(jsx_files) + len(js_files)
        if total < 3:
            issues.append(f"Only {total} source files found — expected more")
        return "structure", issues

    def _check_no_placeholder_content(self) -> tuple[str, list]:
        issues = []
        placeholders = ["Lorem ipsum", "YOUR_CONTENT", "PLACEHOLDER", "TODO:", "FIXME:"]

        for ext in ["*.tsx", "*.ts", "*.jsx", "*.js"]:
            for f in self.project_path.rglob(ext):
                try:
                    content = f.read_text(encoding="utf-8")
                    for p in placeholders:
                        if p in content:
                            issues.append(
                                f"Placeholder content in {f.name}: '{p}'"
                            )
                except Exception:
                    pass
        return "content", issues

    def _check_responsive_classes(self) -> tuple[str, list]:
        issues = []
        has_responsive = False

        for ext in ["*.tsx", "*.jsx", "*.css"]:
            for f in self.project_path.rglob(ext):
                try:
                    content = f.read_text(encoding="utf-8")
                    if any(
                        cls in content for cls in ["md:", "lg:", "sm:", "xl:", "@media"]
                    ):
                        has_responsive = True
                        break
                except Exception:
                    pass
            if has_responsive:
                break

        if not has_responsive:
            issues.append("No responsive breakpoint classes found (Tailwind md:/lg:/sm: or @media)")
        return "responsive", issues

    def _check_seo_tags(self) -> tuple[str, list]:
        issues = []
        has_meta = False

        for ext in ["*.tsx", "*.jsx", "*.ts", "*.js"]:
            for f in self.project_path.rglob(ext):
                try:
                    content = f.read_text(encoding="utf-8")
                    if "metadata" in content or "Head" in content or "<title" in content:
                        has_meta = True
                        break
                except Exception:
                    pass
            if has_meta:
                break

        if not has_meta:
            issues.append("No SEO meta tags found in any page")
        return "seo", issues
