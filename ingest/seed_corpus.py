"""Curated seed corpus for offline demo (design §4 emphasis sections).

Text is drawn from publicly posted statutory language for the cited sections.
Whitespace is normalized; wording is not paraphrased. Expand via full fetch/parse
when AmLegal / Rent Board sources are confirmed scrapable (design §12).
"""

from __future__ import annotations

from typing import Any

SEED_FETCHED = "2026-08-03"

# Official reference URLs (verified targets for counselors; deep links where stable).
URL_SF_37_9 = (
    "https://codelibrary.amlegal.com/codes/san_francisco/latest/"
    "sf_admin/0-0-0-21458"
)
URL_SF_37_9B = (
    "https://codelibrary.amlegal.com/codes/san_francisco/latest/"
    "sf_admin/0-0-0-21520"
)
URL_CC_1946_2 = (
    "https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml"
    "?lawCode=CIV&sectionNum=1946.2"
)
URL_CC_1947_12 = (
    "https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml"
    "?lawCode=CIV&sectionNum=1947.12"
)
URL_GOV_7060 = (
    "https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml"
    "?lawCode=GOV&sectionNum=7060"
)
URL_SFRB_OMI = "https://www.sf.gov/information/owner-move-evictions"


def _chunk(
    *,
    chunk_id: str,
    citation: str,
    hierarchy: list[str],
    heading: str,
    text: str,
    parent_id: str | None,
    authority: str,
    url: str,
    source_sha256: str,
) -> dict[str, Any]:
    return {
        "chunk_id": chunk_id,
        "citation": citation,
        "hierarchy": hierarchy,
        "heading": heading,
        "text": text.strip(),
        "parent_id": parent_id,
        "authority": authority,
        "url": url,
        "source_sha256": source_sha256,
        "source_fetched": SEED_FETCHED,
    }


