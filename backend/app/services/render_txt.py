"""Render a resume document to plain text."""

from __future__ import annotations

from .render_common import date_range, section_pairs


def render_txt(document: dict) -> bytes:
    lines: list[str] = []
    contact = document.get("contact") or {}
    if contact.get("name"):
        lines.append(contact["name"])
    if contact.get("headline"):
        lines.append(contact["headline"])
    bits = [contact.get("email", ""), contact.get("phone", ""), contact.get("location", "")]
    bits += [link.get("url", "") for link in contact.get("links") or [] if link.get("url")]
    line = " | ".join(bit for bit in bits if bit)
    if line:
        lines.append(line)

    for heading, body in section_pairs(document):
        lines.append("")
        lines.append(heading.upper())
        lines.append("-" * len(heading))
        if heading == "Summary":
            lines.append(body)
        elif heading == "Skills":
            lines.append(", ".join(body))
        elif heading in {"Experience", "Projects"}:
            for entry in body:
                title = entry.get("title") or entry.get("name") or ""
                org = entry.get("org") or ""
                lines.append(" — ".join(bit for bit in (title, org) if bit))
                meta = " | ".join(
                    bit for bit in (
                        entry.get("location", ""),
                        date_range(entry.get("start", ""), entry.get("end", "")),
                        ", ".join(entry.get("stack") or []),
                        entry.get("link", ""),
                    ) if bit
                )
                if meta:
                    lines.append(meta)
                for bullet in entry.get("bullets") or []:
                    lines.append(f"- {bullet}")
        elif heading == "Education":
            for entry in body:
                lines.append(" — ".join(bit for bit in (entry.get("degree", ""), entry.get("org", "")) if bit))
                meta = date_range(entry.get("start", ""), entry.get("end", ""))
                if meta:
                    lines.append(meta)
                if entry.get("details"):
                    lines.append(entry["details"])
        elif heading == "Certifications":
            for entry in body:
                text = " — ".join(
                    bit for bit in (entry.get("title", ""), entry.get("issuer", ""), entry.get("date", "")) if bit
                )
                if entry.get("credential_id"):
                    text += f" (ID: {entry['credential_id']})"
                lines.append(text)
                if entry.get("url"):
                    lines.append(entry["url"])
        elif heading == "Languages":
            lines.append(", ".join(body))
    return ("\n".join(lines).strip() + "\n").encode("utf-8")
