import type { Metadata } from "next";
import { YourPolicy } from "@/components/your-policy";
import { getInfo } from "@/lib/server-api";

export const metadata: Metadata = { title: "Your own policy | PolicyPadho" };
export const dynamic = "force-dynamic";

export default async function YourPolicyPage() {
  return <YourPolicy info={await getInfo()} />;
}
