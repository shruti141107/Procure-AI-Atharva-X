"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Activity,
  AlertTriangle,
  Award,
  BarChart3,
  Bell,
  Boxes,
  Bot,
  Calculator,
  CheckSquare,
  ChevronRight,
  ClipboardList,
  FileSpreadsheet,
  FileText,
  Inbox,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  Scale,
  Search,
  Settings,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Sun,
  TrendingUp,
  UserCog,
  Users,
  X,
  Building2,
  FileBarChart2,
  Compass,
} from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { cn } from "@/lib/cn";
import { roleLabel } from "@/lib/format";
import { useAppStore } from "@/store/appStore";
import type { Plant, User } from "@/lib/types";
import { ProcureAILogo } from "@/components/brand/ProcureAILogo";

const NAV_SECTIONS = [
  {
    label: "OVERVIEW",
    items: [
      { label: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
      { label: "Procurement Analytics", href: "/analytics", icon: BarChart3 },
    ],
  },
  {
    label: "PROCUREMENT",
    items: [
      { label: "Material Master", href: "/materials", icon: Boxes },
      { label: "Material Requisitions", href: "/requisitions", icon: ClipboardList },
      { label: "BOM Management", href: "/bom", icon: FileSpreadsheet },
      { label: "RFQ Management", href: "/rfqs", icon: FileText },
      { label: "Quotation Inbox", href: "/quotations", icon: Inbox },
    ],
  },
  {
    label: "INTELLIGENCE",
    items: [
      { label: "AI Document Extraction", href: "/extraction", icon: Sparkles },
      { label: "Technical Evaluation", href: "/technical-evaluation", icon: CheckSquare },
      { label: "Commercial Comparison", href: "/commercial-comparison", icon: Calculator },
      { label: "Vendor Ranking", href: "/vendor-ranking", icon: Award },
      { label: "Risk Intelligence", href: "/risk-intelligence", icon: ShieldAlert },
      { label: "AI Assistant", href: "/assistant", icon: Bot },
    ],
  },
  {
    label: "VENDORS",
    items: [
      { label: "Vendor Directory", href: "/vendors", icon: Building2 },
      { label: "Vendor Performance", href: "/vendor-performance", icon: TrendingUp },
      { label: "Vendor Discovery", href: "/vendor-discovery", icon: Compass },
      { label: "Certifications", href: "/certifications", icon: ShieldCheck },
    ],
  },
  {
    label: "WORKFLOW",
    items: [
      { label: "Approval Center", href: "/approvals", icon: Scale },
      { label: "Recommendations", href: "/recommendations", icon: Activity },
      { label: "Reports", href: "/reports", icon: FileBarChart2 },
      { label: "Notifications", href: "/notifications", icon: Bell },
    ],
  },
  {
    label: "ADMINISTRATION",
    items: [
      { label: "User Management", href: "/admin/users", icon: Users },
      { label: "Role Management", href: "/admin/roles", icon: UserCog },
      { label: "Audit Logs", href: "/admin/audit-logs", icon: AlertTriangle },
      { label: "System Settings", href: "/admin/settings", icon: Settings },
    ],
  },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const {
    user,
    setUser,
    plantId,
    setPlantId,
    financialYear,
    setFinancialYear,
    sidebarCollapsed,
    toggleSidebar,
    theme,
    toggleTheme,
  } = useAppStore();

  const [mobileOpen, setMobileOpen] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");
  const [searchResults, setSearchResults] = useState<{
    rfqs: { id: number; label: string; link: string }[];
    vendors: { id: number; label: string; link: string }[];
    materials: { id: number; label: string; link: string }[];
  } | null>(null);
  const [notifOpen, setNotifOpen] = useState(false);

  // Hydrate authenticated user
  const { data: meData, isError: meError } = useQuery<User>({
    queryKey: ["me"],
    queryFn: async () => (await api.get("/api/auth/me")).data,
    retry: false,
  });

  useEffect(() => {
    if (meData) setUser(meData);
  }, [meData, setUser]);

  useEffect(() => {
    if (meError) {
      router.replace("/login");
    }
  }, [meError, router]);

  const { data: plants } = useQuery<Plant[]>({
    queryKey: ["plants"],
    queryFn: async () => (await api.get("/api/dashboard/plants")).data,
    enabled: Boolean(meData),
  });

  const { data: notifications } = useQuery<
    { id: number; title: string; message: string; severity: string; link: string; is_read: boolean }[]
  >({
    queryKey: ["notifications"],
    queryFn: async () => (await api.get("/api/notifications")).data,
    enabled: Boolean(meData),
    refetchInterval: 45_000,
  });

  useEffect(() => {
    if (!searchTerm.trim() || searchTerm.trim().length < 2) {
      setSearchResults(null);
      return;
    }
    const timer = setTimeout(async () => {
      try {
        const res = await api.get(`/api/search?q=${encodeURIComponent(searchTerm.trim())}`);
        setSearchResults(res.data);
      } catch {
        setSearchResults(null);
      }
    }, 220);
    return () => clearTimeout(timer);
  }, [searchTerm]);

  const unreadCount = notifications?.filter((n) => !n.is_read).length || 0;

  async function handleLogout() {
    try {
      await api.post("/api/auth/logout");
    } finally {
      setUser(null);
      router.replace("/login");
    }
  }

  const crumbParts = pathname.split("/").filter(Boolean);

  if (!meData && !meError) {
    return (
      <div className="min-h-screen bg-[#F3F6F9] dark:bg-[#071426] flex items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <ProcureAILogo variant="dark" size="lg" />
          <p className="text-xs font-mono-tech text-[#64748B] tracking-wider uppercase">
            Initializing Procurement Control Center...
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex bg-[var(--bg)] text-[var(--text-primary)]">
      {/* Mobile overlay */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 bg-black/50 lg:hidden" onClick={() => setMobileOpen(false)} />
      )}

      {/* LEFT SIDEBAR — 248px dark railway navy */}
      <aside
        className={cn(
          "fixed lg:sticky top-0 left-0 z-50 h-screen bg-[var(--sidebar-bg)] text-slate-200 flex flex-col border-r border-white/10 transition-all duration-200 shrink-0",
          sidebarCollapsed ? "w-[70px]" : "w-[248px]",
          mobileOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        )}
      >
        <div className="h-[68px] px-4 flex items-center justify-between border-b border-white/10 shrink-0">
          <Link href="/dashboard" className="overflow-hidden">
            <ProcureAILogo variant="light" size="sm" collapsed={sidebarCollapsed} />
          </Link>
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            className="lg:hidden text-slate-300 hover:text-white p-1"
            aria-label="Close navigation"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto py-3 px-2.5 space-y-4">
          {NAV_SECTIONS.map((sec) => {
            // Vendors see restricted navigation
            const visibleItems =
              user?.role === "vendor"
                ? sec.items.filter((i) =>
                    ["/dashboard", "/rfqs", "/quotations", "/notifications"].includes(i.href)
                  )
                : sec.items;
            if (visibleItems.length === 0) return null;

            return (
              <div key={sec.label}>
                {!sidebarCollapsed && (
                  <div className="px-2.5 mb-1.5 text-[10px] font-semibold tracking-[0.12em] text-slate-400 uppercase">
                    {sec.label}
                  </div>
                )}
                <div className="space-y-0.5">
                  {visibleItems.map((item) => {
                    const active = pathname === item.href || (item.href !== "/dashboard" && pathname.startsWith(item.href + "/"));
                    const Icon = item.icon;
                    return (
                      <Link
                        key={item.href}
                        href={item.href}
                        onClick={() => setMobileOpen(false)}
                        title={sidebarCollapsed ? item.label : undefined}
                        className={cn(
                          "group flex items-center gap-2.5 px-2.5 py-2 rounded-[6px] text-[12.5px] font-medium transition-colors duration-150 relative",
                          active
                            ? "bg-[#E87522] text-white"
                            : "text-slate-300 hover:bg-[#103B66] hover:text-white"
                        )}
                      >
                        <Icon className={cn("w-4 h-4 shrink-0", active ? "text-white" : "text-slate-400 group-hover:text-white")} />
                        {!sidebarCollapsed && <span className="truncate">{item.label}</span>}
                      </Link>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </nav>

        <div className="p-2.5 border-t border-white/10 shrink-0 space-y-1">
          <button
            type="button"
            onClick={toggleSidebar}
            className="hidden lg:flex w-full items-center gap-2.5 px-2.5 py-2 rounded-[6px] text-[12px] text-slate-300 hover:bg-[#103B66] hover:text-white cursor-pointer"
          >
            {sidebarCollapsed ? <PanelLeftOpen className="w-4 h-4 shrink-0" /> : <PanelLeftClose className="w-4 h-4 shrink-0" />}
            {!sidebarCollapsed && <span>Collapse Sidebar</span>}
          </button>
          <button
            type="button"
            onClick={handleLogout}
            className="flex w-full items-center gap-2.5 px-2.5 py-2 rounded-[6px] text-[12px] text-slate-300 hover:bg-red-900/50 hover:text-red-200 cursor-pointer"
          >
            <LogOut className="w-4 h-4 shrink-0" />
            {!sidebarCollapsed && <span>Sign Out</span>}
          </button>
        </div>
      </aside>

      {/* MAIN CONTENT AREA */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* TOP NAVIGATION — 68px white bar */}
        <header className="sticky top-0 z-30 h-[68px] bg-[var(--topbar-bg)] border-b border-[var(--border)] px-4 lg:px-6 flex items-center justify-between gap-4 shrink-0">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-1.5 rounded-[6px] border border-[var(--border)] hover:bg-[var(--bg)]"
              aria-label="Open menu"
            >
              <Menu className="w-5 h-5" />
            </button>

            {/* Breadcrumbs */}
            <nav className="hidden md:flex items-center gap-1.5 text-[12px] text-[#64748B] truncate">
              <Link href="/dashboard" className="hover:text-[#0B2545] dark:hover:text-white font-medium">
                ProcureAI
              </Link>
              {crumbParts.map((part, i) => (
                <React.Fragment key={i}>
                  <ChevronRight className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                  <span className={cn("capitalize truncate", i === crumbParts.length - 1 ? "text-[#14263B] dark:text-white font-semibold" : "")}>
                    {part.replace(/-/g, " ")}
                  </span>
                </React.Fragment>
              ))}
            </nav>

            {/* Global Search */}
            <div className="relative hidden xl:block ml-4 w-72">
              <Search className="w-3.5 h-3.5 text-[#64748B] absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                onBlur={() => setTimeout(() => setSearchResults(null), 180)}
                placeholder="Search RFQ, material code, vendor..."
                className="w-full h-9 pl-8 pr-3 text-[12.5px] rounded-[6px] bg-[#F3F6F9] dark:bg-[#0D2038] border border-[var(--border)] focus:outline-none focus:ring-2 focus:ring-[#185A9D]/30"
              />
              {searchResults && (
                <div className="absolute left-0 right-0 top-10 bg-white dark:bg-[#0D2038] border border-[var(--border)] rounded-[8px] shadow-lg p-2 z-50 text-xs space-y-2 max-h-80 overflow-y-auto">
                  {searchResults.rfqs.length > 0 && (
                    <div>
                      <div className="px-2 py-0.5 text-[10px] font-semibold text-[#64748B] uppercase">RFQs</div>
                      {searchResults.rfqs.map((r) => (
                        <Link key={r.id} href={r.link} className="block px-2 py-1.5 rounded hover:bg-[#F3F6F9] dark:hover:bg-[#102846] truncate">
                          {r.label}
                        </Link>
                      ))}
                    </div>
                  )}
                  {searchResults.vendors.length > 0 && (
                    <div>
                      <div className="px-2 py-0.5 text-[10px] font-semibold text-[#64748B] uppercase">Vendors</div>
                      {searchResults.vendors.map((v) => (
                        <Link key={v.id} href={v.link} className="block px-2 py-1.5 rounded hover:bg-[#F3F6F9] dark:hover:bg-[#102846] truncate">
                          {v.label}
                        </Link>
                      ))}
                    </div>
                  )}
                  {searchResults.materials.length > 0 && (
                    <div>
                      <div className="px-2 py-0.5 text-[10px] font-semibold text-[#64748B] uppercase">Materials</div>
                      {searchResults.materials.map((m) => (
                        <Link key={m.id} href={m.link} className="block px-2 py-1.5 rounded hover:bg-[#F3F6F9] dark:hover:bg-[#102846] truncate">
                          {m.label}
                        </Link>
                      ))}
                    </div>
                  )}
                  {searchResults.rfqs.length === 0 && searchResults.vendors.length === 0 && searchResults.materials.length === 0 && (
                    <div className="px-2 py-2 text-[#64748B]">No matching records found.</div>
                  )}
                </div>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            {/* Plant Selector */}
            <select
              value={plantId ?? ""}
              onChange={(e) => setPlantId(e.target.value ? Number(e.target.value) : null)}
              aria-label="Select manufacturing plant"
              className="hidden sm:block h-8 px-2 text-[12px] rounded-[6px] border border-[var(--border)] bg-[var(--card)] text-[var(--text-primary)]"
            >
              <option value="">All Plants (HQ)</option>
              {plants?.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>

            {/* FY Selector */}
            <select
              value={financialYear}
              onChange={(e) => setFinancialYear(e.target.value)}
              aria-label="Select financial year"
              className="hidden md:block h-8 px-2 text-[12px] font-mono-tech rounded-[6px] border border-[var(--border)] bg-[var(--card)] text-[var(--text-primary)]"
            >
              <option value="FY 2026-27">FY 2026-27</option>
              <option value="FY 2025-26">FY 2025-26</option>
            </select>

            {/* AI Assistant Quick Button */}
            <Link
              href="/assistant"
              className="hidden sm:inline-flex items-center gap-1.5 h-8 px-2.5 rounded-[6px] border border-[#0B2545]/20 dark:border-slate-600 bg-[#0B2545] text-white hover:bg-[#103B66] text-[12px] font-medium"
            >
              <Bot className="w-3.5 h-3.5 text-[#E87522]" />
              <span className="hidden lg:inline">AI Assistant</span>
            </Link>

            {/* Notifications */}
            <div className="relative">
              <button
                type="button"
                onClick={() => setNotifOpen((o) => !o)}
                className="relative h-8 w-8 rounded-[6px] border border-[var(--border)] flex items-center justify-center hover:bg-[var(--bg)] cursor-pointer"
                aria-label="Notifications"
              >
                <Bell className="w-4 h-4" />
                {unreadCount > 0 && (
                  <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-[#E87522] text-white text-[9px] font-bold flex items-center justify-center">
                    {unreadCount}
                  </span>
                )}
              </button>
              {notifOpen && (
                <div className="absolute right-0 top-10 w-80 bg-white dark:bg-[#0D2038] border border-[var(--border)] rounded-[8px] shadow-xl z-50 overflow-hidden">
                  <div className="px-3 py-2 border-b border-[var(--border)] flex items-center justify-between">
                    <span className="text-xs font-semibold">Alerts & Notifications</span>
                    <Link href="/notifications" onClick={() => setNotifOpen(false)} className="text-[11px] text-[#185A9D] hover:underline">
                      View all
                    </Link>
                  </div>
                  <div className="max-h-72 overflow-y-auto divide-y divide-[var(--border)]">
                    {(notifications || []).slice(0, 5).map((n) => (
                      <Link
                        key={n.id}
                        href={n.link}
                        onClick={() => setNotifOpen(false)}
                        className="block px-3 py-2.5 hover:bg-[#F3F6F9] dark:hover:bg-[#102846]"
                      >
                        <div className="text-xs font-semibold text-[var(--text-primary)]">{n.title}</div>
                        <div className="text-[11px] text-[#64748B] line-clamp-2 mt-0.5">{n.message}</div>
                      </Link>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Theme toggle */}
            <button
              type="button"
              onClick={toggleTheme}
              className="h-8 w-8 rounded-[6px] border border-[var(--border)] flex items-center justify-center hover:bg-[var(--bg)] cursor-pointer"
              aria-label="Toggle theme"
            >
              {theme === "dark" ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-[#476582]" />}
            </button>

            {/* User Profile Pill */}
            <div className="flex items-center gap-2 pl-2 border-l border-[var(--border)]">
              <div className="w-8 h-8 rounded-[6px] bg-[#103B66] text-white text-xs font-semibold flex items-center justify-center shrink-0">
                {(user?.full_name || "PA")
                  .split(" ")
                  .map((p) => p[0])
                  .join("")
                  .slice(0, 2)
                  .toUpperCase()}
              </div>
              <div className="hidden lg:flex flex-col leading-tight">
                <span className="text-[12px] font-semibold text-[var(--text-primary)] truncate max-w-[130px]">
                  {user?.full_name || "Loading..."}
                </span>
                <span className="text-[10.5px] font-medium text-[#E87522]">
                  {roleLabel(user?.role)}
                </span>
              </div>
            </div>
          </div>
        </header>

        {/* PAGE BODY — 24px padding */}
        <main className="flex-1 p-4 sm:p-6 max-w-[1520px] w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
