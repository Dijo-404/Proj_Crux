"use client";

import { useQuery } from "@tanstack/react-query";
import { useParams } from "next/navigation";
import { fetchBusinessById } from "@/lib/mock-data";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";
import styles from "./business.module.css";

export default function BusinessDetail() {
  const params = useParams();
  const id = params?.id as string;

  const { data: business, isLoading, isError } = useQuery({
    queryKey: ["business", id],
    queryFn: () => fetchBusinessById(id),
    enabled: !!id,
  });

  if (isLoading) {
    return (
      <main className={styles.container}>
        <Link href="/" className={styles.backButton}>&larr; Back to Portfolio</Link>
        <div className={`skeleton ${styles.skeletonLine}`} style={{ height: '40px', width: '40%' }}></div>
        <div className={`skeleton ${styles.skeletonLine}`} style={{ marginBottom: '32px' }}></div>
        <div className={styles.grid}>
          <div className={`card skeleton ${styles.skeletonBlock}`}></div>
          <div className={`card skeleton ${styles.skeletonBlock}`}></div>
          <div className={`card skeleton ${styles.skeletonBlock}`}></div>
          <div className={`card skeleton ${styles.skeletonBlock}`}></div>
        </div>
      </main>
    );
  }

  if (isError || !business) {
    return (
      <main className={styles.container}>
        <Link href="/" className={styles.backButton}>&larr; Back to Portfolio</Link>
        <div className={styles.error}>Could not load business data.</div>
      </main>
    );
  }

  const scoreColor = business.healthScore >= 700 ? "var(--accent-green)" : business.healthScore >= 600 ? "var(--accent-orange)" : "var(--accent-red)";

  return (
    <main className={styles.container}>
      <Link href="/" className={styles.backButton}>
        <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}><ArrowLeft size={16} /> Back to Portfolio</span>
      </Link>
      
      <header className={styles.header}>
        <div className={styles.titleArea}>
          <h1>{business.name}</h1>
          <div className={styles.gstin}>GSTIN: {business.gstin} | ID: {business.id}</div>
        </div>
      </header>

      <div className={styles.grid}>
        {/* Score Card */}
        <section className={`card ${styles.cardContent}`}>
          <h2>Health Score</h2>
          <div className={styles.scoreDisplay}>
            <div className={styles.scoreCircle} style={{ color: scoreColor }}>
              {business.healthScore}
            </div>
            <div className={styles.scoreMeta}>
              <span className={styles.label}>Last Updated</span>
              <span className={styles.value}>{new Date(business.lastUpdated).toLocaleDateString()}</span>
            </div>
          </div>
        </section>

        {/* Uncertainty / Confidence View */}
        <section className={`card ${styles.cardContent}`}>
          <h2>Uncertainty Bound</h2>
          <div className={styles.confidenceScale}>
            <div className={styles.scaleTrack}>
              <div 
                className={styles.scaleFill} 
                style={{ 
                  width: business.confidence === "High" ? "90%" : business.confidence === "Medium" ? "50%" : "20%",
                  background: business.confidence === "High" ? "var(--accent-green)" : business.confidence === "Medium" ? "var(--accent-orange)" : "var(--accent-red)"
                }}
              />
            </div>
            <div className={styles.confidenceLabel}>
              Confidence: <strong>{business.confidence}</strong>
            </div>
            <div className={styles.confidenceDesc}>
              {business.confidence === "High" ? "Data is highly reliable with multiple verified sources." : "Data has some unverified elements. Proceed with standard checks."}
            </div>
          </div>
        </section>

        {/* Industry Benchmark (Now historical chart) */}
        <section className={`card ${styles.cardContent}`} style={{ gridColumn: '1 / -1' }}>
          <h2>Historical Health Trend</h2>
          <div style={{ width: '100%', height: '250px', marginTop: '16px' }}>
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={business.history}>
                <XAxis dataKey="month" stroke="var(--text-secondary)" fontSize={12} tickLine={false} axisLine={false} />
                <YAxis domain={['auto', 'auto']} stroke="var(--text-secondary)" fontSize={12} tickLine={false} axisLine={false} />
                <Tooltip 
                  contentStyle={{ background: 'var(--bg-card)', border: '1px solid var(--border-subtle)', borderRadius: 'var(--radius-sm)' }}
                  itemStyle={{ color: 'var(--text-primary)' }}
                />
                <Line 
                  type="monotone" 
                  dataKey="score" 
                  stroke="var(--accent-green)" 
                  strokeWidth={3}
                  dot={{ fill: 'var(--bg-card)', stroke: 'var(--accent-green)', strokeWidth: 2, r: 4 }}
                  activeDot={{ r: 6 }}
                  animationDuration={1500}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </section>

        {/* Risk Flags */}
        <section className={`card ${styles.cardContent}`} style={{ gridColumn: '1 / -1' }}>
          <h2>Risk Flags</h2>
          <div className={styles.riskList}>
            <div className={styles.riskItem}>
              <span className={`badge badge-risk-${business.riskFlag.toLowerCase()}`}>System Risk: {business.riskFlag}</span>
              <span>Based on recent compliance filings.</span>
            </div>
            {business.riskFlag !== "Low" && (
              <div className={styles.riskItem}>
                <span className={`badge badge-risk-high`}>Attention</span>
                <span>Revenue velocity has decreased by 14% over the last quarter.</span>
              </div>
            )}
          </div>
        </section>
      </div>
    </main>
  );
}
