# Disease dataset label compatibility

Current MycoField health classes: `healthy`, `mixed_infected`,
`single_black_mold`, `single_green_mold`.

The external archive labels remain unchanged. No label mapping is approved.

| External dataset | External label | Possible MycoField label | Decision | Reason | Confidence |
|---|---|---|---|---|---|
| Mushroom Disease Dataset (Healthy, Single Infected) | `Healthy` | `healthy` | REVIEW | Label name is similar, but biological definitions and annotation quality still require farm/domain review. There are exact file overlaps with the local disease dataset. | Medium |
| Mushroom Disease Dataset (Healthy, Single Infected) | `Mixed_Infected` | `mixed_infected` | REVIEW | Metadata describes healthy+mold or mold+mold, which may not match the existing mixed-infection definition. | Low |
| Mushroom Disease Dataset (Healthy, Single Infected) | `Single_Infected` | None | REVIEW | Metadata lists suspected Trichoderma, Aspergillus, or Rhizopus; it does not identify black versus green mold per image. | Low |

The archive contains 761 images, has no boxes/masks, and is described as
unannotated beyond its three folders. It has 35 extra exact copies internally
and 43 exact-image overlaps against existing project data. Resolve those
overlaps before considering a combined experiment. The local archive metadata
does not state a license.
