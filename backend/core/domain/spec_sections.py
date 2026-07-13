"""
Definit la structure fixe d'un cahier des charges genere.
Aucune dependance a Django ici : uniquement des structures de donnees et des regles metier pures,
ce qui les rend testables sans base de donnees ni framework.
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
        default_factory=lambda: SpecSection("context", "Contexte du projet")
    )
    objectives: SpecSection = field(default_factory=lambda: SpecSection("objectives", "Objectifs"))
    scope: SpecSection = field(
        default_factory=lambda: SpecSection("scope", "Perimetre et fonctionnalites")
    )
    constraints: SpecSection = field(
        default_factory=lambda: SpecSection("constraints", "Contraintes techniques")
    )
    timeline: SpecSection = field(
        default_factory=lambda: SpecSection("timeline", "Delais et jalons")
    )
    budget: SpecSection = field(default_factory=lambda: SpecSection("budget", "Budget"))
    deliverables: SpecSection = field(
        default_factory=lambda: SpecSection("deliverables", "Livrables")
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
