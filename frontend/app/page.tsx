"use client";

import { useState, useEffect, useCallback } from "react";
import axios from "axios";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface Job {
  id: string;
  wordpress_url: string;
  status: string;
  progress: { step: string; percent: number; message: string };
  result_url: string | null;
  report: Record<string, unknown> | null;
  created_at: string;
}

const statusColors: Record<string, string> = {
  pending: "bg-yellow-100 text-yellow-800",
  analyzing: "bg-blue-100 text-blue-800",
  building: "bg-purple-100 text-purple-800",
  qa: "bg-orange-100 text-orange-800",
  deploying: "bg-indigo-100 text-indigo-800",
  completed: "bg-green-100 text-green-800",
  failed: "bg-red-100 text-red-800",
};

const statusLabels: Record<string, string> = {
  pending: "Pending",
  analyzing: "Analyzing",
  building: "Building",
  qa: "QA Check",
  deploying: "Deploying",
  completed: "Completed",
  failed: "Failed",
};

export default function Home() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [url, setUrl] = useState("");
  const [stack, setStack] = useState("nextjs");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const fetchJobs = useCallback(async () => {
    try {
      const { data } = await axios.get(`${API}/api/jobs/`);
      setJobs(data);
    } catch {
      // API not available yet
    }
  }, []);

  useEffect(() => {
    fetchJobs();
    const interval = setInterval(fetchJobs, 3000);
    return () => clearInterval(interval);
  }, [fetchJobs]);

  const submitJob = async () => {
    if (!url) return;
    setError("");
    setLoading(true);
    try {
      await axios.post(`${API}/api/jobs/`, {
        wordpress_url: url,
        output_stack: stack,
      });
      setUrl("");
      await fetchJobs();
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data
          ?.detail || "Failed to start job";
      setError(msg);
    }
    setLoading(false);
  };

  const hasActiveJobs = jobs.some((j) =>
    ["pending", "analyzing", "building", "qa", "deploying"].includes(j.status)
  );

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <nav className="bg-white border-b px-6 py-4">
        <div className="max-w-4xl mx-auto">
          <h1 className="text-xl font-bold text-gray-900">WP Rebuilder</h1>
          <p className="text-sm text-gray-500">
            Paste a WordPress URL and get a modern rebuilt site
          </p>
        </div>
      </nav>

      <main className="max-w-4xl mx-auto px-6 py-8">
        {/* URL Input */}
        <div className="bg-white rounded-xl border p-6 mb-8">
          <h2 className="font-medium text-gray-900 mb-4">Rebuild a site</h2>

          {error && (
            <div className="text-sm text-red-600 bg-red-50 rounded-lg px-3 py-2 mb-4">
              {error}
            </div>
          )}

          <div className="flex flex-col sm:flex-row gap-3">
            <input
              type="url"
              placeholder="https://old-wordpress-site.com"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && submitJob()}
              className="flex-1 border rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <select
              value={stack}
              onChange={(e) => setStack(e.target.value)}
              className="border rounded-lg px-3 py-2.5 text-sm focus:outline-none"
            >
              <option value="nextjs">Next.js</option>
              <option value="astro">Astro</option>
              <option value="html">Static HTML</option>
            </select>
            <button
              onClick={submitJob}
              disabled={loading || !url}
              className="bg-blue-600 text-white rounded-lg px-6 py-2.5 text-sm font-medium hover:bg-blue-700 disabled:opacity-50 whitespace-nowrap"
            >
              {loading ? "Starting..." : "Start Rebuild"}
            </button>
          </div>
        </div>

        {/* Active indicator */}
        {hasActiveJobs && (
          <div className="flex items-center gap-2 mb-4 text-sm text-blue-600">
            <span className="w-2 h-2 bg-blue-600 rounded-full animate-pulse" />
            Processing... auto-refreshing every 3s
          </div>
        )}

        {/* Jobs List */}
        <div className="space-y-4">
          {jobs.map((job) => (
            <div key={job.id} className="bg-white rounded-xl border p-5">
              <div className="flex items-start justify-between mb-3">
                <div>
                  <p className="text-sm font-medium text-gray-900">
                    {job.wordpress_url}
                  </p>
                  <p className="text-xs text-gray-400 mt-0.5">
                    {new Date(job.created_at).toLocaleString()}
                  </p>
                </div>
                <span
                  className={`text-xs font-medium px-2.5 py-1 rounded-full ${statusColors[job.status] || "bg-gray-100 text-gray-800"}`}
                >
                  {statusLabels[job.status] || job.status}
                </span>
              </div>

              {/* Progress Bar */}
              {["analyzing", "building", "qa", "deploying"].includes(
                job.status
              ) && (
                <div className="mb-3">
                  <div className="flex justify-between text-xs text-gray-500 mb-1">
                    <span>{job.progress?.message}</span>
                    <span>{job.progress?.percent}%</span>
                  </div>
                  <div className="w-full bg-gray-100 rounded-full h-1.5">
                    <div
                      className="bg-blue-600 h-1.5 rounded-full transition-all duration-500"
                      style={{ width: `${job.progress?.percent || 0}%` }}
                    />
                  </div>
                </div>
              )}

              {/* Result Link */}
              {job.status === "completed" && job.result_url && (
                <a
                  href={job.result_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-sm text-blue-600 hover:underline"
                >
                  View rebuilt site &rarr;
                </a>
              )}

              {/* Error */}
              {job.status === "failed" && (
                <p className="text-sm text-red-600">
                  {job.progress?.message || "An error occurred"}
                </p>
              )}
            </div>
          ))}

          {jobs.length === 0 && (
            <p className="text-center text-gray-400 text-sm py-12">
              No rebuilds yet. Enter a WordPress URL above to start.
            </p>
          )}
        </div>
      </main>
    </div>
  );
}
