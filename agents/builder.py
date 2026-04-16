import anthropic
import json
import re
import tempfile
from pathlib import Path


DESIGN_SYSTEM_PROMPT = """You are a world-class UI/UX designer and frontend developer specializing in modern web design (2025-2026 trends).

Your design philosophy:
- **Clean, minimal, spacious** — generous whitespace, no clutter
- **Modern typography** — Inter/Geist font, large bold headings (text-5xl+), subtle gray body text
- **Subtle depth** — soft shadows (shadow-sm, shadow-md), rounded-2xl corners, glass-morphism where appropriate
- **Micro-interactions** — hover:scale-105, transition-all duration-300, hover:shadow-lg
- **Color palette** — One primary brand color + neutral grays. Use gradient accents sparingly (bg-gradient-to-r)
- **Card-based layouts** — Content in rounded cards with borders or soft shadows
- **Modern navigation** — Sticky nav, backdrop-blur-md bg-white/80, clean minimal links
- **Hero sections** — Large headings, subtle background patterns or gradients, clear CTA buttons
- **Bento grid layouts** — For feature sections, use asymmetric grid layouts (grid-cols-2, grid-cols-3)
- **Animated elements** — Fade-in on scroll feel, smooth hover transitions
- **Footer** — Multi-column, clean, with subtle separator
- **Dark/Light ready** — Use CSS variables approach
- **Mobile-first** — All layouts start mobile, scale up with sm:/md:/lg:/xl:

Design references: Linear.app, Vercel.com, Stripe.com, Cal.com — that level of polish.

Technical standards:
- Tailwind CSS v4 utility classes only — NO custom CSS files
- Next.js 14 App Router with TypeScript
- Proper semantic HTML (main, section, article, nav, header, footer)
- Image optimization with next/image where possible
- SEO: metadata export in layout/page, proper heading hierarchy
- Accessibility: proper aria labels, contrast ratios, keyboard navigation
- Performance: no heavy libraries, minimal JS, lazy loading
"""


class BuilderAgent:
    def __init__(self, site_data: dict, stack: str = "nextjs"):
        self.site_data = site_data
        self.stack = stack
        self.client = anthropic.Anthropic()
        self.project_path = None

    async def build(self) -> str:
        self.project_path = tempfile.mkdtemp(prefix="wp_rebuild_")

        pages_summary = json.dumps(
            [
                {
                    "path": p["path"],
                    "title": p["title"],
                    "h1": p.get("h1", ""),
                    "content_preview": p["content"]["text"][:800],
                    "images": p.get("images", [])[:5],
                }
                for p in self.site_data["pages"][:10]
            ],
            ensure_ascii=False,
            indent=2,
        )

        nav_items = json.dumps(
            self.site_data.get("navigation", []), ensure_ascii=False
        )

        language = self.site_data["site_info"].get("language", "en")
        is_rtl = language in ["ar", "he", "fa", "ur"]
        site_name = self.site_data["site_info"].get("site_name", "Website")

        prompt = f"""Rebuild this WordPress site as a modern {self.stack} project.

## Site Info:
- Name: {site_name}
- Original URL: {self.site_data['base_url']}
- Language: {language} {"(RTL — use dir='rtl' on html tag)" if is_rtl else ""}

## Pages to rebuild:
{pages_summary}

## Navigation structure:
{nav_items}

## Original SEO:
{json.dumps(self.site_data.get('seo', {}), ensure_ascii=False)}

## CRITICAL INSTRUCTIONS:

1. **Use the REAL content** from the old site — do NOT use placeholder text. Transfer all headings, paragraphs, and descriptions exactly.

2. **Design must look like a premium 2026 website:**
   - Hero section with large heading + subtle gradient or pattern background
   - Bento/card-based feature sections with icons or emojis
   - Testimonials or trust section if data is available
   - Clean CTA sections with rounded buttons and hover effects
   - Sticky transparent navbar with backdrop-blur
   - Multi-column footer with links and branding

3. **Every page must be complete** — no "coming soon" or empty sections

4. **Color scheme**: Extract the brand feeling from the site name and content. Use one primary color + neutrals.
   {"Use a right-to-left layout with Arabic/RTL-friendly fonts." if is_rtl else ""}

5. **Tailwind classes to use heavily:**
   - Spacing: py-20, px-6, gap-8, space-y-6
   - Typography: text-5xl font-bold tracking-tight, text-lg text-gray-600
   - Cards: rounded-2xl border bg-white p-8 shadow-sm hover:shadow-md transition-all
   - Buttons: rounded-xl px-8 py-3 font-medium hover:scale-105 transition-transform
   - Layout: max-w-7xl mx-auto, grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3
   - Nav: sticky top-0 z-50 backdrop-blur-md bg-white/80 border-b

6. **File structure** (Next.js App Router):
   - app/layout.tsx (root layout with nav + footer)
   - app/page.tsx (homepage)
   - app/[other-pages]/page.tsx
   - components/Navbar.tsx
   - components/Footer.tsx
   - components/Hero.tsx (reusable hero)
   - package.json (with next, react, react-dom, tailwindcss, @tailwindcss/postcss)
   - tsconfig.json
   - postcss.config.mjs (with @tailwindcss/postcss)
   - tailwind.config.ts (if needed)

7. **package.json must include these scripts:**
   ```
   "dev": "next dev",
   "build": "next build",
   "start": "next start"
   ```

Write EVERY file completely. Start each file with:
### FILE: path/to/file.ext
Then the full file content.

Do NOT abbreviate or use comments like "// rest of content here". Write production-ready code.
"""

        message = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=16000,
            system=DESIGN_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )

        response_text = message.content[0].text
        self._write_files(response_text)

        return self.project_path

    def _write_files(self, claude_response: str):
        file_pattern = r"### FILE: (.+?)\n(.*?)(?=### FILE:|$)"
        matches = re.findall(file_pattern, claude_response, re.DOTALL)

        for file_path, content in matches:
            file_path = file_path.strip()
            full_path = Path(self.project_path) / file_path
            full_path.parent.mkdir(parents=True, exist_ok=True)

            # Clean backticks
            content = re.sub(r"^```\w*\n?", "", content.strip())
            content = re.sub(r"\n?```$", "", content)

            full_path.write_text(content.strip(), encoding="utf-8")
            print(f"Created: {file_path}")

    async def fix(self, issues: list) -> str:
        issues_text = "\n".join([f"- {issue}" for issue in issues])

        files_context = ""
        for f in Path(self.project_path).rglob("*"):
            if f.is_file() and f.suffix in [".tsx", ".ts", ".js", ".json", ".css"]:
                try:
                    content = f.read_text(encoding="utf-8")
                    rel = f.relative_to(self.project_path)
                    files_context += f"\n### FILE: {rel}\n{content}\n"
                except Exception:
                    pass

        fix_prompt = f"""The project has these issues:

{issues_text}

Current files:
{files_context[:8000]}

Fix all issues while maintaining the modern design quality. Rewrite affected files:
### FILE: path/to/file.ext
"""
        message = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=8000,
            system=DESIGN_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": fix_prompt}],
        )

        self._write_files(message.content[0].text)
        return self.project_path
