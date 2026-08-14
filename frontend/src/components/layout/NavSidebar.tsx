"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV_ITEMS: { href: string; label: string }[] = [
  { href: "/", label: "Dashboard" },
  { href: "/scanner", label: "Scanner" },
  { href: "/pairs", label: "Pairs" },
  { href: "/stat-arb-lab", label: "Stat Arb Lab" },
  { href: "/options", label: "Options" },
  { href: "/volatility", label: "Volatility" },
  { href: "/strategy-builder", label: "Strategy Builder" },
  { href: "/backtests", label: "Backtests" },
  { href: "/signals", label: "Signals" },
  { href: "/paper-portfolio", label: "Paper Portfolio" },
  { href: "/news", label: "News" },
  { href: "/learn", label: "Learn" },
  { href: "/settings", label: "Settings" },
];

export function NavSidebar() {
  const pathname = usePathname();

  return (
    <nav
      style={{
        width: 200,
        flexShrink: 0,
        borderRight: "1px solid var(--border)",
        padding: "16px 8px",
        height: "100vh",
        position: "sticky",
        top: 0,
        overflowY: "auto",
      }}
    >
      <div
        style={{
          padding: "0 8px 16px",
          fontWeight: 600,
          fontSize: 13,
          letterSpacing: "0.03em",
          color: "var(--text-dim)",
          textTransform: "uppercase",
        }}
      >
        Quant Research
      </div>
      {NAV_ITEMS.map((item) => {
        const active = pathname === item.href;
        return (
          <Link
            key={item.href}
            href={item.href}
            style={{
              display: "block",
              padding: "7px 8px",
              borderRadius: 4,
              fontSize: 13,
              color: active ? "var(--text)" : "var(--text-dim)",
              background: active ? "var(--bg-panel)" : "transparent",
              marginBottom: 2,
            }}
          >
            {item.label}
          </Link>
        );
      })}
    </nav>
  );
}
