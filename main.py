import re
from argparse import ArgumentParser

import bibtexparser


def format_author(author: str) -> str:
    """
    Convert author names to 'F. LastName' format.
    - Preserves lowercase particles like 'van', 'von'
    - Supports LaTeX commands in names (\L etc.)
    - Multiple authors are separated by ',' and 'and'
    """
    authors = [a.strip() for a in author.replace("\n", " ").split(" and ")]
    formatted = []

    for a in authors:
        if "," in a:
            last, first = [x.strip() for x in a.split(",", 1)]
            a = f"{first} {last}"

        parts = a.split()
        first = " ".join(parts[:-1])
        last = parts[-1]

        initials = []
        for part in first.split():
            if part.islower():
                # keep lowercase particle as is (e.g., van)
                initials.append(part)
            elif part.startswith("\\"):  # LaTeX command
                match = re.match(r"\\([A-Za-z])", part)
                if match:
                    initials.append(f"\\{match.group(1)}.")
                else:
                    initials.append(part)
            else:
                # handle hyphenated names
                hyphens = part.split("-")
                initials.append("-".join(f"{p[0]}." for p in hyphens))

        initials_str = " ".join(initials)

        formatted.append(f"{initials_str} {last}")

    if len(formatted) == 1:
        return formatted[0]
    elif len(formatted) == 2:
        return f"{formatted[0]} and {formatted[1]}"
    else:
        return ", ".join(formatted[:-1]) + " and " + formatted[-1]


def format_title(title: str) -> str:
    """
    IEEEtran-style title:
    - Preserves {...} blocks
    - Lowercases outside those blocks, capitalizing first letters and after ':'
    - Appends comma unless ending with '?' or '!'
    """
    # Find {} blocks and temporarily replace them with placeholders
    protected = re.findall(r"\{.*?\}", title)

    for i, p in enumerate(protected):
        title = title.replace(p, f"__{i}__")

    # Lowercase everything outside {} and capitalize first letter and after ':'
    def cap_after_colon(s):
        return re.sub(r"(^|: )([a-z])", lambda m: m.group(1) + m.group(2).upper(), s.lower())

    title = cap_after_colon(title)

    # Restore protected {} blocks
    for i, p in enumerate(protected):
        title = title.replace(f"__{i}__", p)

    if not title.rstrip().endswith(("?", "!")):
        title = f"{title},"

    return title


def format_pages(pages: str) -> str:
    """
    Replaces single hyphens with double (--),
    then prefixes 'pp.' if present.
    """
    pages = re.sub(r"(?<!-)-(?!-)", "--", pages)
    pages = f", pp. {pages}" if pages else ""
    return pages


def format_entry(entry):
    author = format_author(entry.get("author", ""))
    title = format_title(entry.get("title", ""))
    pages = format_pages(entry.get("pages", ""))
    entry_type = entry.get("ENTRYTYPE", "").lower()
    year = entry.get("year", "")

    if entry_type == "article":
        journal = entry.get("journal", "")
        volume = entry.get("volume", "").strip()
        vol_str = f", \\textsf{{{volume}}}" if volume else ""
        return f"{author}, ``{title}'' \\emph{{{journal}}}{vol_str}{pages} ({year})."

    elif entry_type == "inproceedings":
        booktitle = entry.get("booktitle", "")
        return f"{author}, ``{title}'' \\emph{{{booktitle}}}{pages} ({year})."

    else:
        raise ValueError(f"Unsupported ENTRYTYPE: {entry_type}")


def main(args):
    with open(args.bibfile) as f:
        bib_db = bibtexparser.load(f)

    num_entries = len(bib_db.entries)
    width = "99" if num_entries > 9 else "9"

    with open(args.outfile, "w") as f:
        f.write(f"\\begin{{thebibliography}}{{{width}}}\n")
        for entry in bib_db.entries:
            cite_key = entry.get("ID", "")
            formatted = format_entry(entry)
            f.write(f"\\bibitem{{{cite_key}}}\n{formatted}\n")
        f.write("\\end{thebibliography}")


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("--bibfile", default="refs.bib")
    parser.add_argument("-o", "--outfile", default="refs.tex")
    args = parser.parse_args()
    main(args)
