"""Follow one known paper in both directions using public OpenAlex metadata."""
import argparse
import json
import re
import urllib.parse
import urllib.request

FIELDS = "id,doi,title,publication_year,is_retracted"


def get(path, **params):
    url = "https://api.openalex.org/works" + path + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=15) as response:
        return json.load(response)


def expand(doi, limit=5):
    doi = doi.strip().lower().removeprefix("https://doi.org/")
    if not re.fullmatch(r"10\.\d{4,9}/[^\s?#]+", doi):
        raise ValueError("Give one DOI")
    seed = get("/https://doi.org/" + urllib.parse.quote(doi, safe="/"), select=FIELDS + ",referenced_works")
    key = seed["id"].rsplit("/", 1)[-1]
    if not re.fullmatch("W[0-9]+", key) or (seed.get("doi") or "").lower() != "https://doi.org/" + doi:
        raise ValueError("OpenAlex returned a different work")
    references = seed.pop("referenced_works")
    seen = {seed["id"], seed["doi"].lower()}

    def collect(query, sort):
        rows = get("", filter=query, select=FIELDS, sort=sort, per_page=limit)["results"]
        chosen = []
        for row in rows:
            identities = {row["id"]}
            if row.get("doi"):
                identities.add(row["doi"].lower())
            if not seen.intersection(identities):
                chosen.append(row)
            seen.update(identities)
        return chosen

    refs = "|".join(ref.rsplit("/", 1)[-1] for ref in references[:100])
    return {"seed": seed, "references_considered": min(100, len(references)), "references_total": len(references),
            "references_by_citation_count": collect("openalex:" + refs, "cited_by_count:desc") if refs else [],
            "recent_citing_works": collect("cites:" + key, "publication_date:desc")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("doi")
    parser.add_argument("--limit", type=int, choices=range(1, 21), default=5)
    args = parser.parse_args()
    try:
        print(json.dumps(expand(args.doi, args.limit), ensure_ascii=False, indent=2))
    except (KeyError, TypeError, ValueError, OSError) as exc:
        parser.exit(1, f"OpenAlex expansion unavailable ({exc}). Check the DOI or use another scholarly index.\n")
