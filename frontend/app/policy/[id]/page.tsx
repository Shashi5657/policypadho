import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { FavouriteButton } from "@/components/favourite-button";
import { ThemeSwitch } from "@/components/theme-switch";
import { Workspace } from "@/components/workspace";
import { getPolicy } from "@/lib/server-api";

type Props = { params: Promise<{ id: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const policy = await getPolicy((await params).id);
  return { title: policy ? `${policy.insurer}, ${policy.title} | PolicyPadho` : "PolicyPadho" };
}

export default async function PolicyPage({ params }: Props) {
  const policy = await getPolicy((await params).id);
  if (!policy) notFound();

  return (
    <Workspace
      documentId={policy.id}
      name={policy.insurer}
      subtitle={`${policy.title}, ${policy.page_count} pages${policy.uin ? `, UIN ${policy.uin}` : ""}`}
      file={policy.has_pdf ? `/api/policies/${policy.id}/pdf` : null}
      readyQuestions={policy.ready_questions}
      contact={policy.contact}
      actions={
        <>
          <FavouriteButton id={policy.id} name={policy.title} className="hover:bg-ink/10" />
          <ThemeSwitch />
          {policy.source_url && (
            <a
              href={policy.source_url}
              target="_blank"
              rel="noreferrer"
              className="hidden rounded-full px-4 py-2.5 hover:bg-ink/10 md:block"
            >
              Official PDF
            </a>
          )}
          <Link href="/#policies" className="rounded-full border-2 border-ink px-4 py-2 hover:bg-solid hover:text-on-solid">
            All policies
          </Link>
        </>
      }
    />
  );
}
