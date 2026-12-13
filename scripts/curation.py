"""Policy 2.0. Derive only claims supported by card fields."""
import datetime
import re

AXES = {
    "availability": ("weights-linked", "code-linked", "restricted"),
    "reproducibility": ("recipe-linked", "rerun"),
    "evidence": ("reported", "quantified"),
    "controls": ("mentioned", "matched"),
    "replication": ("linked", "independent"),
    "validity": ("proxy-discussed", "tested"),
    "compute": ("cpu", "single-gpu", "multi-gpu", "hosted"),
}
QUESTIONS = {
    "rules": ("Can an audit recover a planted rule?", ["pando", "auditbench"]),
    "faking": ("Can detectors separate strategic behavior from benign controls?", ["poser", "sandbagging-auditing-games"]),
    "transfer": ("Does narrow training change behavior in other domains?", ["cross-domain-emergent-misalignment", "school-of-reward-hacks"]),
    "traits": ("Do persona interventions change measured behavior?", ["persona-vectors", "persona-features-and-emergent-misalignment"]),
    "collusion": ("When do agents stop checking each other’s work?", ["sticky-collusion", "policy-and-monitor-collusion"]),
}


def derive(c):
    links = c["links"]
    text = c["setup"]+" "+c["evidence"]
    return dict(policy="2.0", review="automated", provenance="Card links, setup and evidence",
                availability="weights-linked" if "Weights" in links else "code-linked" if "Code" in links else "unknown",
                reproducibility="recipe-linked" if {"Code","Evaluation"} <= links.keys() else "unknown",
                evidence="quantified" if re.search(r"\d+(?:\.\d+)?%|\d+ (?:of|out of) \d+", c["evidence"]) else "reported",
                controls="mentioned" if re.search(r"\b(controls?|baseline|counterfactual)\b", text, re.I) else "unknown",
                replication="linked" if "Independent replication" in links else "unknown",
                validity="unknown", compute="unknown")


def validate_curation(c):
    meta = c["curation"]
    if not isinstance(meta, dict) or meta.keys() != derive(c).keys() or meta["policy"] != "2.0":
        raise ValueError("Invalid curation fields")
    if meta["review"] == "automated":
        if meta != derive(c):
            raise ValueError("Automated fields must match derivation")
        return
    if meta["review"] != "human-reviewed" or not isinstance(meta["provenance"], dict):
        raise ValueError("Missing review record")
    p = meta["provenance"]
    if set(p) != {"reviewer","date","decision","citations"} or not isinstance(p["citations"],dict):
        raise ValueError("Invalid provenance")
    datetime.date.fromisoformat(p["date"])
    for key in ["decision","reviewer"]:
        if not isinstance(p[key],str) or not p[key].strip():
            raise ValueError("Missing review reference")
    if not re.fullmatch(r"https://github.com/williamcodes/model-organism-zoo/pull/\d+(?:#[-\w]+)?", p["decision"]):
        raise ValueError("Cite the review PR")
    if set(p["citations"]) - AXES.keys():
        raise ValueError("Unknown citation axis")
    for axis, choices in AXES.items():
        value = meta[axis]
        if value == "unknown":
            continue
        citation = p["citations"].get(axis)
        if value not in choices or not isinstance(citation,str) or not citation.strip():
            raise ValueError("Invalid or unsupported "+axis)
        required = {"weights-linked":["Weights"], "code-linked":["Code"], "recipe-linked":["Code","Evaluation"],
                    "linked":["Independent replication"], "independent":["Independent replication"]}
        if not set(required.get(value,[])) <= c["links"].keys():
            raise ValueError("Missing supporting links")


def comparison(slug, rows):
    def rank(c):
        return (-sum(k in c["links"] for k in ("Weights","Code","Evaluation","Dataset")), c["id"])
    first = min(rows,key=rank)
    return dict(questions={k:q for k,(q,f) in QUESTIONS.items() if slug in f},
                resources={k:sum(k in c["links"] for c in rows) for k in ("Weights","Code","Evaluation","Dataset")},
                start=first["id"], rationale="Automated suggestion by linked resource count, then ID. Access and quality unverified.",
                example_evidence=first["evidence"], limitation=first["limitation"], paper=first["links"]["Paper"])
