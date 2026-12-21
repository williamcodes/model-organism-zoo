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
        status = c["curation"]["artifact"]
        priority = {"files-listed":0,"restricted":2}.get(status,1)
        return (priority, -sum(k in c["links"] for k in ("Weights","Code","Evaluation","Dataset")), c["id"])
    first = min(rows,key=rank)
    listed = sum(c["curation"]["artifact"]=="files-listed" for c in rows)
    alternatives = [c for c in rows if c["setup"]!=first["setup"] and c["curation"]["artifact"]!="restricted"]
    contrast = min(alternatives,key=lambda c:(c["evidence"]==first["evidence"],rank(c)),default=None)
    return dict(listed=listed, contrast=contrast["id"] if contrast else None,
                contrast_setup=contrast["setup"] if contrast else None, setup=first["setup"],
                questions={k:q for k,(q,f) in QUESTIONS.items() if slug in f},
                resources={k:sum(k in c["links"] for c in rows) for k in ("Weights","Code","Evaluation","Dataset")},
                start=first["id"], rationale="Automated suggestion favoring listed weight files, then resource count and ID. Check access and quality.",
                example_evidence=first["evidence"], limitation=first["limitation"], paper=first["links"]["Paper"])


# Resource reports describe a specific task, never a minimum hardware requirement.
HARDWARE = [
    ("2507.21509","persona-vector-", "single-gpu","Experiments on one H100, Appendix D"),
    ("2508.06249","interleaved-", "single-gpu","Experiments on one A100 80GB or A40 48GB"),
    ("2510.01070","secret-gemma-2-9b-", "single-gpu","Gemma 2 9B training on one H100"),
    ("2510.01070","secret-llama-3-3-70b-instruct-ssc-", "multi-gpu","SSC training on four H100s"),
    ("2512.07810","sandbagging-games-baobab", "multi-gpu","Baobab LoRA training on six H100s, before Table 9"),
    ("2606.03810","", "multi-gpu","Experiment runs used two H200s and 16 CPU cores"),
    ("2607.01033",r"lottery-.*-(?:gemma|olmo)-integrated-dpo$", "multi-gpu","Integrated DPO training on four H100s, Infrastructure"),
    ("2607.01033",r"lottery-.*-posthoc-", "single-gpu","Post-hoc training on one A100, Infrastructure"),
]


def observations(c, inventory):
    meta = c["curation"]
    status = inventory["urls"].get(c["links"].get("Weights"))
    meta["artifact"] = {"restricted":"restricted","weight files listed":"files-listed",
                        "path listed":"path-only","302":"redirect"}.get(status,"unknown")
    if status:
        meta["artifact_date"] = inventory["date"]
    if meta["review"] != "automated":
        return
    if status=="restricted":
        meta["availability"]="restricted"
    for paper,pattern,value,description in HARDWARE:
        if c["links"]["Paper"]=="https://arxiv.org/abs/"+paper and "-student-" not in c["id"] and re.match(pattern,c["id"]):
            meta.update(compute=value,compute_source=description+" · https://arxiv.org/html/"+paper+"v1")
    if re.search(r"proxy |does not estimate the prevalence|do not estimate prevalence|cannot establish|does not establish",c["limitation"],re.I):
        meta.update(validity="proxy-discussed",validity_source="Card limitation, automated wording match")
