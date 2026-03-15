from __future__ import annotations

from collections.abc import Iterable

from app.models.domain import FitAssessment, MergedLeadAnalysis, NormalizedLead


ICP_INDUSTRIES = {"software", "saas", "technology", "fintech", "ai"}
BUYING_KEYWORDS = {
    "urgent": "Urgent timing mentioned",
    "asap": "Urgency language found",
    "this quarter": "Quarter-bound buying motion",
    "evaluation": "Active evaluation mentioned",
    "demo": "Demo intent surfaced",
    "pricing": "Pricing interest mentioned",
    "security review": "Security review indicates late-stage motion",
}
RISK_KEYWORDS = {
    "budget": "Budget concerns mentioned",
    "no response": "Engagement risk",
    "blocked": "Internal blocker mentioned",
    "competitor": "Competitive pressure present",
    "not a priority": "Priority risk called out",
    "next year": "Timeline pushed out",
}


def clamp(value: int | float, low: int | float, high: int | float) -> int | float:
    return max(low, min(high, value))


def normalized_note_tokens(notes: Iterable[str]) -> list[str]:
    normalized: list[str] = []
    for note in notes:
        stripped = " ".join(note.strip().lower().split())
        if stripped:
            normalized.append(stripped)
    return normalized


def infer_fit(lead: NormalizedLead) -> FitAssessment:
    score = 30
    reasons: list[str] = []

    if lead.industry and lead.industry.lower() in ICP_INDUSTRIES:
        score += 20
        reasons.append(f"Industry aligns with ICP: {lead.industry}")
    if lead.employee_count is not None:
        if 50 <= lead.employee_count <= 1000:
            score += 25
            reasons.append("Employee count sits in the core target segment")
        elif 10 <= lead.employee_count < 50:
            score += 10
            reasons.append("Company is small but still plausible for SMB motion")
        elif lead.employee_count > 1000:
            score += 12
            reasons.append("Enterprise size suggests a higher-touch motion")
    if lead.annual_revenue_band in {"10M-50M", "50M-250M", "250M+"}:
        score += 15
        reasons.append("Revenue band supports commercial viability")
    if lead.title and any(token in lead.title.lower() for token in ("vp", "head", "director", "chief")):
        score += 10
        reasons.append("Senior buyer or influencer title identified")
    if lead.source == "referral":
        score += 10
        reasons.append("Referral source usually converts better")
    if lead.missing_fields:
        score -= min(20, 5 * len(lead.missing_fields))
        reasons.append("Missing key firmographic or contact fields lowers confidence")

    urgency = infer_urgency(lead)
    risk = infer_risk(lead)
    confidence_penalty = min(0.45, 0.08 * len(lead.missing_fields))
    confidence = float(clamp(0.85 - confidence_penalty, 0.35, 0.95))

    return FitAssessment(
        lead_id=lead.lead_id,
        ideal_customer_profile_fit=int(clamp(score, 0, 100)),
        urgency_score=urgency,
        risk_score=risk,
        confidence=confidence,
        reasons=reasons,
    )


def infer_urgency(lead: NormalizedLead) -> int:
    urgency = 20
    stage = (lead.opportunity_stage or "").lower()
    notes_blob = " ".join(lead.normalized_notes)

    if lead.source in {"web_form", "referral", "inbound_email"}:
        urgency += 10
    if stage in {"qualification", "demo_requested"}:
        urgency += 20
    elif stage in {"proposal", "negotiation"}:
        urgency += 35
    elif stage == "discovery":
        urgency += 10
    if lead.amount and lead.amount >= 30000:
        urgency += 10
    if any(keyword in notes_blob for keyword in BUYING_KEYWORDS):
        urgency += 20

    return int(clamp(urgency, 0, 100))


def infer_risk(lead: NormalizedLead) -> int:
    risk = 20
    notes_blob = " ".join(lead.normalized_notes)

    if len(lead.missing_fields) >= 2:
        risk += 15
    if not lead.notes:
        risk += 10
    if lead.email is None:
        risk += 10
    if any(keyword in notes_blob for keyword in RISK_KEYWORDS):
        risk += 25

    return int(clamp(risk, 0, 100))


def derive_status(analysis: MergedLeadAnalysis) -> str:
    fit = analysis.fit
    missing_context = len(analysis.enrichment.missing_context)

    if missing_context >= 3 or fit.confidence < 0.45:
        return "needs_data"
    if fit.ideal_customer_profile_fit >= 70 and fit.urgency_score >= 60 and fit.risk_score <= 55:
        return "pursue_now"
    if fit.ideal_customer_profile_fit >= 55 and fit.risk_score <= 70:
        return "nurture"
    return "hold"


def rank_key(decision_status: str, fit: FitAssessment) -> tuple[int, int, int]:
    ordering = {
        "pursue_now": 0,
        "nurture": 1,
        "hold": 2,
        "needs_data": 3,
    }
    return (
        ordering[decision_status],
        -fit.urgency_score,
        -fit.ideal_customer_profile_fit,
    )


def summarize_portfolio(analyses: list[MergedLeadAnalysis], statuses: dict[str, str]) -> str:
    pursue = sum(1 for item in analyses if statuses[item.lead_id] == "pursue_now")
    nurture = sum(1 for item in analyses if statuses[item.lead_id] == "nurture")
    hold = sum(1 for item in analyses if statuses[item.lead_id] == "hold")
    needs_data = sum(1 for item in analyses if statuses[item.lead_id] == "needs_data")
    return (
        f"Prioritized {len(analyses)} leads: {pursue} pursue-now, "
        f"{nurture} nurture, {hold} hold, and {needs_data} needing more data."
    )


def global_recommendations(analyses: list[MergedLeadAnalysis]) -> list[str]:
    recommendations: list[str] = []
    if any(item.fit.risk_score >= 60 for item in analyses):
        recommendations.append("Triage risky accounts quickly so AEs do not spend cycles on blocked deals.")
    if any(len(item.enrichment.missing_context) >= 2 for item in analyses):
        recommendations.append("Tighten lead capture and note-taking to reduce the number of data-completion follow-ups.")
    if any(item.fit.urgency_score >= 75 for item in analyses):
        recommendations.append("Route high-urgency inbound leads to same-day follow-up.")
    return recommendations


def extract_signals(notes: list[str], keyword_map: dict[str, str]) -> list[str]:
    blob = " ".join(notes)
    return [message for keyword, message in keyword_map.items() if keyword in blob]


def owner_for_status(status: str) -> str:
    if status == "pursue_now":
        return "AE"
    if status == "needs_data":
        return "RevOps"
    return "SDR"


def priority_for_status(status: str) -> str:
    if status == "pursue_now":
        return "P1"
    if status == "nurture":
        return "P2"
    return "P3"

