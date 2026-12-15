import Link from "next/link";
import { getTranslations } from "next-intl/server";

import Disclaimer from "@/components/Disclaimer";
import PageHead from "@/components/PageHead";

export async function generateMetadata() {
  const t = await getTranslations();
  return { title: t("terms.title") };
}

interface Part {
  h: string;
  p: string[];
}

// The terms of use, in plain words. The notices are not restated here: they come from compliance/disclaimers.yaml
// through <Disclaimer>, and the footer already shows `general` and `data_sources` on every page, so this page adds
// only the two the footer does not. The points a lawyer should check are listed, clause by clause, in
// docs/terms-of-use-review.md (none of them blocks going public: decision 0028).
const PAGE_NOTICES = ["model_general", "savings"];

export default async function TermsPage() {
  const t = await getTranslations();
  const parts = t.raw("terms.sections") as Part[];
  return (
    <article className="guide">
      <PageHead eyebrow={t("terms.eyebrow")} title={t("terms.title")} lead={t("terms.lead")}
                meta={<p className="small muted">{t("terms.inForce")}</p>} />
      {parts.map((part) => (
        <section key={part.h}>
          <h2>{part.h}</h2>
          {part.p.map((para) => <p key={para}>{para}</p>)}
        </section>
      ))}
      <section>
        <h2>{t("terms.noticesH")}</h2>
        <p>{t("terms.noticesP")}</p>
        <Disclaimer keys={PAGE_NOTICES} />
      </section>
      <p className="small">
        <Link href="/privacy">{t("terms.privacyLink")}</Link> · <Link href="/feedback">{t("terms.contactLink")}</Link>
      </p>
    </article>
  );
}
