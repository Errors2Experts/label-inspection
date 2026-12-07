# M4 Compliance Rules - Rule Catalogue

The seeded rules (`python manage.py seed_compliance`) come only from the 2011 regulations, because the client's competition was held under them. They are inspection assistance, not legal advice, and a domain reviewer should confirm them against the Gazette text. Every rule is editable in the app (Compliance Rules > Edit).

## Sources

| Regulation | Used for |
|---|---|
| Food Safety and Standards (Packaging and Labelling) Regulations, 2011 - Reg 2.2.2 | Mandatory label declarations, date marking, ingredients, country of origin, importer details |
| Food Safety and Standards (Food Products Standards and Food Additives) Regulations, 2011 - Reg 2.1 | Dairy product standards |
| Food Safety and Standards (Licensing and Registration of Food Businesses) Regulations, 2011 | FSSAI licence number |
| Legal Metrology (Packaged Commodities) Rules, 2011 | MRP, net quantity, month and year of import |

Later regulations (Labelling and Display 2020, Vegan Foods 2022, Import 2017) are intentionally not seeded.

## Rules (20)

Rule codes keep their original numbers, so some numbers are unused (R-012, R-013, R-018, R-022, R-025, R-026 were removed).

### FSSAI Basic Label Pack v2.1 - all packaged food (11 rules)

| ID | Rule | Category | Severity | Check type | Regulation |
|---|---|---|---|---|---|
| R-001 | FSSAI License Number must be present | Mandatory Declarations | Critical | Field check | FSS (Licensing & Registration of Food Businesses) Regs 2011 |
| R-002 | MRP must be declared | Mandatory Declarations | Critical | Field check | Legal Metrology (Packaged Commodities) Rules 2011 |
| R-003 | Name of the food must be declared | Mandatory Declarations | Critical | Field check | FSS (Packaging & Labelling) Regs 2011, Reg 2.2.2 |
| R-004 | Name and address of manufacturer / packer must be declared | Mandatory Declarations | Critical | Field check | FSS (Packaging & Labelling) Regs 2011, Reg 2.2.2 |
| R-005 | Net quantity must be declared with a unit | Quantity & Price | Critical | Format check | FSS (Packaging & Labelling) Regs 2011, Reg 2.2.2; Legal Metrology (Packaged Commodities) Rules 2011 |
| R-006 | Date of manufacture and expiry date must be declared | Date Marking | Critical | Field check | FSS (Packaging & Labelling) Regs 2011, Reg 2.2.2 |
| R-007 | Product must not be past its expiry date | Date Marking | Critical | Date check | FSS (Packaging & Labelling) Regs 2011, Reg 2.2.2 |
| R-008 | Batch / lot / code number must be declared | Date Marking | Major | Keyword check | FSS (Packaging & Labelling) Regs 2011, Reg 2.2.2 |
| R-009 | Veg / non-veg symbol on pack | Mandatory Declarations | Major | Inspector check | FSS (Packaging & Labelling) Regs 2011, Reg 2.2.2 |
| R-010 | Nutritional information panel | Mandatory Declarations | Major | Inspector check | FSS (Packaging & Labelling) Regs 2011, Reg 2.2.2 |
| R-011 | List of ingredients must be declared | Ingredients & Additives | Major | Field check | FSS (Packaging & Labelling) Regs 2011, Reg 2.2.2 |

### Dairy Specific Pack v1.3 - dairy products (6 rules, also applies the Basic pack)

| ID | Rule | Category | Severity | Check type | Regulation |
|---|---|---|---|---|---|
| R-014 | Dairy product name must state the product type | Mandatory Declarations | Major | Inspector check | FSS (Food Products Standards & Food Additives) Regs 2011, Reg 2.1 |
| R-015 | Milk fat / composition as per the product standard | Special Declarations | Major | Inspector check | FSS (Food Products Standards & Food Additives) Regs 2011, Reg 2.1 |
| R-016 | Heat treatment declared (Pasteurised / UHT / Sterilised) | Special Declarations | Minor | Keyword check | FSS (Food Products Standards & Food Additives) Regs 2011, Reg 2.1 |
| R-017 | Storage instructions must be declared | Date Marking | Major | Keyword check | FSS (Packaging & Labelling) Regs 2011, Reg 2.2.2 |
| R-019 | Additives declared by class name and INS / name | Ingredients & Additives | Minor | Inspector check (only when an additive is present in the ingredients) | FSS (Packaging & Labelling) Regs 2011, Reg 2.2.2 |
| R-020 | Milk fat must not be replaced by other fat without declaration | Special Declarations | Major | Inspector check | FSS (Food Products Standards & Food Additives) Regs 2011, Reg 2.1 |

### Import Goods Pack v1.0 - imported products (3 rules, Draft, also applies the Basic pack)

| ID | Rule | Category | Severity | Check type | Regulation |
|---|---|---|---|---|---|
| R-021 | Importer name and address must be declared | Mandatory Declarations | Critical | Field check | FSS (Packaging & Labelling) Regs 2011, Reg 2.2.2 |
| R-023 | Country of origin must be declared | Special Declarations | Critical | Keyword check | FSS (Packaging & Labelling) Regs 2011, Reg 2.2.2 |
| R-024 | Month and year of import must be declared | Date Marking | Major | Keyword check | Legal Metrology (Packaged Commodities) Rules 2011 |

The Import Goods Pack is a Draft: it is not used for evaluation until an Admin activates it.

## Categories (5)

Mandatory Declarations, Quantity & Price, Date Marking, Ingredients & Additives, Special Declarations.

## What is not encoded

- The label only holds free text, so many checks are keyword checks and return Requires Verification rather than a final result.
- Font size, colour contrast, symbol size and placement, and nutrition table layout can only be checked on the physical label, so they appear as inspector checks.
- Regulations after 2011 are not encoded: Labelling and Display 2020, Vegan Foods 2022, Import 2017 and the 2026 amendment. The vegan, allergen-statement and sweetener-warning rules were removed for this reason.
- The regulation references are given at regulation level. Add sub-clause numbers once they have been checked against the 2011 Gazette text.