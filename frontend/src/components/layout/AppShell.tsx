import type { ReactNode } from "react";

import { NavSidebar } from "@/components/layout/NavSidebar";

export function AppShell({ children }: { children: ReactNode }) {
  return (
    <div style={{ display: "flex" }}>
      <NavSidebar />
      <main style={{ flex: 1, padding: 24, minWidth: 0 }}>{children}</main>
    </div>
  );
}
