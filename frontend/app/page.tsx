import { Hero } from "@/components/hero";
import { PolicyShelf } from "@/components/policy-shelf";
import { Proof } from "@/components/proof";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { UploadBand } from "@/components/upload-band";
import { getInfo, getPolicies } from "@/lib/server-api";

export const dynamic = "force-dynamic"; // the list changes when a policy is added

export default async function Home() {
  const [policies, info] = await Promise.all([getPolicies(), getInfo()]);
  return (
    <>
      <div className="overflow-hidden bg-field">
        <SiteHeader />
        <Hero />
      </div>
      <main>
        <PolicyShelf policies={policies} />
        <Proof />
        <UploadBand info={info} />
      </main>
      <SiteFooter />
    </>
  );
}
