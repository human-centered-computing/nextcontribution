[English](README.md) · [Türkçe](README.tr.md) · [Deutsch](README.de.md) · [العربية](README.ar.md) · [Kurmancî](README.ku.md) · [Español](README.es.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

# NextContribution

[Ablauf und Algorithmus (Englisch)](docs/WORKFLOW.md)

## Funktionsfähiges lokales Modul — 0.2.0-rc.1

NextContribution läuft unabhängig und im selben NextLife-Rahmen wie NextLog. Vorhandene
NextLife/NextID-Sitzungen ermöglichen automatische Anmeldung. Englisch ist Standard; Türkisch,
Deutsch und Arabisch (RTL) sind wählbar. Mensch/KI-Arbeitsanteile, Aufwand/Ergebnis/Nutzen,
unabhängige Prüfung sowie Korrektur- und Einspruchsverlauf sind implementiert. Signierte Rollen
und Identitäten schützen die API. NextDeveloper nutzt einen getrennten Eingabeschlüssel.
Private Daten bleiben außerhalb der Kette; keine Personenpunkte.

[Architektur](docs/ARCHITECTURE.md) · [Version](docs/RELEASE-0.2.0-rc.1.md) ·
[Roadmap](docs/ROADMAP.md). Lokaler Kandidat; Produktionsreife und unabhängige Beweisprüfung stehen aus.

> Dieses private Repository wurde anhand der Framework-Spezifikation eingerichtet. Implementierung, Veröffentlichung und Betriebsreife erfordern eine gesonderte Prüfung. Originalmaterial und Historie bleiben im Framework erhalten.
>
> [Quellspezifikation](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextContribution/README.de.md) · [Planung und Analyse](https://github.com/human-centered-computing/nextroadmap/tree/main/NextContribution)

> **Lokalisierungsstandard:** Englisch ist die maßgebliche Standard- und Ausweichsprache; Deutsch, Türkisch und Arabisch sind obligatorische auswählbare Übersetzungen. Bestehende zusätzliche Sprachen können beibehalten werden. Siehe [HCC-Richtlinie](https://github.com/human-centered-computing/.github/blob/main/POLICIES.md#10-multilingual-and-universal-design).

**Jede Anstrengung sichtbar. Jeder Beitrag gewürdigt.**

NextContribution ist eine NextLife-Initiative zur Erfassung, Verifizierung, Zuordnung und angemessenen Anerkennung menschlicher Beiträge über Projekte hinweg. Sie soll innerhalb von NextLife beginnen und schließlich als unabhängiger Dienst bereitstellbar sein.

## Repository und Modulabhängigkeiten

- **Eigenständiges Produkt-Repository:** [NextContribution](https://github.com/human-centered-computing/nextcontribution)
- [Framework-Repository-Katalog](https://github.com/human-centered-computing/nextlife-framework/blob/main/README.de.md)

**Verbundene Module und Repositories (Entwurfsreferenzen, kein Nachweis laufender Integrationen):**

- [NextDeveloper](https://github.com/human-centered-computing/nextdeveloper) · [Framework-Spezifikation](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextDeveloper/README.de.md)
- [NextCode](https://github.com/human-centered-computing/nextcode) · [Framework-Spezifikation](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextCode/README.de.md)
- [NextAudit](https://github.com/human-centered-computing/nextaudit) · [Framework-Spezifikation](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextAudit/README.de.md)
- [NextResult](https://github.com/human-centered-computing/nextresult) · [Framework-Spezifikation](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextResult/README.de.md)
- [NextID](https://github.com/human-centered-computing/nextid) · [Framework-Spezifikation](https://github.com/human-centered-computing/nextlife-framework/blob/main/NextID/README.de.md)

## Umfang

Beiträge können Softwareentwicklung, Ideen, Architektur, Forschung, wissenschaftliche Arbeit, Buch- und Inhaltsautorschaft, Design, Übersetzung, Redaktion, Tests und Reviews umfassen. Wer eine Datei auf GitHub oder GitLab hochlädt, ist nicht unbedingt ihr Autor.

## Vorgeschlagene Architektur — noch nicht implementiert

- **Beitragsdienst:** Anbieterunabhängiges Register für Projekte, Menschen, Rollen, Belege und geprüfte Beiträge.
- **Quellen:** GitHub, selbst gehostetes GitLab und gegebenenfalls andere Projekt- oder Institutionssysteme.
- **Führendes System:** Vorgeschlagene PostgreSQL-Datenbank mit Zugriffskontrollen und Audit-Historie.
- **Prüfung:** Beitragserklärungen und Belege werden von befugten Prüfern geprüft. Korrekturen und Streitfälle erfordern nachvollziehbare Entscheidungen.
- **Künftige Blockchain-Verifizierung:** Hashes freigegebener Datensätze und Verifizierungszeitstempel können auf einer Blockchain verankert werden. Vertrauliche Inhalte und personenbezogene Daten dürfen nicht direkt auf die Blockchain geschrieben werden.

## Grundsätze

1. **Anerkennung:** Sinnvolle Arbeit geht über Code-Commits hinaus.
2. **Evidenzbasierte Anerkennung:** Versionshistorie kann Zuordnung stützen, begründet aber allein keine konzeptionelle Autorschaft oder rechtliches Eigentum.
3. **Getrennte Rollen:** Initiatoren, Autoren, Maintainer und spätere Mitwirkende werden getrennt erfasst.
4. **Datenschutz:** Beitragsdatensätze privater Projekte werden nicht automatisch veröffentlicht.
5. **Rechenschaft:** Korrekturen hinterlassen einen verständlichen, prüfbaren Verlauf.
6. **Unabhängigkeit:** Das Beitragssystem darf nicht von einem einzigen Code-Hosting-Anbieter abhängig sein.

## Erster Fahrplan

1. Beitragsdatenmodell und Erklärungs-/Prüfablauf in NextLife definieren.
2. GitHub-Integration und Erstellung geprüfter Beitragsübersichten prototypisieren.
3. Mit dem vorhandenen Autorenregister auf Story-Ebene im Human-Centered Universe abstimmen.
4. Lokale GitLab-Integration hinzufügen; Blockchain-Verankerung zur Integritätssicherung später evaluieren.

## Bestehende Aufzeichnungen

NextLife bewahrt erste Ursprungs- und Beitragsdokumente bereits unter [docs/attribution](https://github.com/human-centered-computing/nextlife-framework/blob/main/docs/attribution/README.md) auf. NextContribution ergänzt diese Aufzeichnungen, statt sie stillschweigend zu überschreiben.

**Status:** Ausführbarer lokaler Beitragspilot mit optionaler NextLedger-Verankerung; siehe datierten Abnahmeeintrag oben.

## NextDeveloper-Integration

Die Software-Factory erfasst menschliche, KI-unterstützte und unabhängig verifizierte Beiträge, kein konkurrierendes separates Beitragsregister. Technische, gestalterische, Wissens-, Zusammenarbeits-, Nachhaltigkeits- und menschliche Wirkungsnachweise erfassen; Zuordnung von Upload-Identität unterscheiden. Mitwirkende können Bewertungen einsehen und anfechten. Keine automatische Rangliste oder folgenreiche Personalentscheidung allein auf Grundlage von Telemetrie. GitHub ist der erste Quelladapter; lokale Adapter werden später bewertet.
