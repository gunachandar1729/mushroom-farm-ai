# Health-class label compatibility

Current MycoField checkpoint classes (in checkpoint order): `healthy`, `mixed_infected`, `single_black_mold`, `single_green_mold`.

No external label mapping is applied automatically. Raw labels must remain unchanged.

| External label | Possible MycoField label | Confidence | Reason | Action |
|---|---|---|---|---|
| `Healthy` | `healthy` | Medium | Label name matches, but this archive shares exact images with the existing local health dataset; verify provenance and target definitions before using it. | REVIEW |
| `Mixed_Infected` | `mixed_infected` | Low | Broad mixed-condition label; metadata says healthy+mold or mold+mold, which may not match the existing mixed-infection definition. | REVIEW |
| `Single_Infected` | None | Low | “Single infected” is not disease-specific; metadata mentions suspected Trichoderma, Aspergillus, or Rhizopus and does not map to single black/green mold safely. | REVIEW |
