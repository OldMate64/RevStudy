import json
import os
from html.parser import HTMLParser

OUTPUT_FILE = "site_proofread_dump.txt"
IGNORE_DIRS = {".git", "node_modules", "__pycache__", ".vscode"}


class HTMLTextExtractor(HTMLParser):
    """Strips HTML tags and ignores script/style blocks."""

    def __init__(self):
        super().__init__()
        self.text_chunks = []
        self.ignore_tag = False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self.ignore_tag = True

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript"):
            self.ignore_tag = False

    def handle_data(self, data):
        if not self.ignore_tag:
            cleaned = " ".join(data.split())
            if cleaned:
                self.text_chunks.append(cleaned)


def strip_html(raw_html):
    parser = HTMLTextExtractor()
    parser.feed(raw_html)
    return "\n".join(parser.text_chunks)


def extract_json_strings(data, path=""):
    """Recursively extracts all string values from JSON with their key paths."""
    results = []
    if isinstance(data, dict):
        for key, value in data.items():
            new_path = f"{path}.{key}" if path else key
            results.extend(extract_json_strings(value, new_path))
    elif isinstance(data, list):
        for idx, item in enumerate(data):
            new_path = f"{path}[{idx}]"
            results.extend(extract_json_strings(item, new_path))
    elif isinstance(data, str):
        # Clean inline HTML tags if your JSON comments contain formatting like <em> or <br>
        cleaned = strip_html(data) if ("<" in data and ">" in data) else " ".join(data.split())
        if cleaned:
            results.append((path, cleaned))
    return results


def main():
    base_dir = os.getcwd()
    extracted_sections = []

    for root, dirs, files in os.walk(base_dir):
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]

        for filename in sorted(files):
            filepath = os.path.join(root, filename)
            rel_path = os.path.relpath(filepath, base_dir)

            if filename.lower().endswith(".html"):
                with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                    text = strip_html(f.read())
                if text:
                    extracted_sections.append(f"=== HTML FILE: {rel_path} ===\n{text}\n")

            elif filename.lower().endswith(".json"):
                try:
                    with open(filepath, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    entries = extract_json_strings(data)
                    if entries:
                        lines = [f"[{key_path}]: {val}" for key_path, val in entries]
                        extracted_sections.append(
                            f"=== JSON FILE: {rel_path} ===\n" + "\n".join(lines) + "\n"
                        )
                except json.JSONDecodeError as e:
                    extracted_sections.append(
                        f"=== JSON FILE: {rel_path} (SYNTAX ERROR: {e}) ===\n"
                    )

    with open(OUTPUT_FILE, "w", encoding="utf-8") as out:
        out.write("\n".join(extracted_sections))

    print(f"Done! Extracted {len(extracted_sections)} files into '{OUTPUT_FILE}'.")


if __name__ == "__main__":
    main()
