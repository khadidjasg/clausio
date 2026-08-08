"""
Defines the fixed structure of a generated spec document.
No Django dependency here: only data structures and pure business rules,
which makes them testable without a database or framework.
"""

from dataclasses import dataclass, field


@dataclass
class SpecSection:
    key: str
    title: str
    content: str = ""


@dataclass
class SpecDocument:
    context: SpecSection = field(
        default_factory=lambda: SpecSection("context", "Project context")
    )
    objectives: SpecSection = field(default_factory=lambda: SpecSection("objectives", "Objectives"))
    scope: SpecSection = field(
        default_factory=lambda: SpecSection("scope", "Scope and features")
    )
    constraints: SpecSection = field(
        default_factory=lambda: SpecSection("constraints", "Technical constraints")
    )
    timeline: SpecSection = field(
        default_factory=lambda: SpecSection("timeline", "Timeline and milestones")
    )
    budget: SpecSection = field(default_factory=lambda: SpecSection("budget", "Budget"))
    deliverables: SpecSection = field(
        default_factory=lambda: SpecSection("deliverables", "Deliverables")
    )

    def to_dict(self) -> dict:
        return {
            section.key: {"title": section.title, "content": section.content}
            for section in [
                self.context,
                self.objectives,
                self.scope,
                self.constraints,
                self.timeline,
                self.budget,
                self.deliverables,
            ]
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SpecDocument":
        doc = cls()
        for section in [
            doc.context,
            doc.objectives,
            doc.scope,
            doc.constraints,
            doc.timeline,
            doc.budget,
            doc.deliverables,
        ]:
            if section.key in data:
                section.content = data[section.key].get("content", "")
        return doc
