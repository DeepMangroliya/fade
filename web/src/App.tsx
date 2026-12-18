// The shell: a left rail switches between the student tutor, the instructor studio, the advisor and live tests.

import { useState } from "react";
import { AdvisorPage } from "./advisor/AdvisorPage";
import { LiveTestsPage } from "./livetests/LiveTestsPage";
import { StudioPage } from "./studio/StudioPage";
import { TutorPage } from "./tutor/TutorPage";

const PAGES = [
  { id: "tutor", label: "Tutor", icon: "💬", who: "Student · Sam Rivera" },
  { id: "studio", label: "Studio", icon: "🧑‍🏫", who: "Instructor · Prof. Lee" },
  { id: "advisor", label: "Advisor", icon: "📈", who: "Advisor · Kim Osei" },
  { id: "tests", label: "Live tests", icon: "✓", who: "End-to-end checks" },
] as const;
type PageId = (typeof PAGES)[number]["id"];

export function App() {
  const [page, setPage] = useState<PageId>("tutor");
  const current = PAGES.find((p) => p.id === page)!;
  return (
    <div className="shell">
      <nav className="rail">
        <div className="brand" title="Scaffold">S</div>
        {PAGES.map((p) => (
          <button key={p.id} className={`rail-item ${p.id === page ? "active" : ""}`} onClick={() => setPage(p.id)} data-testid={`nav-${p.id}`}>
            <span className="rail-icon">{p.icon}</span><span>{p.label}</span>
          </button>
        ))}
      </nav>
      <main className="main">
        <div className="topbar"><b>Scaffold</b><span className="muted">· {current.who}</span></div>
        <div className="page">
          {page === "tutor" && <TutorPage />}
          {page === "studio" && <StudioPage />}
          {page === "advisor" && <AdvisorPage />}
          {page === "tests" && <LiveTestsPage />}
        </div>
      </main>
    </div>
  );
}
