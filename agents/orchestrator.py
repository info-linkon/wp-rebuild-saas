from agents.scraper import ScraperAgent
from agents.builder import BuilderAgent
from agents.qa import QAAgent
from agents.deployer import DeployerAgent


class OrchestratorAgent:
    def __init__(self, job_id: str, wordpress_url: str, output_stack: str):
        self.job_id = job_id
        self.wordpress_url = wordpress_url
        self.output_stack = output_stack
        self.progress_callback = None

    async def run(self, on_progress=None):
        self.progress_callback = on_progress

        try:
            # Step 1: Scrape the old site
            await self._update_progress("analyzing", 10, "Analyzing the old site...")
            scraper = ScraperAgent(self.wordpress_url)
            site_data = await scraper.extract()

            if not site_data.get("pages"):
                raise Exception("Could not extract any pages from the provided URL")

            # Step 2: Build with Claude
            await self._update_progress("building", 30, "Building the new site...")
            builder = BuilderAgent(site_data, self.output_stack)
            project_path = await builder.build()

            # Step 3: QA check
            await self._update_progress("qa", 70, "Running quality checks...")
            qa = QAAgent(project_path)
            qa_report = await qa.check()

            if not qa_report["passed"] and qa_report["score"] < 60:
                await self._update_progress("building", 75, "Fixing issues...")
                project_path = await builder.fix(qa_report["issues"])
                # Re-check after fix
                qa = QAAgent(project_path)
                qa_report = await qa.check()

            # Step 4: Deploy
            await self._update_progress("deploying", 85, "Deploying...")
            deployer = DeployerAgent(project_path)
            result_url = await deployer.deploy()

            await self._update_progress("completed", 100, "Done!")

            return {
                "success": True,
                "result_url": result_url,
                "report": qa_report,
                "site_data": {
                    "pages_count": len(site_data.get("pages", [])),
                    "has_seo": bool(site_data.get("seo")),
                    "stack": self.output_stack,
                },
            }

        except Exception as e:
            await self._update_progress("failed", 0, f"Error: {str(e)}")
            raise

    async def _update_progress(self, step: str, percent: int, message: str):
        if self.progress_callback:
            await self.progress_callback(
                {"step": step, "percent": percent, "message": message}
            )
