import type { Metadata } from "next";
import { Account } from "@/components/account";
import { getPolicies } from "@/lib/server-api";

export const metadata: Metadata = { title: "Account | PolicyPadho" };
export const dynamic = "force-dynamic";

export default async function AccountPage({ searchParams }: { searchParams: Promise<{ why?: string }> }) {
  const [{ why }, policies] = await Promise.all([searchParams, getPolicies()]);
  return <Account policies={policies ?? []} forFavourites={why === "favourites"} />;
}