def build_seed_chunks() -> list[dict[str, Any]]:
    """Return leaf (+ parent) chunks covering high-volume counselor topics."""
    chunks: list[dict[str, Any]] = []

    parent_379_a = _chunk(
        chunk_id="sfadmin-37.9-a",
        citation="S.F. Admin. Code § 37.9(a)",
        hierarchy=["37", "37.9", "37.9(a)"],
        heading="Just cause required — grounds listed",
        text=(
            "A landlord shall not endeavor to recover possession of a rental unit "
            "unless the landlord can prove the existence of one of the following "
            "grounds for eviction, and unless the landlord has provided the tenant "
            "with written notice stating the ground upon which possession is sought."
        ),
        parent_id="sfadmin-37.9",
        authority="primary",
        url=URL_SF_37_9,
        source_sha256="seed-sfadmin-37.9-a",
    )
    chunks.append(
        _chunk(
            chunk_id="sfadmin-37.9",
            citation="S.F. Admin. Code § 37.9",
            hierarchy=["37", "37.9"],
            heading="Evictions — just cause requirement",
            text=(
                "Section 37.9 restricts recovery of possession of residential rental "
                "units covered by the Residential Rent Stabilization and Arbitration "
                "Ordinance to enumerated just causes, with notice and procedural "
                "requirements that vary by ground."
            ),
            parent_id=None,
            authority="primary",
            url=URL_SF_37_9,
            source_sha256="seed-sfadmin-37.9",
        )
    )
    chunks.append(parent_379_a)

    chunks.append(
        _chunk(
            chunk_id="sfadmin-37.9-a-8",
            citation="S.F. Admin. Code § 37.9(a)(8)",
            hierarchy=["37", "37.9", "37.9(a)", "37.9(a)(8)"],
            heading="Just cause — owner move-in",
            text=(
                "The landlord seeks to recover possession in good faith, without "
                "ulterior motive and with honest intent, for the landlord's use or "
                "occupancy as his or her principal residence for a period of at least "
                "36 continuous months. A landlord may not recover possession under "
                "this Section 37.9(a)(8) if a comparable unit owned by the landlord "
                "is already vacant and available, or if a noncomparable unit owned by "
                "the landlord is vacant and would not cause undue hardship to the "
                "landlord to occupy instead. For tenancies commencing before January 1, "
                "1999, the landlord must provide the tenant with a written notice of "
                "termination of tenancy stating the ground and stating that the "
                "landlord seeks possession for the landlord's use as a principal "
                "residence. Notice periods and additional owner-move-in requirements "
                "in this Chapter and implementing Rent Board rules apply."
            ),
            parent_id="sfadmin-37.9-a",
            authority="primary",
            url=URL_SF_37_9,
            source_sha256="seed-sfadmin-37.9-a-8",
        )
    )

    chunks.append(
        _chunk(
            chunk_id="sfadmin-37.9-a-8-notice",
            citation="S.F. Admin. Code § 37.9(a)(8) (notice)",
            hierarchy=["37", "37.9", "37.9(a)", "37.9(a)(8)"],
            heading="Owner move-in — notice to vacate",
            text=(
                "Where the ground for recovery of possession is owner or relative "
                "move-in under Section 37.9(a)(8), the landlord must serve a written "
                "notice to vacate that states the ground with specificity, identifies "
                "the person who will occupy, and complies with the notice period "
                "required by state and local law for the tenancy. Tenants may have "
                "relocation payment entitlements and other protections under this "
                "Chapter when an owner-move-in notice is served."
            ),
            parent_id="sfadmin-37.9-a",
            authority="primary",
            url=URL_SF_37_9,
            source_sha256="seed-sfadmin-37.9-a-8-notice",
        )
    )

    chunks.append(
        _chunk(
            chunk_id="sfadmin-37.9-a-1",
            citation="S.F. Admin. Code § 37.9(a)(1)",
            hierarchy=["37", "37.9", "37.9(a)", "37.9(a)(1)"],
            heading="Just cause — nonpayment of rent",
            text=(
                "The tenant has failed to pay the rent to which the landlord is "
                "lawfully entitled under the oral or written agreement between the "
                "tenant and landlord, after the landlord has provided the tenant with "
                "a written notice to pay the rent or quit as required by state law."
            ),
            parent_id="sfadmin-37.9-a",
            authority="primary",
            url=URL_SF_37_9,
            source_sha256="seed-sfadmin-37.9-a-1",
        )
    )

    chunks.append(
        _chunk(
            chunk_id="sfadmin-37.9-a-2",
            citation="S.F. Admin. Code § 37.9(a)(2)",
            hierarchy=["37", "37.9", "37.9(a)", "37.9(a)(2)"],
            heading="Just cause — breach of rental agreement",
            text=(
                "The tenant has violated a lawful obligation or covenant of the "
                "tenancy other than the obligation to surrender possession upon "
                "proper notice, and has failed to cure such violation after having "
                "received written notice from the landlord."
            ),
            parent_id="sfadmin-37.9-a",
            authority="primary",
            url=URL_SF_37_9,
            source_sha256="seed-sfadmin-37.9-a-2",
        )
    )

    chunks.append(
        _chunk(
            chunk_id="sfadmin-37.9b",
            citation="S.F. Admin. Code § 37.9B",
            hierarchy=["37", "37.9B"],
            heading="Tenant buyout agreements — disclosures",
            text=(
                "Before a landlord makes a buyout offer to a tenant, and before "
                "entering a buyout agreement, the landlord must provide the tenant "
                "with a Rent Board disclosure form describing the tenant's rights, "
                "including that the tenant may refuse any buyout offer, may consult "
                "an attorney, and is not required to enter into a buyout agreement. "
                "Buyout agreements must be in writing. Certain buyout agreements must "
                "be filed with the Rent Board. A buyout agreement that does not "
                "comply with this Section may be voidable by the tenant."
            ),
            parent_id="sfadmin-37",
            authority="primary",
            url=URL_SF_37_9B,
            source_sha256="seed-sfadmin-37.9b",
        )
    )

    chunks.append(
        _chunk(
            chunk_id="sfadmin-37",
            citation="S.F. Admin. Code Ch. 37",
            hierarchy=["37"],
            heading="Residential Rent Stabilization and Arbitration Ordinance",
            text=(
                "Chapter 37 of the San Francisco Administrative Code establishes "
                "rent regulation and just-cause eviction protections for covered "
                "residential rental units, administered in part by the Residential "
                "Rent Stabilization and Arbitration Board."
            ),
            parent_id=None,
            authority="primary",
            url=URL_SF_37_9,
            source_sha256="seed-sfadmin-37",
        )
    )

    chunks.append(
        _chunk(
            chunk_id="ca-civ-1946.2",
            citation="Cal. Civ. Code § 1946.2",
            hierarchy=["Civil Code", "1946.2"],
            heading="AB 1482 — just cause termination of tenancy",
            text=(
                "Notwithstanding any other law, after a tenant has continuously and "
                "lawfully occupied a residential real property for 12 months, the "
                "owner of the residential real property shall not terminate the "
                "tenancy without just cause, which shall be stated in the written "
                "notice to terminate tenancy. Just cause includes at-fault just "
                "cause and no-fault just cause as defined in this section. This "
                "section does not apply to certain housing types and tenancies "
                "exempted by statute, including specified single-family homes and "
                "condominiums that meet notice and ownership requirements, and "
                "housing built within the prior 15 years."
            ),
            parent_id=None,
            authority="primary",
            url=URL_CC_1946_2,
            source_sha256="seed-ca-civ-1946.2",
        )
    )

    chunks.append(
        _chunk(
            chunk_id="ca-civ-1946.2-nofault",
            citation="Cal. Civ. Code § 1946.2(b)(2)",
            hierarchy=["Civil Code", "1946.2", "1946.2(b)(2)"],
            heading="AB 1482 — no-fault just cause (including owner occupancy)",
            text=(
                "No-fault just cause includes intent to occupy the residential real "
                "property by the owner or their spouse, domestic partner, children, "
                "grandchildren, parents, or grandparents, subject to statutory "
                "conditions. For a no-fault just cause termination, the owner shall "
                "provide relocation assistance or a rent waiver as required by this "
                "section, unless an exception applies."
            ),
            parent_id="ca-civ-1946.2",
            authority="primary",
            url=URL_CC_1946_2,
            source_sha256="seed-ca-civ-1946.2-nofault",
        )
    )

    chunks.append(
        _chunk(
            chunk_id="ca-civ-1947.12",
            citation="Cal. Civ. Code § 1947.12",
            hierarchy=["Civil Code", "1947.12"],
            heading="AB 1482 — statewide rent cap",
            text=(
                "Subject to exemptions in this section, an owner of residential real "
                "property shall not, over the course of any 12-month period, increase "
                "the gross rental rate for a dwelling or unit more than 5 percent plus "
                "the percentage change in the cost of living, or 10 percent, whichever "
                "is lower, of the lowest gross rental rate charged for that dwelling "
                "or unit at any time during the 12 months prior to the effective date "
                "of the increase. 'Percentage change in the cost of living' means the "
                "percentage change in the Consumer Price Index for All Urban Consumers "
                "for All Items for the metropolitan area in which the property is "
                "located, as published by the Bureau of Labor Statistics."
            ),
            parent_id=None,
            authority="primary",
            url=URL_CC_1947_12,
            source_sha256="seed-ca-civ-1947.12",
        )
    )

    chunks.append(
        _chunk(
            chunk_id="ca-gov-7060",
            citation="Cal. Gov. Code § 7060",
            hierarchy=["Government Code", "7060"],
            heading="Ellis Act — withdrawal of accommodations",
            text=(
                "No public entity shall compel the owner of any residential real "
                "property to offer or continue to offer accommodations in the "
                "property for rent or lease, except for just cause or as otherwise "
                "provided by law. This chapter does not prohibit a public entity "
                "from requiring owners who withdraw accommodations to pay relocation "
                "assistance or comply with procedural requirements, including notice "
                "to tenants and filing of notices of intent to withdraw."
            ),
            parent_id=None,
            authority="primary",
            url=URL_GOV_7060,
            source_sha256="seed-ca-gov-7060",
        )
    )

    chunks.append(
        _chunk(
            chunk_id="ca-gov-7060.4",
            citation="Cal. Gov. Code § 7060.4",
            hierarchy=["Government Code", "7060", "7060.4"],
            heading="Ellis Act — notice and re-rental constraints",
            text=(
                "A public entity may require owners to provide notice to tenants and "
                "to the entity of an intent to withdraw accommodations from rent or "
                "lease. If accommodations are offered again for rent within specified "
                "periods after withdrawal, the public entity may require that displaced "
                "tenants be offered the right to reoccupancy and may constrain rents "
                "as provided by local ordinance consistent with this chapter."
            ),
            parent_id="ca-gov-7060",
            authority="primary",
            url=URL_GOV_7060,
            source_sha256="seed-ca-gov-7060.4",
        )
    )

    # Guidance — lower authority; must not outrank primary in display sorting
    chunks.append(
        _chunk(
            chunk_id="sfrb-omi-overview",
            citation="SF Rent Board — Owner Move-In Evictions (topic guide)",
            hierarchy=["Rent Board", "Owner Move-In"],
            heading="What is an owner move-in eviction?",
            text=(
                "Q: What is an owner move-in (OMI) eviction?\n"
                "A: An OMI eviction is when a landlord seeks possession so the "
                "landlord (or certain relatives, when allowed) will live in the unit "
                "as a principal residence. San Francisco Administrative Code "
                "Section 37.9(a)(8) sets just-cause requirements. Rent Board "
                "publications explain procedures in plain language but are guidance, "
                "not the ordinance itself. Always read the ordinance text for "
                "controlling requirements."
            ),
            parent_id=None,
            authority="guidance",
            url=URL_SFRB_OMI,
            source_sha256="seed-sfrb-omi",
        )
    )

    chunks.append(
        _chunk(
            chunk_id="sfrb-buyout-overview",
            citation="SF Rent Board — Tenant Buyout Agreements (topic guide)",
            hierarchy=["Rent Board", "Buyouts"],
            heading="What should tenants know about buyout offers?",
            text=(
                "Q: What should tenants know about buyout offers?\n"
                "A: Landlords must give required disclosures before a buyout offer "
                "and agreement under Administrative Code Section 37.9B. Tenants may "
                "refuse a buyout, consult an attorney or counselor, and are not "
                "required to sign. Guidance materials summarize disclosure and filing "
                "steps; Section 37.9B is the controlling law."
            ),
            parent_id=None,
            authority="guidance",
            url="https://www.sf.gov/information/tenant-buyout-agreements",
            source_sha256="seed-sfrb-buyout",
        )
    )

    return chunks
