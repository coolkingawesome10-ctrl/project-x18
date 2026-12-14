import React, { useEffect, useState } from "react";
import { api } from "./api";
import Layout from "./components/Layout";
import DecisionDetail from "./pages/DecisionDetail";
import MatchReview from "./pages/MatchReview";
import OverviewDashboard from "./pages/OverviewDashboard";
import PostMatchReport from "./pages/PostMatchReport";
import SeasonDecisionMemory from "./pages/SeasonDecisionMemory";

export default function App() {
  const [activeTab, setActiveTab] = useState("overview");
  const [role, setRole] = useState("Analyst");

  const [filters, setFilters] = useState({
    season: "All",
    team: "All",
    competition: "All",
  });
  const [filterOptions, setFilterOptions] = useState({
    seasons: [],
    teams: [],
    competitions: [],
  });

  const [matchesList, setMatchesList] = useState([]);
  const [selectedMatchId, setSelectedMatchId] = useState(1);
  const [selectedDecisionId, setSelectedDecisionId] = useState(1);

  useEffect(() => {
    api
      .getFilters()
      .then((res) => setFilterOptions(res))
      .catch(() => {});
    api
      .getMatches({})
      .then((res) => {
        const list = res.matches || [];
        setMatchesList(list);
        if (list.length > 0) {
          // Prefer IPL-2026-M18 (Pathirana worked example) as initial selected match
          const m18 = list.find((m) => m.code === "IPL-2026-M18") || list[0];
          setSelectedMatchId(m18.id);
        }
      })
      .catch(() => {});
  }, []);

  const openMatchReview = (matchId) => {
    setSelectedMatchId(matchId);
    setActiveTab("match-review");
  };

  const openPostMatchReport = (matchId) => {
    setSelectedMatchId(matchId);
    setActiveTab("post-match");
  };

  const openDecisionDetail = (decisionId) => {
    setSelectedDecisionId(decisionId);
    setActiveTab("decision-detail");
  };

  return (
    <Layout
      activeTab={activeTab}
      onNavigate={(tab) => setActiveTab(tab)}
      onOpenMatch={openMatchReview}
      onOpenDecision={openDecisionDetail}
      role={role}
      onRoleChange={setRole}
    >
      {activeTab === "overview" && (
        <OverviewDashboard
          filters={filters}
          filterOptions={filterOptions}
          onFilterChange={setFilters}
          onOpenMatch={openMatchReview}
          onOpenReport={openPostMatchReport}
          onOpenDecision={openDecisionDetail}
        />
      )}

      {activeTab === "match-review" && (
        <MatchReview
          matchId={selectedMatchId}
          matchesList={matchesList}
          onSelectMatch={setSelectedMatchId}
          onOpenDecision={openDecisionDetail}
          onOpenReport={openPostMatchReport}
        />
      )}

      {activeTab === "decision-detail" && (
        <DecisionDetail
          decisionId={selectedDecisionId}
          role={role}
          onBackToMatch={openMatchReview}
          onOpenMatch={openMatchReview}
        />
      )}

      {activeTab === "post-match" && (
        <PostMatchReport
          matchId={selectedMatchId}
          matchesList={matchesList}
          role={role}
          onSelectMatch={setSelectedMatchId}
          onOpenDecision={openDecisionDetail}
        />
      )}

      {activeTab === "memory" && (
        <SeasonDecisionMemory
          filters={filters}
          filterOptions={filterOptions}
          onFilterChange={setFilters}
          role={role}
        />
      )}
    </Layout>
  );
}
