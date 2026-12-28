"use client";

import React, { Suspense, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { Eye, EyeOff, Lock, ShieldCheck, ArrowRight, UserCheck } from "lucide-react";
import { toast } from "sonner";
import { api, getApiError } from "@/lib/api";
import { useAppStore } from "@/store/appStore";
import { ProcureAILogo } from "@/components/brand/ProcureAILogo";
import { Button, Input } from "@/components/ui/primitives";

interface DemoAccount {
  email: string;
  full_name: string;
  role: string;
  role_label: string;
  department: string;
  designation: string;
}

function LoginForm() {
  const router = useRouter();
  const params = useSearchParams();
  const setUser = useAppStore((s) => s.setUser);

  const [email, setEmail] = useState(params.get("demo") ? "manager@procureai.rail" : "");
  const [password, setPassword] = useState(params.get("demo") ? "ProcureAI@2027" : "");
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(true);
  const [loading, setLoading] = useState(false);
  const [loginType, setLoginType] = useState<"employee" | "vendor">("employee");

  const { data: demoData } = useQuery<{ enabled: boolean; default_password: string; accounts: DemoAccount[] }>({
    queryKey: ["demo-accounts"],
    queryFn: async () => (await api.get("/api/auth/demo-accounts")).data,
  });

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.post("/api/auth/login", { email, password, remember_me: rememberMe });
      setUser(res.data.user);
      toast.success(`Signed in as ${res.data.user.full_name} (${res.data.user.role_label})`);
      router.push(res.data.user.role === "vendor" ? "/rfqs" : "/dashboard");
    } catch (err) {
      toast.error(getApiError(err, "Authentication failed."));
    } finally {
      setLoading(false);
    }
  }

  function fillDemo(acc: DemoAccount) {
    setEmail(acc.email);
    setPassword(demoData?.default_password || "ProcureAI@2027");
    setLoginType(acc.role === "vendor" ? "vendor" : "employee");
  }

  const accounts = (demoData?.accounts || []).filter((a) =>
    loginType === "vendor" ? a.role === "vendor" : a.role !== "vendor"
  );

  return (
    <div className="min-h-screen grid lg:grid-cols-12 bg-white">
      {/* LEFT 55% (7/12): Forged Bogie Manufacturing Photo + Dark Navy Blueprint Overlay */}
      <div className="hidden lg:flex lg:col-span-7 relative bg-[#0B2545] text-white flex-col justify-between p-12 overflow-hidden">
        <img
          src="/images/login-bogie-bay.jpg"
          alt="Forged steel railway bogie and wheelsets in manufacturing bay"
          className="absolute inset-0 w-full h-full object-cover object-center opacity-50"
        />
        <div className="absolute inset-0 bg-gradient-to-tr from-[#0B2545] via-[#0B2545]/82 to-[#103B66]/65 blueprint-grid" />

        <div className="relative z-10 flex items-center justify-between">
          <Link href="/">
            <ProcureAILogo variant="light" size="lg" />
          </Link>
          <span className="font-mono-tech text-[11px] uppercase tracking-[0.1em] px-2.5 py-1 border border-white/25 rounded-[4px] text-slate-200">
            ERP PORTAL v1.0
          </span>
        </div>

        <div className="relative z-10 max-w-lg">
          <div className="w-10 h-[3px] bg-[#E87522] mb-5" />
          <h2 className="font-heading text-3xl font-semibold leading-tight tracking-tight">
            Precision Supply Chain Control for Freight Wagon Engineering
          </h2>
          <p className="mt-3 text-[14px] text-slate-200/90 leading-relaxed">
            Centralized requisitioning, AI-assisted quotation extraction, RDSO technical compliance matrices, Decimal landed cost evaluation, and role-based approval workflows.
          </p>
          <div className="mt-8 grid grid-cols-2 gap-4 border-t border-white/15 pt-5 text-[12px]">
            <div className="flex items-start gap-2.5">
              <ShieldCheck className="w-4 h-4 text-[#E87522] shrink-0 mt-0.5" />
              <div>
                <div className="font-semibold text-white">Argon2id + RBAC</div>
                <div className="text-slate-300/80 text-[11px]">HTTP-only cookie JWT sessions</div>
              </div>
            </div>
            <div className="flex items-start gap-2.5">
              <Lock className="w-4 h-4 text-[#E87522] shrink-0 mt-0.5" />
              <div>
                <div className="font-semibold text-white">Document Integrity</div>
                <div className="text-slate-300/80 text-[11px]">SHA-256 hash & audit trail</div>
              </div>
            </div>
          </div>
        </div>

        <div className="relative z-10 flex items-center justify-between text-[11px] font-mono-tech text-slate-300/80">
          <span>PLANT NETWORK: AGARPARA • BELGHARIA • SODEPUR • URLA</span>
          <span>FY 2026-27</span>
        </div>
      </div>

      {/* RIGHT 45% (5/12): Clean White Enterprise Authentication Panel */}
      <div className="lg:col-span-5 flex flex-col justify-center px-6 sm:px-12 py-10 bg-white">
        <div className="w-full max-w-[400px] mx-auto">
          <div className="lg:hidden mb-8">
            <ProcureAILogo variant="dark" size="md" />
          </div>

          <div className="mb-6">
            <h1 className="font-heading text-2xl font-semibold text-[#0B2545] tracking-tight">
              Sign in to ProcureAI
            </h1>
            <p className="text-[13px] text-[#64748B] mt-1">
              Enter your enterprise credentials or select a demo role below.
            </p>
          </div>

          {/* Employee vs Vendor tab */}
          <div className="grid grid-cols-2 p-1 bg-[#F3F6F9] border border-[#DCE3EB] rounded-[6px] mb-5">
            <button
              type="button"
              onClick={() => setLoginType("employee")}
              className={`h-8 text-xs font-medium rounded-[4px] transition-colors cursor-pointer ${
                loginType === "employee" ? "bg-[#0B2545] text-white" : "text-[#476582] hover:text-[#14263B]"
              }`}
            >
              Employee Portal
            </button>
            <button
              type="button"
              onClick={() => setLoginType("vendor")}
              className={`h-8 text-xs font-medium rounded-[4px] transition-colors cursor-pointer ${
                loginType === "vendor" ? "bg-[#0B2545] text-white" : "text-[#476582] hover:text-[#14263B]"
              }`}
            >
              Vendor Portal
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-[12px] font-medium text-[#14263B] mb-1.5">
                Work Email Address
              </label>
              <Input
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="name@procureai.rail"
              />
            </div>

            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label className="text-[12px] font-medium text-[#14263B]">Password</label>
                <button
                  type="button"
                  onClick={() => toast.info("Contact IT Admin or use demo password ProcureAI@2027 in development mode.")}
                  className="text-[11.5px] text-[#185A9D] hover:underline cursor-pointer"
                >
                  Forgot password?
                </button>
              </div>
              <div className="relative">
                <Input
                  type={showPassword ? "text" : "password"}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter password"
                  className="pr-10"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((v) => !v)}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[#64748B] hover:text-[#14263B] cursor-pointer"
                  aria-label="Toggle password visibility"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            <div className="flex items-center justify-between">
              <label className="flex items-center gap-2 text-[12.5px] text-[#476582] cursor-pointer">
                <input
                  type="checkbox"
                  checked={rememberMe}
                  onChange={(e) => setRememberMe(e.target.checked)}
                  className="rounded border-[#DCE3EB]"
                />
                Remember session
              </label>
              <span className="text-[11px] font-mono-tech text-[#16805B] flex items-center gap-1">
                <Lock className="w-3 h-3" /> TLS / HttpOnly
              </span>
            </div>

            <Button type="submit" variant="primary" size="lg" disabled={loading} className="w-full">
              {loading ? "Authenticating..." : "Sign In to Control Center"}
              <ArrowRight className="w-4 h-4" />
            </Button>
          </form>

          {/* Demo Account Selector (Dev Mode) */}
          {demoData?.enabled && (
            <div className="mt-6 pt-5 border-t border-[#DCE3EB]">
              <div className="flex items-center justify-between mb-2.5">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-[#64748B] flex items-center gap-1.5">
                  <UserCheck className="w-3.5 h-3.5 text-[#E87522]" />
                  Demo Role Accounts
                </span>
                <span className="font-mono-tech text-[10.5px] text-[#476582]">
                  pw: {demoData.default_password}
                </span>
              </div>
              <div className="grid grid-cols-2 gap-1.5">
                {accounts.map((acc) => (
                  <button
                    key={acc.email}
                    type="button"
                    onClick={() => fillDemo(acc)}
                    className={`text-left px-2.5 py-2 rounded-[6px] border text-[11px] transition-colors cursor-pointer ${
                      email === acc.email
                        ? "border-[#E87522] bg-orange-50/70 text-[#0B2545]"
                        : "border-[#DCE3EB] hover:border-[#185A9D]/50 hover:bg-[#F3F6F9] text-[#14263B]"
                    }`}
                  >
                    <div className="font-semibold truncate">{acc.role_label}</div>
                    <div className="text-[10px] text-[#64748B] truncate">{acc.full_name}</div>
                  </button>
                ))}
              </div>
            </div>
          )}

          <p className="mt-6 text-[11px] text-[#64748B] text-center">
            All sign-in events and document accesses are logged for audit compliance.
          </p>
        </div>
      </div>
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-[#0B2545]" />}>
      <LoginForm />
    </Suspense>
  );
}
