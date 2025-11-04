```defs
# Accepts: "March 2019 – Present", "March 2019 – June 2020", "2019 - 2020"
MONTH=/January|February|March|April|May|June|July|August|September|October|November|December/
YEAR=/\d{4}/
# Use the actual en dash character below between the quotes: –
EN_DASH=/–/
# Accept either hyphen-minus '-' or en dash '–'
DATE_RANGE=/(?:{{MONTH}}\s+{{YEAR}}\s*(?:-|{{EN_DASH}})\s*(?:Present|{{MONTH}}\s+{{YEAR}})|{{YEAR}}\s*(?:-|{{EN_DASH}})\s*{{YEAR}})/
ORG=/[A-Z][A-Za-z0-9 .&-]+/
ROLE=/[A-Za-z][A-Za-z0-9 .&/-]+/
DEGREE=/[A-Za-z0-9 .,&-]+/
UNIVERSITY=/[A-Za-z][A-Za-z0-9 .,&-]+/
# Name pattern: Title case required, allows common cultural particles and suffixes
# Examples: "John Smith", "Mary van der Berg", "Ahmed bin Khalifa", "Jean-Pierre O'Connor", "Ali al Rahman", "Robert Smith Jr."
# Particles (lowercase): van, von, de, del, della, di, da, du, la, el, al, bin, ibn, bint, ben, Abu, Abou
NAME=/^[A-Z][a-zA-Z'\-]+(?:\s+(?:[A-Z][a-zA-Z'\-]+|van|von|de|del|della|di|da|du|la|el|al|bin|ibn|bint|ben|Abu|Abou))+(?:\s+(?:Jr\.?|Sr\.?|II|III|IV|V))?$/
```

# [Person's Name]/^{{NAME}}$/

## [Overview]"Overview" { content: paragraphs(1..3) }

## [Skills List]"Skills" { content: list(>=1) }

## [Work History]"Experience"
### [Job Entry]/^{{ROLE}} at {{ORG}} \(\s*{{DATE_RANGE}}\s*\)$/i { minOccurs: 1, content: list(>=1) }

## [Educational Background]"Education" ? { minOccurs: 0 }
### [Degree Entry]/^{{DEGREE}}, {{UNIVERSITY}} \(\s*{{DATE_RANGE}}\s*\)$/ { minOccurs: 1 }
### *? { content: any }   <!-- allow optional extra subsections or notes -->

## [Certifications List]"Certifications & Licenses" ? { minOccurs: 0, content: list(>=1) }
