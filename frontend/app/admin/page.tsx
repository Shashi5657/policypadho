import type { Metadata } from "next";
import { Admin } from "@/components/admin";

export const metadata: Metadata = { title: "Admin | PolicyPadho", robots: { index: false } };

// The page itself holds no data. The backend checks for an admin on every request.
export default function AdminPage() {
  return <Admin />;
}
