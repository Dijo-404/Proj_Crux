"use client";

import { useState, useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { fetchBusinesses } from "@/lib/mock-data";
import Link from "next/link";
import { useTheme } from "next-themes";
import { Moon, Sun } from "lucide-react";
import styles from "./page.module.css";

export default function Dashboard() {
  const { theme, setTheme } = useTheme();
  const [search, setSearch] = useState("");
  const [riskFilter, setRiskFilter] = useState("All");

  const { data: businesses, isLoading } = useQuery({
    queryKey: ["businesses"],
    queryFn: fetchBusinesses,
  });

  const filteredBusinesses = useMemo(() => {
    if (!businesses) return [];
    return businesses.filter((b) => {
      const matchesSearch = b.name.toLowerCase().includes(search.toLowerCase()) || 
                            b.gstin.toLowerCase().includes(search.toLowerCase());
      const matchesRisk = riskFilter === "All" || b.riskFlag === riskFilter;
      return matchesSearch && matchesRisk;
    });
  }, [businesses, search, riskFilter]);

  return (
    <main className={styles.container}>
      <header className={styles.header}>
        <div className={styles.navRow}>
          <div className={styles.navLinks}>
            <span className={styles.activeNav}>Dashboard</span>
            <span>Portfolio</span>
            <span>Risk Reports</span>
          </div>
          <div style={{ display: 'flex', gap: '16px', alignItems: 'center' }}>
            <button 
              onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
              style={{ background: 'transparent', padding: '8px', color: 'var(--text-primary)', display: 'flex', alignItems: 'center' }}
              aria-label="Toggle Dark Mode"
            >
              {theme === 'dark' ? <Sun size={20} /> : <Moon size={20} />}
            </button>
            <Link href="/verify" className={styles.actionButton}>
              Verify Credential
            </Link>
          </div>
        </div>
      </header>

      <section className={styles.topWidgets}>
        <div className="card" style={{ padding: "24px" }}>
          <h2>Risk Distribution</h2>
          <div className={styles.statRow}>
            <div className={styles.statValue}>156</div>
            <div className={styles.statLabel}>Active MSMEs</div>
          </div>
          <div className={styles.progressBarWrapper}>
            <span style={{width: '60px', fontSize: '0.75rem', color: 'var(--text-secondary)'}}>Low</span>
            <div className={styles.progressBar}><div style={{width: '60%', background: 'var(--accent-green)'}}></div></div>
            <span style={{fontSize: '0.85rem', fontWeight: 600}}>84</span>
          </div>
          <div className={styles.progressBarWrapper}>
            <span style={{width: '60px', fontSize: '0.75rem', color: 'var(--text-secondary)'}}>Medium</span>
            <div className={styles.progressBar}><div style={{width: '30%', background: 'var(--accent-orange)'}}></div></div>
            <span style={{fontSize: '0.85rem', fontWeight: 600}}>42</span>
          </div>
          <div className={styles.progressBarWrapper}>
            <span style={{width: '60px', fontSize: '0.75rem', color: 'var(--text-secondary)'}}>High</span>
            <div className={styles.progressBar}><div style={{width: '10%', background: 'var(--accent-red)'}}></div></div>
            <span style={{fontSize: '0.85rem', fontWeight: 600}}>30</span>
          </div>
        </div>

        <div className="card" style={{ padding: "24px", display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
          <h2 style={{ alignSelf: 'flex-start' }}>Score Health</h2>
          <div className={styles.donutPlaceholder}>
            <div className={styles.donutInner}>
              <span style={{ fontSize: '2rem', fontWeight: 700 }}>68%</span>
            </div>
          </div>
        </div>
      </section>

      <section className={styles.portfolio}>
        <h2 style={{ marginBottom: "1rem" }}>MSME Portfolio</h2>
        <p style={{ color: "var(--text-secondary)", fontSize: "0.85rem", marginBottom: "1.5rem" }}>
          Recent evaluations, risk updates, health score changes
        </p>

        <div className={styles.filterControls}>
          <input 
            type="text" 
            placeholder="Search by Name or GSTIN..." 
            className={styles.searchInput}
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <select 
            className={styles.filterSelect}
            value={riskFilter}
            onChange={(e) => setRiskFilter(e.target.value)}
          >
            <option value="All">All Risks</option>
            <option value="Low">Low Risk</option>
            <option value="Medium">Medium Risk</option>
            <option value="High">High Risk</option>
          </select>
        </div>
        
        <div className={styles.grid}>
          {isLoading ? (
            Array.from({ length: 4 }).map((_, i) => (
              <div key={i} className={`card skeleton ${styles.skeletonCard}`} />
            ))
          ) : filteredBusinesses.length === 0 ? (
            <div style={{ padding: '40px', gridColumn: '1 / -1', textAlign: 'center', color: 'var(--text-secondary)' }}>
              No MSMEs match your filters.
            </div>
          ) : (
            filteredBusinesses.map((business) => (
              <Link href={`/business/${business.id}`} key={business.id} className={`card ${styles.cardLink}`}>
                <div className={styles.cardHeader}>
                  <div className={styles.cardTitle}>
                    <h3>{business.name}</h3>
                    <span className={styles.idLabel}>{business.id}</span>
                  </div>
                  <div className={styles.scoreBadge} style={{ 
                    color: business.healthScore >= 700 ? "var(--accent-green)" : business.healthScore >= 600 ? "var(--accent-orange)" : "var(--accent-red)",
                  }}>
                    {business.healthScore}
                  </div>
                </div>
                <div className={styles.cardBody}>
                   <div className={styles.dataRow}>
                     <span className={styles.dataLabel}>GSTIN</span>
                     <span className={styles.dataValue}>{business.gstin}</span>
                   </div>
                   <div className={styles.dataRow}>
                     <span className={styles.dataLabel}>Confidence</span>
                     <span className={styles.dataValue}>{business.confidence}</span>
                   </div>
                   <div className={styles.dataRow}>
                     <span className={styles.dataLabel}>Risk Flag</span>
                     <span className={`badge badge-risk-${business.riskFlag.toLowerCase()}`}>
                       {business.riskFlag}
                     </span>
                   </div>
                </div>
              </Link>
            ))
          )}
        </div>
      </section>
    </main>
  );
}
