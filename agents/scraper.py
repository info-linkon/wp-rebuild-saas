import httpx
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse


class ScraperAgent:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")
        self.visited = set()
        self.pages = []

    async def extract(self) -> dict:
        async with httpx.AsyncClient(
            timeout=30, follow_redirects=True, headers={"User-Agent": "WPRebuilder/1.0"}
        ) as client:
            await self._crawl(client, self.base_url)
            site_info = await self._extract_site_info(client)

        return {
            "base_url": self.base_url,
            "pages": self.pages,
            "site_info": site_info,
            "navigation": self._extract_navigation(),
            "seo": self._extract_global_seo(),
            "design": self._extract_design_tokens(),
        }

    async def _crawl(self, client: httpx.AsyncClient, url: str, depth: int = 0):
        if depth > 3 or url in self.visited or len(self.pages) > 50:
            return

        self.visited.add(url)

        try:
            response = await client.get(url)
            if response.status_code != 200:
                return

            soup = BeautifulSoup(response.text, "html.parser")

            page_data = {
                "url": url,
                "path": urlparse(url).path or "/",
                "title": self._get_text(soup.find("title")),
                "meta_description": self._get_meta(soup, "description"),
                "h1": self._get_text(soup.find("h1")),
                "content": self._extract_content(soup),
                "images": self._extract_images(soup, url),
                "is_home": url.rstrip("/") == self.base_url.rstrip("/"),
            }

            self.pages.append(page_data)

            if depth < 2:
                for link in soup.find_all("a", href=True):
                    full_url = urljoin(self.base_url, link["href"]).split("#")[0].split("?")[0]
                    if (
                        full_url.startswith(self.base_url)
                        and full_url not in self.visited
                        and not any(
                            ext in full_url
                            for ext in [".pdf", ".jpg", ".png", ".gif", ".zip"]
                        )
                    ):
                        await self._crawl(client, full_url, depth + 1)

        except Exception as e:
            print(f"Error crawling {url}: {e}")

    async def _extract_site_info(self, client: httpx.AsyncClient) -> dict:
        try:
            response = await client.get(self.base_url)
            soup = BeautifulSoup(response.text, "html.parser")
            html_tag = soup.find("html")
            return {
                "site_name": self._get_meta(soup, "og:site_name")
                or self._get_text(soup.find("title")),
                "language": html_tag.get("lang", "en") if html_tag else "en",
                "has_blog": any(
                    "/blog" in p["url"] or "/news" in p["url"] for p in self.pages
                ),
                "has_contact": any("/contact" in p["url"] for p in self.pages),
                "wp_theme": self._detect_wp_theme(soup),
            }
        except Exception:
            return {}

    def _extract_content(self, soup: BeautifulSoup) -> dict:
        for tag in soup.find_all(["script", "style", "nav", "header", "footer", "aside"]):
            tag.decompose()

        main = (
            soup.find("main")
            or soup.find("article")
            or soup.find(id="content")
            or soup.find(class_="content")
            or soup.find("body")
        )

        if main:
            return {
                "html": str(main)[:5000],
                "text": main.get_text(separator="\n", strip=True)[:3000],
            }
        return {"html": "", "text": ""}

    def _extract_images(self, soup: BeautifulSoup, base_url: str) -> list:
        images = []
        for img in soup.find_all("img", src=True)[:20]:
            src = urljoin(base_url, img["src"])
            classes = " ".join(img.get("class", []))
            images.append(
                {
                    "src": src,
                    "alt": img.get("alt", ""),
                    "is_hero": "hero" in classes or "banner" in classes,
                }
            )
        return images

    def _extract_navigation(self) -> list:
        seen_paths = set()
        nav_items = []
        for page in self.pages:
            if page["path"] not in seen_paths:
                seen_paths.add(page["path"])
                nav_items.append({"title": page["title"], "path": page["path"]})
        return nav_items[:10]

    def _extract_global_seo(self) -> dict:
        home = next((p for p in self.pages if p["is_home"]), None)
        if not home:
            return {}
        return {
            "title": home.get("title", ""),
            "description": home.get("meta_description", ""),
            "h1": home.get("h1", ""),
        }

    def _extract_design_tokens(self) -> dict:
        return {
            "font_family": "Inter, sans-serif",
            "primary_color": "#0066cc",
            "needs_rtl": False,
        }

    def _detect_wp_theme(self, soup: BeautifulSoup) -> str:
        for link in soup.find_all("link", href=True):
            href = link["href"]
            if "/themes/" in href:
                parts = href.split("/themes/")
                if len(parts) > 1:
                    return parts[1].split("/")[0]
        return "unknown"

    def _get_text(self, tag) -> str:
        return tag.get_text(strip=True) if tag else ""

    def _get_meta(self, soup: BeautifulSoup, name: str) -> str:
        tag = soup.find("meta", {"name": name}) or soup.find(
            "meta", {"property": name}
        )
        return tag.get("content", "") if tag else ""
