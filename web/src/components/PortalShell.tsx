import React from "react";
import { Link, useLocation } from "react-router-dom";
import { ArrowLeft, Building2, ClipboardCheck, Shield, Truck } from "lucide-react";

export default function PortalShell({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle: string;
  children: React.ReactNode;
}) {
  const { pathname } = useLocation();
  const portals = [
    { path: "/portal/collector", label: "Collector Ops", icon: Truck },
    { path: "/portal/municipal", label: "Municipal Management", icon: ClipboardCheck },
    { path: "/portal/business", label: "Business & Institutions", icon: Building2 },
    { path: "/portal/admin", label: "Admin Console", icon: Shield },
  ];

  return (
    <div className="min-h-screen flex flex-col lg:flex-row bg-[#F9FBF9] text-[#1F2937]">
      <aside className="lg:w-64 bg-[#112A1F] text-white p-4 flex flex-col justify-between">
        <div>
          <div className="pb-4 mb-4 border-b border-white/10">
            <div className="text-xs uppercase tracking-wider text-[#A3E635] font-bold">WASTEWISE PORTAL</div>
            <div className="text-lg font-bold mt-1">{title}</div>
            <div className="text-xs text-emerald-200/80">{subtitle}</div>
          </div>
          <nav className="space-y-1">
            {portals.map((p) => {
              const Icon = p.icon;
              const active = pathname === p.path;
              return (
                <Link
                  key={p.path}
                  to={p.path}
                  className={`flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium ${
                    active ? "bg-[#2D6A4F] text-white" : "text-emerald-100 hover:bg-white/10"
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  {p.label}
                </Link>
              );
            })}
          </nav>
        </div>
        <Link
          to="/"
          className="mt-6 flex items-center gap-2 text-xs text-emerald-200 hover:text-white px-3 py-2 rounded-lg bg-white/5"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to Citizen App
        </Link>
      </aside>
      <main className="flex-1 p-5 lg:p-8 max-w-7xl w-full mx-auto">{children}</main>
    </div>
  );
}
