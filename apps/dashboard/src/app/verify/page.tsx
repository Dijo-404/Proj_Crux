"use client";

import { useState } from "react";
import Link from "next/link";
import styles from "./verify.module.css";

export default function VerifyCredential() {
  const [credential, setCredential] = useState("");
  const [verificationResult, setVerificationResult] = useState<"idle" | "verifying" | "success" | "error">("idle");

  const handleVerify = (e: React.FormEvent) => {
    e.preventDefault();
    if (!credential) return;

    setVerificationResult("verifying");
    
    // Simulate verification
    setTimeout(() => {
      if (credential.includes("invalid")) {
        setVerificationResult("error");
      } else {
        setVerificationResult("success");
      }
    }, 1500);
  };

  return (
    <main className={styles.container}>
      <header className={styles.header}>
        <Link href="/" className={styles.backButton}>&larr; Back to Dashboard</Link>
        <h1>Verify Credential</h1>
      </header>

      <section className={`card ${styles.verifyCard}`}>
        <p className={styles.description}>
          Paste the MSME's signed health credential below to cryptographically verify its authenticity.
        </p>
        
        <form onSubmit={handleVerify} className={styles.form}>
          <textarea
            className={styles.textarea}
            value={credential}
            onChange={(e) => setCredential(e.target.value)}
            placeholder="eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9..."
            rows={8}
          />
          
          <button 
            type="submit" 
            className={styles.submitButton}
            disabled={!credential || verificationResult === "verifying"}
          >
            {verificationResult === "verifying" ? "Verifying..." : "Verify Cryptographic Signature"}
          </button>
        </form>

        {verificationResult === "success" && (
          <div className={`${styles.result} ${styles.resultSuccess}`}>
            <h3><span className={styles.icon}>✓</span> Credential Verified</h3>
            <p>The signed health credential is authentic and has not been tampered with.</p>
          </div>
        )}

        {verificationResult === "error" && (
          <div className={`${styles.result} ${styles.resultError}`}>
            <h3><span className={styles.icon}>✕</span> Verification Failed</h3>
            <p>The credential signature is invalid. This may indicate tampering or an expired credential.</p>
          </div>
        )}
      </section>
    </main>
  );
}
