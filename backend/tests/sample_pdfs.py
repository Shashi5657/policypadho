"""Makes small PDFs for the tests. The insurer and the policy are invented."""

from datetime import UTC, datetime

from fpdf import FPDF


def make_pdf(pages: list[str]) -> bytes:
    pdf = FPDF()
    pdf.set_creation_date(datetime(2026, 1, 1, tzinfo=UTC))  # so the same pages give the same file
    pdf.set_font("Helvetica", size=11)
    for text in pages:
        pdf.add_page()
        pdf.multi_cell(0, 6, text)
    return bytes(pdf.output())


SAMPLE_POLICY = [
    """Sample Shield Health Insurance - Policy Wording
Issued by Example General Insurance (an invented company)
Section A. Preamble
This policy is a contract between the Insurer and the Policyholder. The Insurer will pay the
expenses described here for each Insured Person during the Policy Period, up to the Sum Insured,
provided that the premium has been paid.
Section B. Definitions
Pre-existing Disease means any condition diagnosed or treated within 36 months before the start of
the first policy.
Hospitalisation means admission to a hospital for at least 24 consecutive hours.""",
    """Section C. Benefits
3.1 In-patient Hospitalisation
The Insurer covers room rent, nursing, surgeon fees, medicines and operation theatre charges for
medically necessary Hospitalisation of an Insured Person.
3.2 Joint Replacement Surgery
Knee and hip replacement surgery is covered up to INR 2,00,000 per Insured Person per Policy Year,
subject to the waiting period in clause 5.2.
3.3 Ambulance
Road ambulance charges are covered up to INR 2,000 per Hospitalisation.""",
    """3.4 Room Rent Limit
Room rent is payable up to 1% of the Sum Insured per day. If a more expensive room is chosen, all
associated medical expenses are reduced in the same proportion.
Section D. Co-payment
Each claim for an Insured Person aged 61 years or above is subject to a co-payment of 20%.""",
    """Section E. Waiting Periods
5.1 Initial Waiting Period
Expenses for any illness within 30 days from the policy start date are excluded, except claims
arising from an accident.
5.2 Specified Disease Waiting Period
Expenses for cataract, hernia and joint replacement surgery are excluded until the expiry of 24
months of continuous coverage. This does not apply to claims arising from an accident.
5.3 Pre-existing Disease Waiting Period
Expenses for a Pre-existing Disease are excluded until the expiry of 36 months of continuous
coverage.""",
    """Section F. Permanent Exclusions
6.1 Cosmetic Treatment
Expenses for cosmetic or plastic surgery are excluded, unless needed after an accident, burns or
cancer.
6.2 Hazardous Sports
Expenses for injuries from professional participation in hazardous or adventure sports are excluded.
Section G. Claims
7.1 Claim Notification
The Policyholder must notify the Insurer within 48 hours of an emergency admission. The Free Look
Period is 30 days from receipt of the policy document.""",
]

RESUME = ["""Asha Example - Senior Frontend Developer
Experience
Led a team building a claims dashboard for an insurer using React and TypeScript.
Improved page speed by 40 percent and introduced automated testing.
Skills: React, Node.js, CSS, accessibility, testing.
Education: B.Tech in Computer Science. Languages: English, Hindi, Kannada."""]

RENTAL_AGREEMENT = ["""Rental Agreement
This agreement is made between the Landlord and the Tenant for the apartment described below.
The monthly rent is INR 25,000, payable before the 5th of each month. A security deposit of two
months' rent is held by the Landlord. Either party may end this agreement with 60 days' notice.
The Tenant shall not sublet the premises. The Landlord is responsible for structural repairs."""]

RECIPE = ["""Vegetable Biryani
Wash the rice and soak it for thirty minutes. Heat oil and fry the onions until golden brown.
Add ginger, garlic, tomatoes and spices. Layer the vegetables with the rice and cook on low heat
for twenty minutes. Rest for ten minutes before serving with raita."""]

# Uses many insurance words, so only the AI step can reject it.
NEWS_ARTICLE = ["""City News - Opinion: why health insurance premiums keep rising
By our staff reporter. Every policyholder we spoke to last week complained about the premium.
Insurers blame hospitalisation costs. Many readers learn about the waiting period and exclusions
only after a claim is rejected. One reader said the sum insured looked large until the co-payment
was applied. The regulator, IRDAI, has asked companies to use simpler language. Share your story by
writing to our newsroom, and read next week's column on the price of vegetables."""]
