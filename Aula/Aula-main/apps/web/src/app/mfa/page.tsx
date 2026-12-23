"use client";

import { useState, useEffect } from "react";
import {
  Bell,
  Shield,
  ShieldCheck,
  ShieldAlert,
  X,
  Loader2,
  RefreshCw,
  CheckCircle,
  Copy,
  Moon,
  Sun,
} from "lucide-react";
import { useDemo } from "@/components/providers/demo-provider";
import { cn, formatDateTime } from "@/lib/utils";

export default function MfaPage() {
  const { role, notify } = useDemo();
  const [setupOpen, setSetupOpen] = useState(false);
  const [verifyOpen, setVerifyOpen] = useState(false);
  const [challengeOpen, setChallengeOpen] = useState(false);
  const [challengeToken, setChallengeToken] = useState<string | null>(null);
  const [secret, setSecret] = useState<string>("");
  const [qrCode, setQrCode] = useState<string>("");
  const [code, setCode] = useState<string>("");
  const [status, setStatus] = useState<string | null>(null);
  const [mfaEnabled, setMfaEnabled] = useState(false);
  const [lastVerified, setLastVerified] = useState<string | null>(null);
  const [recoveryCodesUsed, setRecoveryCodesUsed] = useState<number>(0);
  const [recoveryCodes, setRecoveryCodes] = useState<string[]>([]);
  const [isSettingUp, setIsSettingUp] = useState(false);
  const [isVerifying, setIsVerifying] = useState(false);
  const [isChallenging, setIsChallenging] = useState(false);

  useEffect(() => {
    async function initMfa() {
      try {
        const resp = await fetch("/api/v1/auth/mfa/status", {
          credentials: "include",
        });
        const data = await resp.json();
        setMfaEnabled(data.enabled);
        setLastVerified(data.verified_at || null);
        setRecoveryCodesUsed(data.recovery_codes_used?.length || 0);
      } catch (err) {
        console.error("MFA status fetch failed:", err);
        notify("MFA status check failed", "Could not reach backend.");
      }
    }
    initMfa();
  }, [notify]);

  async function handleSetupClick() {
    setIsSettingUp(true);
    try {
      const resp = await fetch("/api/v1/auth/mfa/setup", {
        method: "POST",
        credentials: "include",
      });
      if (!resp.ok) throw new Error(`Setup failed (${resp.status})`);
      const data = await resp.json();
      setSecret(data.secret);
      setQrCode(
        data.qr_svg ? `data:image/svg+xml;utf8,${encodeURIComponent(data.qr_svg)}` : "",
      );
      setRecoveryCodes([]);
      setSetupOpen(true);
    } catch (err) {
      notify("MFA setup failed", err instanceof Error ? err.message : "Unknown error");
    } finally {
      setIsSettingUp(false);
    }
  }

  function handleChallengeClick() {
    if (role !== "student") {
      notify("MFA not available", "MFA is only available for student role in the demo.");
      return;
    }
    async function startChallenge() {
      setIsChallenging(true);
      try {
        const resp = await fetch("/api/v1/auth/mfa/challenge", {
          method: "POST",
          credentials: "include",
        });
        const data = await resp.json();
        setChallengeToken(data.challenge_token);
        setChallengeOpen(true);
      } catch (err) {
        notify("Challenge failed", err instanceof Error ? err.message : "Unknown error");
      } finally {
        setIsChallenging(false);
      }
    }
    startChallenge();
  }

  async function handleSetupSubmit() {
    if (!code) {
      notify("Enter code", "Enter the 6-digit code from your authenticator app.");
      return;
    }
    setIsSettingUp(true);
    try {
      const resp = await fetch("/api/v1/auth/mfa/verify", {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code }),
      });
      const data = await resp.json();
      if (!resp.ok) {
        throw new Error(data?.error?.message || `Verification failed (${resp.status})`);
      }
      setRecoveryCodes(data.recovery_codes || []);
      setMfaEnabled(true);
      setLastVerified(new Date().toISOString());
      setSetupOpen(false);
      setCode("");
      notify("MFA enabled", "Save your recovery codes somewhere safe.");
    } catch (err) {
      notify("MFA verification failed", err instanceof Error ? err.message : "Unknown error");
    } finally {
      setIsSettingUp(false);
    }
  }

  async function handleVerifySubmit() {
    if (!code) return;
    setIsVerifying(true);
    try {
      const resp = await fetch("/api/v1/auth/mfa/verify", {
        method: "POST",
        credentials: "include",
        body: JSON.stringify({code}),
      });
      const data = await resp.json();
      if (data.status === "verified") {
        setMfaEnabled(true);
        setLastVerified(new Date().toISOString());
        setRecoveryCodesUsed((prev) => prev + 1);
        notify("MFA verified", "Your identity has been verified successfully.");
        setVerifyOpen(false);
        const resp2 = await fetch("/api/v1/auth/mfa/status", {
          credentials: "include",
        });
        const data2 = await resp2.json();
        setMfaEnabled(data2.enabled);
        setLastVerified(data2.verified_at || null);
        setRecoveryCodesUsed(data2.recovery_codes_used?.length || 0);
      } else {
        notify("MFA verification failed", "Invalid code. Please try again.");
        setStatus(data.status || "invalid");
      }
    } finally {
      setIsVerifying(false);
    }
  }

  async function handleChallengeVerify(isTotp: boolean) {
    if (!code || !challengeToken) return;
    setIsVerifying(true);
    try {
      const body = isTotp
        ? { challenge_token: challengeToken, code }
        : { challenge_token: challengeToken, recovery_code: code };
      const resp = await fetch("/api/v1/auth/mfa/validate", {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const data = await resp.json();
      if (resp.ok) {
        setMfaEnabled(true);
        setLastVerified(new Date().toISOString());
        notify("MFA verified", "Your identity has been verified successfully.");
        setChallengeOpen(false);
        setCode("");
        const resp2 = await fetch("/api/v1/auth/mfa/status", {
          credentials: "include",
        });
        const data2 = await resp2.json();
        setMfaEnabled(data2.enabled);
        setLastVerified(data2.verified_at || null);
      } else {
        notify(
          "MFA verification failed",
          data?.error?.message || "Invalid code. Please try again.",
        );
      }
    } finally {
      setIsVerifying(false);
    }
  }

  return (
    <div className="mfa-page min-h-screen p-4 md:p-8">
      <div className="max-w-2xl mx-auto">
        <div className="bg-white rounded-xl shadow p-6 md:p-8">
          <div className="mb-6">
            <h1 className="text-2xl font-bold mb-2">
              {role === "student" ? "MFA Setup" : "MFA Management"}
            </h1>
            <p className="text-muted mb-4">
              {role === "student"
                ? "Protect your account with TOTP-based two-factor authentication."
                : "Manage your MFA settings and verification."}
            </p>
          </div>
          <div className="bg-gray-50 rounded-lg p-4 mb-6">
            <div className="flex items-start">
              {mfaEnabled ? (
                <ShieldCheck className="flex-shrinker mt-1 mr-4 size-5 text-green-500" />
              ) : (
                <Shield className="flex-shrinker mt-1 mr-4 size-5 text-gray-500" />
              )}
              <div>
                <p className="font-medium">{mfaEnabled ? "MFA enabled" : "MFA disabled"}</p>
                <p className="text-sm text-muted">
                  {mfaEnabled ? "Your account is protected by two-factor authentication" : "Set up MFA to secure your login"}
                </p>
                {lastVerified && (
                  <p className="text-xs mt-1">
                    Last verified: {formatDateTime(lastVerified)}
                  </p>
                )}
              </div>
            </div>
          </div>
          {setupOpen ? (
            <div className="mt-4 p-4 bg-blue-50 rounded-lg">
              <h3 className="font-medium mb-3">Authenticator App Setup</h3>
              <p className="text-sm text-muted mb-4">
                Scan the QR code or manually enter the secret below with your authenticator app.
              </p>
              {isSettingUp ? (
                <p>Setting up...</p>
              ) : qrCode ? (
                <div className="mb-4">
                  <img
                    src={qrCode}
                    alt="QR code for Aula MFA"
                    className="rounded-md w-full h-48 object-contain"
                  />
                  <p className="text-xs text-muted mt-2">QR Code</p>
                </div>
              ) : (
                <p>Failed to load QR code</p>
              )}
              <div className="mt-3">
                <input
                  type="text"
                  value={secret}
                  readOnly
                  onCopy={() => navigator.clipboard.writeText(secret)}
                  onPaste={(e) => e.clipboardData.setData("text", secret)}
                  className="w-full rounded-md border p-2 mb-2 text-sm"
                  placeholder="Secret key"
                />
                <button
                  onClick={() => navigator.clipboard.writeText(secret)}
                  className="button button-sm button-outline mt-2"
                >
                  Copy Secret
                </button>
              </div>
              <div className="mt-3">
                <input
                  type="text"
                  inputMode="numeric"
                  maxLength={6}
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                  placeholder="Enter 6-digit code"
                  className="w-full rounded-md border p-2 mb-2 text-sm"
                />
              </div>
              <div className="mt-4">
                <button
                  onClick={handleSetupSubmit}
                  className="button button-primary w-full"
                  disabled={isSettingUp}
                >
                  {isSettingUp ? "Setting up..." : "Complete Setup"}
                </button>
                <button
                  onClick={() => setSetupOpen(false)}
                  className="button button-outline w-full mt-2"
                >
                  Cancel
                </button>
              </div>
            </div>
          ) : (
            <button
              onClick={handleSetupClick}
              className="button button-outline w-full mb-4"
            >
              {mfaEnabled ? "Manage MFA" : "Setup MFA"}
            </button>
          )}
          {role === "student" && (
            <button
              onClick={handleChallengeClick}
              className="button button-outline w-full mb-4"
            >
              {mfaEnabled ? "Start Challenge" : "Start MFA Challenge"}
            </button>
          )}
          {challengeOpen && challengeToken && (
            <div className="mt-4 p-4 bg-gray-50 rounded-lg">
              <h3 className="font-medium mb-3">MFA Login Challenge</h3>
              <p>You have an active MFA challenge. Choose how to verify:</p>
              <div className="grid grid-cols-2 gap-2 mt-3">
                <button
                  className="challenge-option flex-1 p-3 rounded-lg border"
                  onClick={() => handleChallengeVerify(false)}
                >
                  <svg
                    width="16"
                    height="16"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  >
                    <path d="M20 21v2a2 2 0 0 1-2 2H10a8 8 0 0 0-8 8v-2" />
                    <path d="M20 6L9 12a7 7 0 0 0 0 14" />
                  </svg>
                  <span>Recovery code</span>
                </button>
                <button
                  className="challenge-option flex-1 p-3 rounded-lg border"
                  onClick={() => handleChallengeVerify(true)}
                >
                  <svg
                    width="16"
                    height="16"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  >
                    <path d="M13 2L1 12h4l10 10" />
                  </svg>
                  <span>TOTP code</span>
                </button>
              </div>
              <div className="mt-2">
                <input
                  type="text"
                  placeholder="Enter code"
                  maxLength={6}
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                  className="rounded-md border p-2 text-center text-xl"
                />
                <div className="mt-2">
                  <button
                    onClick={() => handleChallengeVerify(true)}
                    className="button button-primary flex-1"
                    disabled={isVerifying}
                  >
                    {isVerifying ? "Verifying..." : "Verify TOTP"}
                  </button>
                  <button
                    onClick={() => setChallengeOpen(false)}
                    className="button button-outline w-full mt-2"
                  >
                    Cancel
                  </button>
                </div>
              </div>
            </div>
          )}
          {mfaEnabled && (
            <div className="mt-4 p-4 bg-green-50 rounded-lg">
              <h3 className="font-medium mb-3">MFA Active</h3>
              <p>{mfaEnabled ? "Your account is protected by two-factor authentication." : ""}</p>
              {lastVerified && (
                <p>Last verified: {formatDateTime(lastVerified)}</p>
              )}
            </div>
          )}
          {recoveryCodes.length > 0 && (
            <div className="mt-4 p-4 bg-yellow-50 rounded-lg">
              <h3 className="font-medium mb-2">Recovery codes</h3>
              <p className="text-sm text-muted mb-2">
                Store these somewhere safe. Each code can be used once.
              </p>
              <div className="grid grid-cols-2 gap-1 font-mono text-sm">
                {recoveryCodes.map((item) => (
                  <span key={item}>{item}</span>
                ))}
              </div>
            </div>
          )}
          {recoveryCodesUsed > 0 && (
            <p className="mt-3 text-sm text-muted">
              Recovery codes used: {recoveryCodesUsed}/10
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
